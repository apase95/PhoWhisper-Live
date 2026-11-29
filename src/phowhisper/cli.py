"""CT2 text CLI; --help does not import model dependencies."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="PhoWhisper-small CT2 transcription")
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument("--beam-size", type=int, default=1)
    args = parser.parse_args()
    if not args.audio.is_file():
        parser.error("--audio must be a local file")
    from phowhisper.pipeline import transcribe

    print(transcribe(args.audio, beam_size=args.beam_size))


if __name__ == "__main__":
    main()
