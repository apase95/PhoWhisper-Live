"""Run Vietnamese speech recognition from a local native checkpoint.

Load LM code only for rescoring. Fast mode uses Whisper transcribe.
Return the selected text without changing its tone marks.
"""

import argparse
import math
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
import whisper

DEFAULT_MODEL_PATH = Path("models/phowhisper-small.pt")


def model_path() -> Path:
    """Use the environment override or the default path relative to cwd."""
    return Path(os.environ.get("PHOWHISPER_MODEL_PATH", DEFAULT_MODEL_PATH))


@lru_cache(maxsize=1)
def get_model():
    """Cache one model on CPU by default; PHOWHISPER_DEVICE can select CUDA.

    Raise FileNotFoundError with conversion advice for a missing checkpoint.
    Environment or file changes do not clear the cache.
    """
    path = model_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy checkpoint {path}. "
            "Hãy chuyển đổi bằng scripts/convert/convert_phowhisper.py hoặc "
            "kích hoạt bản small đã xác minh bằng scripts/models/activate_small.py."
        )
    from phowhisper.artifacts import verify_small_dims

    device = os.environ.get("PHOWHISPER_DEVICE", "cpu")
    if device not in {"cpu", "cuda"}:
        raise ValueError("PHOWHISPER_DEVICE must be cpu or cuda")
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    verify_small_dims(checkpoint["dims"])
    del checkpoint
    model = whisper.load_model(str(path), device=device)
    verify_small_dims(model.dims)
    return model


def transcribe(
    audio_path: str | np.ndarray,
    time_stretch_rate: float = 1.0,
    rescore: bool = False,
    beam_size: int = 5,
    confidence_threshold: float | None = -0.020,
    condition_on_previous_text: bool = False,
    previous_text: str | None = None,
) -> str:
    """Return a transcript with leading and trailing whitespace removed.

    Keep the original speed and disable rescoring and previous-text context
    by default. Use previous_text only for a rescore prompt when context is on.
    Rescoring reads only the first window; it does not split long files.
    Pass beam_size and confidence_threshold to the rescorer; None disables
    the gate. Speed changes need ffmpeg. Enable FP16 only with CUDA.
    Audio, model loading, and decoding errors reach the caller.
    """
    use_fp16 = str(get_model().device).startswith("cuda")
    audio_input: str | np.ndarray = audio_path
    if not math.isclose(time_stretch_rate, 1.0, rel_tol=1e-5):
        from phowhisper.audio_utils import apply_time_stretch

        audio = whisper.load_audio(audio_path)
        audio_input = apply_time_stretch(audio, time_stretch_rate)

    # Keep optional LM dependencies out of fast mode.
    if rescore:
        from phowhisper.rescorer import rescore_audio

        prompt_options = (
            {"previous_text": previous_text}
            if condition_on_previous_text and previous_text is not None
            else {}
        )
        return rescore_audio(
            audio_input=audio_input,
            whisper_model=get_model(),
            beam_size=beam_size,
            confidence_threshold=confidence_threshold,
            **prompt_options,
        )

    result = get_model().transcribe(
        audio_input,
        language="vi",
        task="transcribe",
        fp16=use_fp16,
        without_timestamps=True,
        condition_on_previous_text=condition_on_previous_text,
    )
    return result["text"].strip()


def main() -> None:
    """Check the CLI audio path and print the transcript.

    Thresholds below -100 disable the gate in this CLI, not in the API.
    """
    parser = argparse.ArgumentParser(
        description="PhoWhisper + GPT-2: Vietnamese Speech-to-Text"
    )
    parser.add_argument("--audio", required=True, help="Path to input audio file")
    parser.add_argument(
        "--time-stretch-rate",
        type=float,
        default=1.0,
        help="Speech rate adjustment (e.g. 0.9 for fast speech)",
    )
    parser.add_argument(
        "--rescore",
        action="store_true",
        help="Enable accurate mode with N-best Language Model rescoring (Beam 5 + GPT-2)",
    )
    parser.add_argument(
        "--beam-size",
        type=int,
        default=5,
        help="Beam size when rescoring is enabled (default: 5)",
    )
    parser.add_argument(
        "--confidence-threshold",
        type=float,
        default=-0.020,
        help="Acoustic confidence threshold to skip LM rescoring (default: -0.020; set to -999 to disable)",
    )
    args = parser.parse_args()

    audio_path = Path(args.audio)
    if not audio_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {audio_path}")

    conf_th = None if args.confidence_threshold < -100.0 else args.confidence_threshold
    print("Transcript:")
    print(
        transcribe(
            str(audio_path),
            time_stretch_rate=args.time_stretch_rate,
            rescore=args.rescore,
            beam_size=args.beam_size,
            confidence_threshold=conf_th,
        )
    )


if __name__ == "__main__":
    main()
