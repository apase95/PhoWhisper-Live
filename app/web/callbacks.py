"""Validate local WAV input and keep internal failures out of UI errors."""

from pathlib import Path

import gradio as gr
import soundfile as sf


def _require_wav(path):
    """Check readable, nonempty WAV content, not just the extension."""
    try:
        if not path or Path(path).suffix.lower() != ".wav":
            raise ValueError
        with sf.SoundFile(path) as audio:
            if audio.format not in {"WAV", "WAVEX", "RF64"} or not audio.frames:
                raise ValueError
            duration = audio.frames / audio.samplerate
            # Read all frames in bounded blocks to detect damaged payloads.
            frames = sum(len(block) for block in audio.blocks(blocksize=65536))
            if frames != audio.frames:
                raise ValueError
        return duration
    except Exception:
        raise gr.Error("Choose a nonempty, readable WAV file.") from None


def clear_outputs():
    """Invalidate results when input changes or is deleted."""
    return None, ""


def render_spectrogram(path):
    """Return a detached figure that Gradio can serialize without leaking it."""
    if not path:
        return None
    _require_wav(path)
    import matplotlib.pyplot as plt
    from phowhisper.audio_utils import create_logmel_spectrogram

    before = set(plt.get_fignums())
    try:
        return create_logmel_spectrogram(path)
    except Exception:
        raise gr.Error("Unable to plot this WAV file.") from None
    finally:
        for number in set(plt.get_fignums()) - before:
            plt.close(number)


def run_transcription(path, rescore=False):
    """CT2 only; reject disabled native rescoring before model loading."""
    _require_wav(path)
    if rescore:
        raise gr.Error("Native/GPT-2 rescoring is disabled. Use CT2 mode.")
    try:
        from phowhisper.pipeline import transcribe

        return transcribe(path, rescore=rescore)
    except Exception:
        raise gr.Error(
            "Transcription failed. Check local model setup and WAV input."
        ) from None
