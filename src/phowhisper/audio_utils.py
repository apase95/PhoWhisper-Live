"""Prepare and plot audio for the backend.

Librosa loads mono 16 kHz audio; soundfile writes PCM. Matplotlib creates
figures. Time stretching uses an ffmpeg process. Errors reach the caller.
"""

from pathlib import Path

import librosa
import librosa.display
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from matplotlib.figure import Figure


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
