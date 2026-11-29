"""CT2-only VAD chunks with honest original-file chunk intervals.

Waveform inputs MUST be mono float samples at 16 kHz. This is file transcription,
not streaming: the decoded waveform is resident in memory. No runtime downloads.
"""

from dataclasses import asdict, dataclass, field
import math
from pathlib import Path
import re
import zlib

import numpy as np

SAMPLE_RATE = 16000

# Fixed exploratory policy: no reference-aware selection or learned confidence.
CONTROL_POLICY = {
    "version": "ct2-selective-v1",
    "max_retry_fraction": 0.25,
    "low_logprob": -0.35,
    "short_seconds": 2.0,
    "retry_beam_size": 5,
    "retry_temperature": 0.0,
    "min_logprob_gain": 0.08,
    "min_length_ratio": 0.75,
    "max_length_ratio": 1.25,
}


@dataclass(frozen=True)
class LongFormConfig:
    max_chunk_seconds: float = 25.0
    padding_seconds: float = 0.2
    merge_gap_seconds: float = 0.5
    low_logprob: float = -1.0
    no_speech_threshold: float = 0.6
    max_compression_ratio: float = 2.4
    max_words_per_second: float = 6.0
    rescore_hard: bool = False
    use_context: bool = False
    context_words: int = 32
    context_reset_seconds: float = 3.0
    beam_size: int = 1
    decode_control: bool = False
    full_audio: bool = True

    def __post_init__(self):
        if type(self.decode_control) is not bool or (
            self.decode_control
            and (self.beam_size != 1 or self.use_context or self.rescore_hard)
        ):
            raise ValueError(
                "decode_control requires beam1, context off and native retry off"
            )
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
    retried: bool = False
    retry_status: str = "not_requested"
    control: dict | None = None


@dataclass
class LongFormResult:
    duration: float
    segments: list[Segment]
    chunks: list[Chunk]
    config: LongFormConfig
    speech_regions: list[tuple[float, float]] = field(default_factory=list)
    first_pass_text: str | None = None

    @property
    def text(self):
        return " ".join(s.text.strip() for s in self.segments if s.text.strip())

    def to_dict(self):
        return {
            **asdict(self),
            "text": self.text,
            "decode_controller": dict(CONTROL_POLICY)
            if self.config.decode_control
            else None,
        }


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


def _decode_text(decoded):
    return " ".join(s.text.strip() for s in decoded if s.text.strip())


def _min_logprob(decoded):
    scores = [s.avg_logprob for s in decoded if s.avg_logprob is not None]
    return min(scores) if scores else None


def _choose_retry(original, candidate, seconds, config):
    before, after = _decode_text(original), _decode_text(candidate)
    if not after:
        return False, "empty_retry"
    if " ".join(before.casefold().split()) == " ".join(after.casefold().split()):
        return False, "unchanged"
    if quality_issues(candidate, seconds, config):
        return False, "retry_quality_flags"
    if not before:
        return True, "nonempty_recovery_unverified"
    if re.findall(r"\d+(?:[.,]\d+)*", before) != re.findall(r"\d+(?:[.,]\d+)*", after):
        return False, "digits_changed"
    ratio = len(after.split()) / len(before.split())
    if (
        not CONTROL_POLICY["min_length_ratio"]
        <= ratio
        <= CONTROL_POLICY["max_length_ratio"]
    ):
        return False, "length_guard"
    first_score, retry_score = _min_logprob(original), _min_logprob(candidate)
    if first_score is None or retry_score is None:
        return False, "score_unavailable"
    if retry_score < first_score:
        return False, "acoustic_not_better"
    if quality_issues(original, seconds, config):
        return True, "quality_flags_cleared_unverified"
    if retry_score - first_score >= CONTROL_POLICY["min_logprob_gain"]:
        return True, "score_margin_with_guards_unverified"
    return False, "insufficient_score_gain"


