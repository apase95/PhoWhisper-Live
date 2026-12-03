"""CT2-only VAD chunks with honest original-file chunk intervals.

Waveform inputs MUST be mono float samples at 16 kHz. This is file transcription,
not streaming: the decoded waveform is resident in memory. No runtime downloads.
"""

from dataclasses import asdict, dataclass, field
import math
from pathlib import Path
import zlib

import numpy as np

SAMPLE_RATE = 16000


@dataclass(frozen=True)
class LongFormConfig:
    max_chunk_seconds: float = 25.0
    padding_seconds: float = 0.2
    merge_gap_seconds: float = 0.5
    low_logprob: float = -1.0
    no_speech_threshold: float = 0.6
    max_compression_ratio: float = 2.4
    max_words_per_second: float = 6.0
    use_context: bool = False
    context_words: int = 32
    context_reset_seconds: float = 3.0
    beam_size: int = 1
    full_audio: bool = True

    def __post_init__(self):
        if type(self.beam_size) is not int or self.beam_size < 1:
            raise ValueError("beam_size must be a positive integer")
        numeric = (
            self.max_chunk_seconds,
            self.padding_seconds,
            self.merge_gap_seconds,
            self.low_logprob,
            self.no_speech_threshold,
            self.max_compression_ratio,
            self.max_words_per_second,
            self.context_reset_seconds,
        )
        if not all(math.isfinite(x) for x in numeric):
            raise ValueError("Configuration values must be finite")
        if not (
            1 <= self.max_chunk_seconds <= 30
            and 0 <= self.padding_seconds <= 1
            and self.max_chunk_seconds - 2 * self.padding_seconds >= 0.5
            and self.merge_gap_seconds >= 0
            and 0 <= self.no_speech_threshold <= 1
            and self.max_compression_ratio > 0
            and self.max_words_per_second > 0
            and self.context_reset_seconds >= 0
            and isinstance(self.context_words, int)
            and 1 <= self.context_words <= 64
        ):
            raise ValueError("Invalid long-form configuration")


@dataclass
class Segment:
    start: float
    end: float
    text: str
    avg_logprob: float | None = None
    no_speech_prob: float | None = None
    timestamp_source: str = "model"


@dataclass
class Chunk:
    start: float
    end: float
    issues: list[str] = field(default_factory=list)


@dataclass
class LongFormResult:
    duration: float
    segments: list[Segment]
    chunks: list[Chunk]
    config: LongFormConfig
    speech_regions: list[tuple[float, float]] = field(default_factory=list)

    @property
    def text(self):
        return " ".join(s.text.strip() for s in self.segments if s.text.strip())

    def to_dict(self):
        return {**asdict(self), "text": self.text}


def plan_chunks(regions, duration, config):
    """Merge nearby speech; split continuous speech; pad without overlapping.

    Hard cuts remain possible for uninterrupted speech. Padding is clamped at
    neighboring midpoints, so concatenation never repeats an overlap region.
    """
    cores = []
    capacity = config.max_chunk_seconds - 2 * config.padding_seconds
    previous_end = 0.0
    merged = []
    for start, end in regions:
        if not (
            math.isfinite(start)
            and math.isfinite(end)
            and previous_end <= start < end <= duration
        ):
            raise ValueError("VAD regions must be sorted, disjoint and within audio")
        previous_end = end
        if (
            merged
            and start - merged[-1][1] <= config.merge_gap_seconds
            and end - merged[-1][0] <= capacity
        ):
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    for start, end in merged:
        # Equal splits avoid a tiny tail after a long continuous speech region.
        count = max(1, math.ceil((end - start) / capacity))
        step = (end - start) / count
        cores.extend((start + i * step, start + (i + 1) * step) for i in range(count))
    padded = []
    for index, (start, end) in enumerate(cores):
        left = (cores[index - 1][1] + start) / 2 if index else 0
        right = (end + cores[index + 1][0]) / 2 if index + 1 < len(cores) else duration
        padded.append(
            (
                max(left, start - config.padding_seconds),
                min(right, end + config.padding_seconds),
            )
        )
    if config.full_audio:
        # Keep VAD boundaries as hints, but submit every sample to ASR.
        boundaries = (
            [0.0]
            + [(left[1] + right[0]) / 2 for left, right in zip(padded, padded[1:])]
            + [duration]
        )
        padded = []
        for start, end in zip(boundaries, boundaries[1:]):
            count = math.ceil((end - start) / config.max_chunk_seconds)
            cuts = [start + (end - start) * i / count for i in range(count)] + [end]
            padded.extend(zip(cuts, cuts[1:]))
    return padded


