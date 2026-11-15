"""Prepare and plot audio for the backend.

Librosa loads mono 16 kHz audio; soundfile writes PCM. Matplotlib creates
figures. Time stretching uses an ffmpeg process. Errors reach the caller.
"""

import math
import subprocess
from pathlib import Path

import librosa
import librosa.display
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from matplotlib.figure import Figure


def _build_atempo_filter(rate: float) -> str:
    """Split a positive rate into atempo factors in [0.5, 2]."""
    filters = []
    current = rate
    while current < 0.5:
        filters.append("atempo=0.5")
        current /= 0.5
    while current > 2.0:
        filters.append("atempo=2.0")
        current /= 2.0
    filters.append(f"atempo={current}")
    return ",".join(filters)


def apply_time_stretch(audio: np.ndarray, rate: float, sr: int = 16_000) -> np.ndarray:
    """Change mono audio speed with ffmpeg atempo, keeping pitch.

    Default to 16 kHz. Rates above 1 speed up audio; rates below 1 slow it.
    Reject nonpositive rates. Return the input for a near-1 rate or empty audio.
    Clip to [-1, 1], convert through 16-bit PCM, and return float32 samples.
    Require ffmpeg on PATH and let process errors reach the caller.
    """
    if rate <= 0:
        raise ValueError("Time-stretch rate must be positive")
    if math.isclose(rate, 1.0, rel_tol=1e-5):
        return audio
    if audio.size == 0:
        return audio

    pcm_bytes = (np.clip(audio, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "s16le",
        "-ar",
        str(sr),
        "-ac",
        "1",
        "-i",
        "pipe:0",
        "-filter:a",
        _build_atempo_filter(rate),
        "-f",
        "s16le",
        "-ar",
        str(sr),
        "-ac",
        "1",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, input=pcm_bytes, capture_output=True, check=True)
    return np.frombuffer(proc.stdout, np.int16).flatten().astype(np.float32) / 32768.0


def convert_to_16khz_mono(input_path: str, output_path: str) -> None:
    """Write mono 16 kHz PCM_16 audio, creating parent directories as needed.

    Return no data. An existing output file may be overwritten.
    """
    audio, _ = librosa.load(input_path, sr=16_000, mono=True)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output, audio, 16_000, subtype="PCM_16")


def create_logmel_spectrogram(audio_path: str) -> Figure:
    """Plot 80 Mel bands with FFT 400 and hop 160 at 16 kHz.

    Convert power to dB relative to its peak. Reject empty audio.
    The caller must save or close the returned figure.
    """
    audio, sample_rate = librosa.load(audio_path, sr=16_000, mono=True)
    if audio.size == 0:
        raise ValueError("Audio file is empty")

    mel = librosa.feature.melspectrogram(
        y=audio, sr=sample_rate, n_mels=80, n_fft=400, hop_length=160
    )
    log_mel = librosa.power_to_db(mel, ref=np.max)

    figure, axis = plt.subplots(figsize=(10, 4))
    image = librosa.display.specshow(
        log_mel,
        sr=sample_rate,
        hop_length=160,
        x_axis="time",
        y_axis="mel",
        ax=axis,
    )
    axis.set(title="Log-Mel Spectrogram", xlabel="Time", ylabel="Mel frequency")
    figure.colorbar(image, ax=axis, format="%+2.0f dB")
    figure.tight_layout()
    return figure
