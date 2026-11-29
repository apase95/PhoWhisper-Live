"""Matched, local-only VietMed100 runtime experiment. No training or downloads.

Each mode runs in a fresh process. Inputs are complete short clips, no VAD,
context or GPT-2. Native/CT2 use production adapters (temperature 0, beam 1,
timestamps on); native-public is a separate legacy-workflow reference.
"""

import argparse
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import platform
import random
import resource
import statistics
import subprocess
import time


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_rows(root):
    import numpy as np
    import soundfile as sf

    root = Path(root).resolve()
    rows, ids, hashes = [], set(), set()
    for split, count in (("train", 70), ("dev", 15), ("test", 15)):
        source = json.loads((root / f"{split}.json").read_text())
        if len(source) != count:
            raise ValueError("Expected frozen 70/15/15 manifests")
        for row in source:
            path = Path(row["audio_path"]).resolve()
            if (
                path.parent != root
                or row["split"] != split
                or not row["reference"].strip()
            ):
                raise ValueError("Invalid local manifest row")
            checksum = sha(path)
            if checksum != row["sha256"] or row["id"] in ids or checksum in hashes:
                raise ValueError("Audio hash mismatch or duplicate sample")
            with sf.SoundFile(path) as audio:
                duration = len(audio) / audio.samplerate
                if (
                    audio.channels != 1
                    or audio.samplerate != 16000
                    or audio.format != "WAV"
                ):
                    raise ValueError("Expected mono WAV 16 kHz audio")
                if (
                    not 0 < duration <= 30
                    or abs(duration - row["actual_duration"]) > 1 / 16000
                ):
                    raise ValueError("Audio duration mismatch")
                samples = audio.read(dtype="float32")
                if len(samples) != len(audio) or not np.isfinite(samples).all():
                    raise ValueError("Truncated/nonfinite audio")
            rows.append(dict(row, audio_path=str(path), measured_duration=duration))
            ids.add(row["id"])
            hashes.add(checksum)
    return rows