def quality_issues(segments, seconds, config):
    text = " ".join(s.text.strip() for s in segments).strip()
    if not text:
        return ["empty"]
    issues = []
    if any(
        s.avg_logprob is not None and s.avg_logprob < config.low_logprob
        for s in segments
    ):
        issues.append("low_logprob")
    encoded = text.encode("utf-8")
    words = text.casefold().split()
    if len(encoded) / len(zlib.compress(encoded)) > config.max_compression_ratio or (
        len(words) >= 12 and len(set(words)) / len(words) < 0.25
    ):
        issues.append("repetition")
    if len(words) / seconds > config.max_words_per_second:
        issues.append("word_rate")
    if any(
        s.no_speech_prob is not None and s.no_speech_prob > config.no_speech_threshold
        for s in segments
    ):
        issues.append("no_speech_conflict")
    return issues


def _validate_decoded(decoded, seconds):
    cursor = 0.0
    for item in decoded:
        if not (
            math.isfinite(item.start)
            and math.isfinite(item.end)
            and cursor <= item.start < item.end <= seconds + 0.02
            and item.start < seconds
        ):
            raise ValueError("Invalid backend timestamp")
        for score in (item.avg_logprob, item.no_speech_prob):
            if score is not None and not math.isfinite(score):
                raise ValueError("Invalid backend score")
        cursor = item.end


def _offset_segments(decoded, start, end):
    return [
        Segment(
            start + s.start,
            min(end, start + s.end),
            s.text.strip(),
            s.avg_logprob,
            s.no_speech_prob,
            s.timestamp_source,
        )
        for s in decoded
        if s.text.strip()
    ]


def run_longform(audio, backend, speech_regions, config):
    """Decode each chunk once and retain its quality flags and sample offsets."""
    audio = np.asarray(audio)
    if (
        audio.ndim != 1
        or audio.size == 0
        or audio.dtype.kind != "f"
        or not np.isfinite(audio).all()
        or np.max(np.abs(audio)) > 1.0
    ):
        raise ValueError(
            "Expected nonempty finite mono floating-point audio in [-1, 1] at 16 kHz"
        )
    duration = len(audio) / SAMPLE_RATE
    chunks = plan_chunks(speech_regions, duration, config)
    segments, records = [], []
    context, previous_end = None, None
    for start, end in chunks:
        # Quantize once: output offsets correspond exactly to the decoded samples.
        first, last = round(start * SAMPLE_RATE), round(end * SAMPLE_RATE)
        if last <= first:
            raise ValueError("VAD chunk is shorter than one audio sample")
        start, end = first / SAMPLE_RATE, last / SAMPLE_RATE
        chunk_audio = np.ascontiguousarray(audio[first:last], dtype=np.float32)
        if previous_end is None or start - previous_end >= config.context_reset_seconds:
            context = None
        prompt = context if config.use_context else None
        decoded = [
            s
            for s in backend.decode(
                chunk_audio,
                previous_text=prompt,
                **({"beam_size": config.beam_size} if config.beam_size != 1 else {}),
            )
            if s.text.strip()
        ]
        _validate_decoded(decoded, end - start)
        issues = quality_issues(decoded, end - start, config)
        segments.extend(_offset_segments(decoded, start, end))
        records.append(Chunk(start, end, issues))
        accepted = " ".join(s.text.strip() for s in decoded).strip()
        # Never propagate a flagged chunk.
        context = (
            " ".join(accepted.split()[-config.context_words :])[-256:]
            if not issues
            else None
        )
        previous_end = end
    return LongFormResult(duration, segments, records, config, list(speech_regions))