def _control_decode(audio, backend, passes, records, config):
    """Reference-free, bounded two-pass CT2 control. Selection is heuristic only."""
    flagged = []
    for index, (decoded, record) in enumerate(zip(passes, records)):
        reasons = list(record.issues)
        score = _min_logprob(decoded)
        if score is not None and score < CONTROL_POLICY["low_logprob"]:
            reasons.append("uncertain")
        if record.end - record.start <= CONTROL_POLICY["short_seconds"]:
            reasons.append("short_chunk")
        if reasons:
            record.control = {
                "reasons": reasons,
                "first_pass_text": _decode_text(decoded),
                "first_pass_avg_logprob": score,
                "first_pass_segments": [asdict(s) for s in decoded],
                "decision_reason": "budget_skipped",
            }
            record.retry_status = "budget_skipped"
            flagged.append(index)
    # Existing quality flags first, then number of signals, then lowest score.
    ranked = sorted(
        flagged,
        key=lambda i: (
            bool(records[i].issues),
            len(records[i].control["reasons"]),
            -(_min_logprob(passes[i]) or 0.0),
        ),
        reverse=True,
    )
    budget = (
        max(1, math.floor(len(records) * CONTROL_POLICY["max_retry_fraction"]))
        if records
        else 0
    )
    for index in ranked[:budget]:
        record = records[index]
        record.retried = True
        first, last = round(record.start * SAMPLE_RATE), round(record.end * SAMPLE_RATE)
        chunk_audio = np.ascontiguousarray(audio[first:last], dtype=np.float32)
        try:
            candidate = [
                s
                for s in backend.decode(
                    chunk_audio,
                    previous_text=None,
                    beam_size=CONTROL_POLICY["retry_beam_size"],
                    temperature=CONTROL_POLICY["retry_temperature"],
                )
                if s.text.strip()
            ]
            _validate_decoded(candidate, record.end - record.start)
            accepted, reason = _choose_retry(
                passes[index], candidate, record.end - record.start, config
            )
            record.control.update(
                {
                    "candidate_text": _decode_text(candidate),
                    "candidate_avg_logprob": _min_logprob(candidate),
                    "candidate_issues": quality_issues(
                        candidate, record.end - record.start, config
                    ),
                    "candidate_segments": [asdict(s) for s in candidate],
                    "decision_reason": reason,
                }
            )
            record.retry_status = (
                "selected_unverified"
                if accepted
                else "unchanged"
                if reason == "unchanged"
                else "rejected"
            )
            if accepted:
                passes[index] = candidate
        except Exception as exc:
            # Preserve the completed first pass; no exception paths/transcripts in logs.
            record.retry_status = "failed"
            record.control.update(
                decision_reason="retry_failed", failure_type=type(exc).__name__
            )
    return [
        s
        for decoded, record in zip(passes, records)
        for s in _offset_segments(decoded, record.start, record.end)
    ]


def run_longform(audio, backend, speech_regions, config, retry=None):
    """Orchestrate already-detected speech. Backend timestamps are chunk-relative.

    Retry is attempted once per flagged chunk. Original issues remain visible:
    GPT-2 ranking cannot certify correctness. Failed/empty/repetitive retry keeps
    the first pass. Retry text has only a chunk interval, not forced alignment.
    """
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
    if config.rescore_hard and retry is None and chunks:
        raise ValueError("rescore_hard requires a retry function")
    segments, records, passes = [], [], []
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
        record = Chunk(start, end, issues)
        if issues and config.rescore_hard:
            record.retried = True
            try:
                text = retry(chunk_audio, previous_text=prompt).strip()
                candidate = [Segment(0, end - start, text, timestamp_source="chunk")]
                if quality_issues(candidate, end - start, config):
                    record.retry_status = "rejected"
                else:
                    decoded = candidate
                    record.retry_status = "selected_unverified"
            except Exception:
                # No paths/transcripts/exception payloads in the public result.
                record.retry_status = "failed"
        segments.extend(_offset_segments(decoded, start, end))
        if config.decode_control:
            passes.append(decoded)
        records.append(record)
        accepted = " ".join(s.text.strip() for s in decoded).strip()
        # Never propagate a flagged chunk, even after a plausible text-only retry.
        context = (
            " ".join(accepted.split()[-config.context_words :])[-256:]
            if not issues
            else None
        )
        previous_end = end
    first_pass_text = " ".join(s.text.strip() for s in segments if s.text.strip())
    if config.decode_control:
        # All first passes finish before retries: no retry RNG/context contamination
        # of later first-pass chunks, and budget goes to the highest-ranked flags.
        segments = _control_decode(audio, backend, passes, records, config)
    return LongFormResult(
        duration, segments, records, config, list(speech_regions), first_pass_text
    )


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
    if backend != "faster-whisper" or config.rescore_hard:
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
