"""Print runtime versions and checkpoint availability without loading weights."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import torch
import whisper

from phowhisper.pipeline import model_path


def main():
    """Report availability only; this is not an artifact compatibility check."""
    print("PyTorch:", torch.__version__)
    print("OpenAI Whisper:", getattr(whisper, "__version__", "unknown"))
    print("CUDA available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))
        print("VRAM:", torch.cuda.get_device_properties(0).total_memory / 1024**3, "GB")
    print("Checkpoint:", model_path())
    print("Checkpoint exists:", model_path().is_file())


if __name__ == "__main__":
    main()
