"""CT2-only local inference. Native Whisper and native/GPT-2 retry are disabled."""

from functools import lru_cache
import math
import os
from pathlib import Path

import numpy as np

DEFAULT_MODEL_PATH = Path("models/official/ct2-preparation-20261116/ct2-small-fp32")
TEMPERATURES = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]


def model_path():
    """CT2 directory, never a native .pt checkpoint or remote model ID."""
    return Path(os.environ.get("PHOWHISPER_CT2_MODEL_PATH", DEFAULT_MODEL_PATH))


def runtime_options(device=None, compute_type=None):
    device = device or os.environ.get("PHOWHISPER_DEVICE", "cpu")
    if device not in {"cpu", "cuda"}:
        raise ValueError("PHOWHISPER_DEVICE must be cpu or cuda")
    compute_type = compute_type or os.environ.get(
        "PHOWHISPER_COMPUTE_TYPE", "float16" if device == "cuda" else "int8"
    )
    if compute_type not in {"int8", "float16", "float32", "int8_float16"}:
        raise ValueError("Unsupported CT2 compute type")
    return device, compute_type


@lru_cache(maxsize=1)
def get_backend(path, device, compute_type):
    """Reuse one CT2 backend per worker; no native fallback or downloads."""
    from phowhisper.longform import FasterWhisperBackend

    return FasterWhisperBackend(path, device=device, compute_type=compute_type)


def get_model():
    device, compute_type = runtime_options()
    return get_backend(str(model_path().resolve()), device, compute_type).model


def transcribe(
    audio_path,
    time_stretch_rate=1.0,
    rescore=False,
    beam_size=1,
    confidence_threshold=None,
    condition_on_previous_text=False,
    previous_text=None,
):
    """CT2 public-style text. Use transcribe_longform for VAD/chunk intervals.

    Old rescoring parameters remain only to reject unsupported native requests.
    Waveforms must already be finite mono floats at 16 kHz in [-1,1].
    """
    if rescore:
        raise ValueError("Native Whisper/GPT-2 rescoring is disabled; use CT2")
    if not math.isfinite(time_stretch_rate) or time_stretch_rate != 1.0:
        raise ValueError("Time stretching is disabled in the CT2 runtime")
    if not isinstance(beam_size, int) or beam_size < 1:
        raise ValueError("beam_size must be a positive integer")
    if isinstance(audio_path, (str, Path)):
        from faster_whisper.audio import decode_audio

        audio = decode_audio(str(audio_path), sampling_rate=16000)
    else:
        audio = np.asarray(audio_path)
    if (
        audio.ndim != 1
        or not audio.size
        or audio.dtype.kind != "f"
        or not np.isfinite(audio).all()
        or np.max(np.abs(audio)) > 1
    ):
        raise ValueError(
            "Expected finite mono floating-point audio at 16 kHz in [-1,1]"
        )
    segments, _ = get_model().transcribe(
        np.ascontiguousarray(audio, dtype=np.float32),
        language="vi",
        task="transcribe",
        beam_size=beam_size,
        best_of=5,
        temperature=TEMPERATURES,
        without_timestamps=True,
        word_timestamps=False,
        condition_on_previous_text=condition_on_previous_text,
        initial_prompt=previous_text if condition_on_previous_text else None,
        vad_filter=False,
    )
    return " ".join(s.text.strip() for s in segments if s.text.strip())


def main():
    from phowhisper.cli import main as cli_main

    cli_main()


if __name__ == "__main__":
    main()
