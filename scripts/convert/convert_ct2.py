"""Explicit offline HF Whisper-small -> CTranslate2 preparation, never inference.

Architecture validation does not establish model origin. Supply an approved,
complete local snapshot of the pinned PhoWhisper-small revision.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate_source(source):
    source = Path(source).resolve()
    config = json.loads((source / "config.json").read_text(encoding="utf-8"))
    expected = {
        "model_type": "whisper",
        "d_model": 768,
        "encoder_layers": 12,
        "decoder_layers": 12,
        "encoder_attention_heads": 12,
        "decoder_attention_heads": 12,
        "num_mel_bins": 80,
        "vocab_size": 51865,
        "max_source_positions": 1500,
        "max_target_positions": 448,
    }
    if any(config.get(key) != value for key, value in expected.items()):
        raise ValueError("Expected a multilingual HF Whisper-small snapshot")
    for name in ("tokenizer.json", "preprocessor_config.json"):
        if not (source / name).is_file():
            raise ValueError(f"Incomplete local snapshot: missing {name}")
    if not any(source.glob("*.safetensors")):
        raise ValueError(
            "Supply approved safetensors weights (including shards if needed)"
        )
    return source


def convert(source, output, quantization="float32"):
    source = validate_source(source)
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Output exists; choose a new directory")
    if source == output or source in output.parents:
        raise ValueError("Output must be outside the source snapshot")
    files = sorted(p for p in source.rglob("*") if p.is_file())
    before = {str(p.relative_to(source)): digest(p) for p in files}
    # Set before importing transformers through the converter; local inputs only.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    from ctranslate2.converters import TransformersConverter

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix="ct2-convert-") as temp:
        staging = Path(temp) / "model"
        converter = TransformersConverter(
            str(source),
            copy_files=["tokenizer.json", "preprocessor_config.json"],
            load_as_float16=False,
        )
        converter.convert(str(staging), quantization=quantization)
        if not (staging / "model.bin").is_file():
            raise ValueError("Conversion did not produce model.bin")
        if before != {str(p.relative_to(source)): digest(p) for p in files}:
            raise ValueError("Source changed during conversion")
        import ctranslate2

        record = {
            "format": "phowhisper-ct2-v1",
            "source_files_sha256": before,
            "quantization": quantization,
            "ctranslate2": ctranslate2.__version__,
            "output_files_sha256": {
                p.name: digest(p) for p in staging.iterdir() if p.is_file()
            },
            "origin_verified": False,
        }
        (staging / "conversion.json").write_text(
            json.dumps(record, indent=2) + "\n",
            encoding="utf-8",
        )
        # Refuse an output appearing during conversion; never overwrite artifacts.
        if output.exists():
            raise FileExistsError("Output appeared during conversion")
        staging.rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, required=True, help="Complete local HF small snapshot"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--quantization",
        choices=("float32", "float16", "int8", "int8_float16"),
        default="float32",
    )
    args = parser.parse_args()
    convert(args.source, args.output, args.quantization)


if __name__ == "__main__":
    main()