class FasterWhisperBackend:
    def __init__(self, model_path, device="cpu", compute_type="int8"):
        from faster_whisper import WhisperModel

        path = Path(model_path)
        required = (
            "model.bin",
            "config.json",
            "tokenizer.json",
            "preprocessor_config.json",
        )
        if not path.is_dir() or not all((path / name).is_file() for name in required):
            raise FileNotFoundError(
                "Expected a complete local CTranslate2 model and tokenizer directory"
            )
        self.model = WhisperModel(
            str(path), device=device, compute_type=compute_type, local_files_only=True
        )

    def decode(self, audio, previous_text=None, beam_size=1, temperature=None):
        from phowhisper.pipeline import TEMPERATURES

        prompt = (
            self.model.hf_tokenizer.encode(previous_text, add_special_tokens=False).ids[
                -64:
            ]
            if previous_text
            else None
        )
        segments, _ = self.model.transcribe(
            audio,
            language="vi",
            task="transcribe",
            beam_size=beam_size,
            best_of=5,
            temperature=TEMPERATURES if temperature is None else temperature,
            condition_on_previous_text=False,
            initial_prompt=prompt,
            vad_filter=False,
            word_timestamps=False,
            without_timestamps=True,
        )
        decoded = [s for s in segments if s.text.strip()]
        if not decoded:
            return []
        # Text-only decoding has no acoustic alignment. Ignore synthetic backend
        # timestamps, not the validator: expose the exact input chunk interval.
        logprobs = [s.avg_logprob for s in decoded if s.avg_logprob is not None]
        no_speech = [s.no_speech_prob for s in decoded if s.no_speech_prob is not None]
        return [
            Segment(
                0,
                len(audio) / SAMPLE_RATE,
                " ".join(s.text.strip() for s in decoded),
                min(logprobs) if logprobs else None,
                max(no_speech) if no_speech else None,
                timestamp_source="chunk",
            )
        ]


def transcribe_longform(
    audio,
    *,
    config=None,
    backend="faster-whisper",
    ct2_model_path=None,
    device=None,
    compute_type=None,
):
    """Transcribe a local file or 16 kHz mono float waveform, without downloads.

    Bundled Silero ONNX VAD and local CT2 only; no downloads or native retry.
    Timestamps describe chunk coverage, not word/utterance alignment.
    """
    config = config or LongFormConfig()
    if backend != "faster-whisper":
        raise ValueError("Native Whisper/GPT-2 is disabled; use CT2 without retry")
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    from phowhisper.pipeline import get_backend, model_path, runtime_options

    device, compute_type = runtime_options(device, compute_type)
    ct2_model_path = Path(ct2_model_path) if ct2_model_path else model_path()
    waveform = (
        decode_audio(str(audio), sampling_rate=SAMPLE_RATE)
        if isinstance(audio, (str, Path))
        else np.asarray(audio)
    )
    # Validate before invoking VAD/model, including malformed waveform inputs.
    if (
        waveform.ndim != 1
        or waveform.size == 0
        or waveform.dtype.kind != "f"
        or not np.isfinite(waveform).all()
        or np.max(np.abs(waveform)) > 1.0
    ):
        raise ValueError("Expected mono floating-point audio in [-1, 1] at 16 kHz")
    waveform = np.ascontiguousarray(waveform, dtype=np.float32)
    timestamps = get_speech_timestamps(
        waveform,
        VadOptions(
            min_silence_duration_ms=500,
            speech_pad_ms=0,
            max_speech_duration_s=config.max_chunk_seconds - 2 * config.padding_seconds,
        ),
    )
    regions = [(s["start"] / SAMPLE_RATE, s["end"] / SAMPLE_RATE) for s in timestamps]
    # VAD-only mode skips silence; full-audio mode cannot trust that classification.
    if not regions and not config.full_audio:
        return run_longform(waveform, None, [], config)
    decoder = get_backend(str(ct2_model_path.resolve()), device, compute_type)
    return run_longform(waveform, decoder, regions, config)
