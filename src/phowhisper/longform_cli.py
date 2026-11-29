"""Separate, file-based long-form CLI; --help needs no model dependencies."""

import argparse
import json
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Vietnamese long-form ASR with local VAD"
    )
    parser.add_argument("--audio", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Private JSON output; refuses overwrite",
    )
    parser.add_argument(
        "--backend", choices=("faster-whisper",), default="faster-whisper"
    )
    parser.add_argument("--ct2-model", type=Path)
    parser.add_argument(
        "--device",
        choices=("cpu", "cuda"),
        default=None,
        help="CT2 device; defaults to PHOWHISPER_DEVICE or cpu",
    )
    parser.add_argument(
        "--compute-type",
        choices=("int8", "float16", "float32", "int8_float16"),
        default=None,
    )
    parser.add_argument(
        "--context",
        action="store_true",
        help="Short context from unflagged neighboring chunks only",
    )
    parser.add_argument(
        "--decode-control",
        action="store_true",
        help="Experimental bounded CT2 retry controller; context must be off",
    )
    parser.add_argument("--max-chunk-seconds", type=float, default=25)
    parser.add_argument(
        "--padding-seconds", type=float, help="Audio retained around speech"
    )
    parser.add_argument(
        "--merge-gap-seconds",
        type=float,
        help="Maximum gap to merge between speech regions",
    )
    parser.add_argument(
        "--full-audio",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Decode every sample (default); --no-full-audio skips VAD gaps",
    )
    args = parser.parse_args()
    if not args.audio.is_file():
        parser.error("--audio must be a local file")
    if args.output.exists():
        parser.error("--output already exists")
    from phowhisper.longform import LongFormConfig, transcribe_longform

    chunk_overrides = {
        key: getattr(args, key)
        for key in ("padding_seconds", "merge_gap_seconds")
        if getattr(args, key) is not None
    }
    try:
        config = LongFormConfig(
            max_chunk_seconds=args.max_chunk_seconds,
            full_audio=args.full_audio,
            use_context=args.context,
            decode_control=args.decode_control,
            **chunk_overrides,
        )
    except ValueError as exc:
        parser.error(str(exc))
    result = transcribe_longform(
        args.audio,
        config=config,
        backend=args.backend,
        ct2_model_path=args.ct2_model,
        device=args.device,
        compute_type=args.compute_type,
    )
    payload = result.to_dict()
    payload["backend"] = args.backend
    # Transcript is private user data: never print it to shared process logs.
    descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