def summarize(predictions):
    import jiwer
    from phowhisper.text.normalization import normalize_vietnamese

    if not predictions or len({p["id"] for p in predictions}) != len(predictions):
        raise ValueError("Expected nonempty unique predictions")
    refs = [normalize_vietnamese(p["reference"]) for p in predictions]
    hyps = [normalize_vietnamese(p["hypothesis"]) for p in predictions]
    words = jiwer.process_words(refs, hyps)
    chars = jiwer.process_characters(refs, hyps)
    times = sorted(p["seconds"] for p in predictions)
    duration = sum(p["duration"] for p in predictions)
    return {
        "samples": len(predictions),
        "wer": words.wer,
        "cer": chars.cer,
        "word_sdi": [words.substitutions, words.deletions, words.insertions],
        "character_sdi": [chars.substitutions, chars.deletions, chars.insertions],
        "exact_matches": sum(a == b for a, b in zip(refs, hyps)),
        "audio_seconds": duration,
        "inference_seconds": sum(times),
        "rtf": sum(times) / duration,
        "median_seconds": statistics.median(times),
        "p95_nearest_rank_seconds": times[math.ceil(0.95 * len(times)) - 1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode",
        choices=("native", "ct2", "native-public", "ct2-public"),
        required=True,
    )
    parser.add_argument("--data", type=Path, default=Path("data/benchmark/vietmed100"))
    parser.add_argument(
        "--native-model", type=Path, default=Path("models/phowhisper-small.pt")
    )
    parser.add_argument("--ct2-model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument(
        "--limit", type=int, default=100, help="Less than 100 is a pilot only"
    )
    args = parser.parse_args()
    if not 1 <= args.limit <= 100 or args.repeats < 1:
        parser.error("Invalid limit/repeats")
    args.output.mkdir(parents=True, exist_ok=False)
    os.chmod(args.output, 0o700)
    os.environ.update(
        {
            "PHOWHISPER_DEVICE": "cuda",
            "PHOWHISPER_MODEL_PATH": str(args.native_model.resolve()),
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        }
    )
    rows = load_rows(args.data)
    warmup = next(r for r in rows if r["split"] == "dev")
    rows = rows[: args.limit]
    tracked = [args.data / f"{s}.json" for s in ("train", "dev", "test")]
    tracked += [Path(r["audio_path"]) for r in rows]
    tracked += [
        args.native_model,
        *sorted(p for p in args.ct2_model.iterdir() if p.is_file()),
    ]
    tracked += [
        Path(__file__),
        Path("src/phowhisper/longform.py"),
        Path("src/phowhisper/pipeline.py"),
        Path("src/phowhisper/text/normalization.py"),
    ]
    before = {str(p): sha(p) for p in tracked}
    (args.output / "inputs.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    )
    (args.output / "before.json").write_text(json.dumps(before, indent=2) + "\n")
    import numpy as np
    import soundfile as sf
    import torch
    import ctranslate2
    from phowhisper.longform import NativeBackend, FasterWhisperBackend
    from phowhisper.pipeline import transcribe

    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    torch.set_num_threads(4)
    ctranslate2.set_random_seed(42)
    if not torch.cuda.is_available():
        raise RuntimeError("This matched experiment requires CUDA; no CPU fallback")
    started = time.perf_counter()
    if args.mode.startswith("ct2"):
        backend = FasterWhisperBackend(
            args.ct2_model, device="cuda", compute_type="float16"
        )
    else:
        backend = NativeBackend()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - started

    def decode(row):
        audio, rate = sf.read(row["audio_path"], dtype="float32")
        if rate != 16000:
            raise ValueError("Unexpected sampling rate")
        if args.mode == "native-public":
            return transcribe(audio, rescore=False, condition_on_previous_text=False)
        if args.mode == "ct2-public":
            segments, _ = backend.model.transcribe(
                audio,
                language="vi",
                task="transcribe",
                beam_size=1,
                temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
                best_of=5,
                condition_on_previous_text=False,
                without_timestamps=True,
                vad_filter=False,
                word_timestamps=False,
            )
            return " ".join(s.text.strip() for s in segments).strip()
        return " ".join(
            s.text.strip() for s in backend.decode(audio, previous_text=None)
        ).strip()

    started = time.perf_counter()
    decode(warmup)
    torch.cuda.synchronize()
    warmup_seconds = time.perf_counter() - started
    results, canonical, differences = [], None, []
    for repeat in range(args.repeats):
        predictions = []
        with (args.output / f"predictions-{repeat}.jsonl").open(
            "x", encoding="utf-8"
        ) as stream:
            for index, row in enumerate(rows):
                torch.cuda.synchronize()
                started = time.perf_counter()
                hypothesis = decode(row)
                torch.cuda.synchronize()
                seconds = time.perf_counter() - started
                record = {
                    "id": row["id"],
                    "split": row["split"],
                    "reference": row["reference"],
                    "hypothesis": hypothesis,
                    "audio_sha256": row["sha256"],
                    "duration": row["measured_duration"],
                    "seconds": seconds,
                }
                stream.write(
                    json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
                )
                stream.flush()
                predictions.append(record)
                if (index + 1) % 25 == 0:
                    print(
                        f"{args.mode}: repeat {repeat + 1}, {index + 1}/{len(rows)}",
                        flush=True,
                    )
        hypotheses = [r["hypothesis"] for r in predictions]
        differences.append(
            0
            if canonical is None
            else sum(a != b for a, b in zip(canonical, hypotheses))
        )
        canonical = canonical or hypotheses
        results.append(
            {
                "all": summarize(predictions),
                **{
                    s: summarize([p for p in predictions if p["split"] == s])
                    for s in ("train", "dev", "test")
                    if any(p["split"] == s for p in predictions)
                },
            }
        )
    after = {str(p): sha(p) for p in tracked}
    if before != after:
        raise ValueError("Inputs/model/source changed during execution")
    packages = {
        name: version(name)
        for name in (
            "torch",
            "openai-whisper",
            "faster-whisper",
            "ctranslate2",
            "av",
            "onnxruntime",
            "transformers",
            "tokenizers",
            "numpy",
            "soundfile",
            "jiwer",
            "nvidia-cublas-cu12",
        )
    }
    report = {
        "status": "completed",
        "mode": args.mode,
        "pilot": args.limit < 100,
        "device": torch.cuda.get_device_name(),
        "precision": "float16",
        "batch_size": 1,
        "seed": 42,
        "threads": 4,
        "vad": False,
        "context": False,
        "gpt2": False,
        "decode": "public fallback, timestamps off"
        if args.mode.endswith("public")
        else "temperature=0, beam=1, timestamps on",
        "normalization": "project NFC/casefold/punctuation-to-space; CER includes spaces; no tone harmonization",
        "timing": "synchronized soundfile I/O + full decode; load/warmup excluded",
        "environment": {
            "python": platform.python_version(),
            "packages": packages,
            "torch_cuda": torch.version.cuda,
            "git_head": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            "dirty": bool(
                subprocess.check_output(["git", "status", "--porcelain"], text=True)
            ),
        },
        "model_load_seconds": load_seconds,
        "warmup_seconds": warmup_seconds,
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "inputs_unchanged": True,
        "files_sha256": before,
        "repeat_hypothesis_differences_vs_first": differences,
        "repetitions": results,
        "median_total_inference_seconds": statistics.median(
            r["all"]["inference_seconds"] for r in results
        ),
    }
    (args.output / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(
        json.dumps(
            {
                "status": "completed",
                "mode": args.mode,
                "pilot": report["pilot"],
                "samples": len(rows),
                "wer": results[0]["all"]["wer"],
                "cer": results[0]["all"]["cer"],
                "median_total_inference_seconds": report[
                    "median_total_inference_seconds"
                ],
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
