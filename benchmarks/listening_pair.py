"""Evaluate local listening samples against CURRENT user-edited transcript files.

Freeze references separately; never overwrite the download manifest/transcripts.
No training, downloads, reference prompts, context or GPT-2. CUDA workers run
sequentially in separate processes. All workflows decode the same 16 kHz PyAV
waveform; the original audio remains unchanged.
"""

import argparse
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import random
import resource
import statistics
import subprocess
import time

from benchmarks.ct2_vietmed import sha, summarize


NORMALIZATION = "NFC/casefold/punctuation-to-space/collapsed whitespace; accents and digits retained; CER includes spaces; no number/tone/brand harmonization"


def freeze_inputs(source, output, samples=None):
    import hashlib
    import soundfile as sf

    source, output = Path(source).resolve(), Path(output).resolve()
    previous = json.loads((source / "manifest.json").read_text())
    if samples:
        selected = set(samples)
        available = {Path(r["audio_filename"]).stem for r in previous}
        if not selected <= available:
            raise ValueError("Unknown sample number")
        previous = [r for r in previous if Path(r["audio_filename"]).stem in selected]
    output.mkdir(parents=True, exist_ok=False)
    os.chmod(output, 0o700)
    references = output / "references"
    references.mkdir()
    rows = []
    for item in previous:
        index = item["row_index"]
        audio = source / item["audio_filename"]
        transcript = source / item["transcript_filename"]
        if sha(audio) != item["audio_sha256"]:
            raise ValueError(f"Audio changed since download: {index}")
        # Intentionally do NOT compare against the old transcript hash as a gate.
        raw = transcript.read_bytes()
        checksum = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8-sig").strip()
        if not text:
            raise ValueError("Empty edited reference")
        snapshot = references / transcript.name
        snapshot.write_bytes(raw)
        info = sf.info(audio)
        if (
            info.channels != 1
            or abs(info.duration - item["actual_duration_seconds"]) > 0.01
        ):
            raise ValueError("Audio metadata mismatch")
        rows.append(
            {
                "id": str(index),
                "audio_path": str(audio),
                "audio_sha256": sha(audio),
                "duration": info.duration,
                "original_sample_rate": info.samplerate,
                "reference_source": str(transcript),
                "reference_snapshot": str(snapshot),
                "reference_sha256": checksum,
                "download_reference_sha256": item["transcript_sha256"],
                "reference_changed_since_download": checksum
                != item["transcript_sha256"],
                "reference": text,
                "reference_status": "user-supplied human-corrected; no independent human audit by the runner",
            }
        )
    (output / "inputs.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "frozen_at.json").write_text(
        json.dumps(
            {
                "utc": datetime.now(timezone.utc).isoformat(),
                "normalization": NORMALIZATION,
                "source_download_manifest_sha256": sha(source / "manifest.json"),
            },
            indent=2,
        )
        + "\n"
    )
    return rows


def score_pair(reference, hypothesis):
    import jiwer
    from phowhisper.text.normalization import normalize_vietnamese

    ref, hyp = normalize_vietnamese(reference), normalize_vietnamese(hypothesis)
    if not ref:
        raise ValueError("Empty normalized reference")
    w, c = jiwer.process_words(ref, hyp), jiwer.process_characters(ref, hyp)
    rt, ht = ref.split(), hyp.split()
    errors = []
    for chunk in w.alignments[0]:
        if chunk.type == "equal":
            continue
        a, b, x, y = (
            chunk.ref_start_idx,
            chunk.ref_end_idx,
            chunk.hyp_start_idx,
            chunk.hyp_end_idx,
        )
        errors.append(
            {
                "type": chunk.type,
                "reference_word_start": a,
                "reference_word_end": b,
                "hypothesis_word_start": x,
                "hypothesis_word_end": y,
                "reference": " ".join(rt[a:b]),
                "hypothesis": " ".join(ht[x:y]),
                "reference_context": " ".join(rt[max(0, a - 5) : min(len(rt), b + 5)]),
                "hypothesis_context": " ".join(ht[max(0, x - 5) : min(len(ht), y + 5)]),
            }
        )
    return {
        "wer": w.wer,
        "cer": c.cer,
        "word_sdi": [w.substitutions, w.deletions, w.insertions],
        "word_hits": w.hits,
        "reference_words": len(rt),
        "hypothesis_words": len(ht),
        "character_sdi": [c.substitutions, c.deletions, c.insertions],
        "reference_characters": len(ref),
        "hypothesis_characters": len(hyp),
        "errors": errors,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument(
        "--data", type=Path, default=Path("data/benchmark/vi-speech-ytb-listening")
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", nargs="+", help="Numbers to snapshot, e.g. 03 07")
    parser.add_argument("--mode", choices=("ct2-public", "ct2-longform"))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--beam-size", type=int, choices=(1, 3, 5), default=1)
    parser.add_argument("--decode-control", action="store_true")
    parser.add_argument(
        "--keep-going", action="store_true", help="Record failed samples and continue"
    )
    parser.add_argument(
        "--ct2-model",
        type=Path,
        default=Path("models/official/ct2-preparation-20261116/ct2-small-fp32"),
    )
    args = parser.parse_args()
    if args.prepare:
        rows = freeze_inputs(args.data, args.output, args.samples)
        print(
            json.dumps(
                {
                    "status": "references_frozen",
                    "samples": len(rows),
                    "changed_reference_ids": [
                        r["id"] for r in rows if r["reference_changed_since_download"]
                    ],
                }
            )
        )
        return
    if args.mode is None or args.repeats < 1:
        parser.error("Provide --mode and positive --repeats")
    if args.decode_control and (args.mode != "ct2-longform" or args.beam_size != 1):
        parser.error("--decode-control requires ct2-longform and beam1")
    rows = json.loads((args.output / "inputs.json").read_text())
    destination = args.output / args.mode
    destination.mkdir(exist_ok=False)
    os.chmod(destination, 0o700)
    os.environ.update(
        {
            "PHOWHISPER_DEVICE": "cuda",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        }
    )
    import ctranslate2
    import numpy as np
    import torch
    from faster_whisper.audio import decode_audio
    from phowhisper.longform import CONTROL_POLICY, LongFormConfig, transcribe_longform
    from phowhisper.pipeline import get_backend, TEMPERATURES

    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    torch.set_num_threads(4)
    ctranslate2.set_random_seed(42)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required; no silent CPU fallback")
    tracked = [
        Path(__file__),
        Path("src/phowhisper/longform.py"),
        Path("src/phowhisper/pipeline.py"),
        Path("src/phowhisper/text/normalization.py"),
        Path("benchmarks/ct2_vietmed.py"),
        args.output / "inputs.json",
    ]
    tracked.extend(p for p in args.ct2_model.iterdir() if p.is_file())
    for row in rows:
        for name, expected in (
            ("audio_path", "audio_sha256"),
            ("reference_source", "reference_sha256"),
            ("reference_snapshot", "reference_sha256"),
        ):
            if sha(row[name]) != row[expected]:
                raise ValueError("Frozen audio/reference mismatch")
            tracked.append(Path(row[name]))
    before = {str(p): sha(p) for p in tracked}
    (destination / "before.json").write_text(json.dumps(before, indent=2) + "\n")
    # Record exactly the resampled input semantics, separately from timed calls.
    preprocessing = {}
    for row in rows:
        waveform = decode_audio(row["audio_path"], sampling_rate=16000)
        if waveform.ndim != 1 or not np.isfinite(waveform).all():
            raise ValueError("Invalid decoded input")
        import hashlib

        preprocessing[row["id"]] = {
            "samples": len(waveform),
            "rate": 16000,
            "dtype": str(waveform.dtype),
            "float32_waveform_sha256": hashlib.sha256(waveform.tobytes()).hexdigest(),
        }
    started = time.perf_counter()
    backend = get_backend(str(args.ct2_model.resolve()), "cuda", "float16")
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - started
    config = LongFormConfig(
        beam_size=args.beam_size, decode_control=args.decode_control
    )
    warmup_audio = decode_audio(rows[0]["audio_path"], sampling_rate=16000)[
        : 16000 * 15
    ]

    def decode(audio):
        if args.mode == "ct2-public":
            segments, _ = backend.model.transcribe(
                audio,
                language="vi",
                task="transcribe",
                beam_size=args.beam_size,
                best_of=5,
                temperature=TEMPERATURES,
                without_timestamps=True,
                condition_on_previous_text=False,
                vad_filter=False,
                word_timestamps=False,
            )
            segments = list(segments)
            return {
                "text": " ".join(s.text.strip() for s in segments).strip(),
                "segments": [
                    {
                        "start": s.start,
                        "end": s.end,
                        "text": s.text,
                        "avg_logprob": s.avg_logprob,
                        "temperature": s.temperature,
                    }
                    for s in segments
                ],
            }
        return transcribe_longform(
            audio,
            config=config,
            backend="faster-whisper",
            ct2_model_path=args.ct2_model,
            device="cuda",
            compute_type="float16",
        ).to_dict()

    started = time.perf_counter()
    decode(warmup_audio)
    torch.cuda.synchronize()
    warmup_seconds = time.perf_counter() - started
    rounds, first_hypotheses, differences = [], None, []
    failures = []
    for repeat in range(args.repeats):
        predictions = []
        for row in rows:
            # Pair first-pass randomness across conditions despite later retries.
            random.seed(42)
            np.random.seed(42)
            torch.manual_seed(42)
            ctranslate2.set_random_seed(42)
            torch.cuda.synchronize()
            started = time.perf_counter()
            waveform = decode_audio(row["audio_path"], sampling_rate=16000)
            try:
                result = decode(waveform)
            except Exception as exc:
                if not args.keep_going:
                    raise
                torch.cuda.synchronize()
                failure = {
                    "id": row["id"],
                    "repeat": repeat,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "seconds": time.perf_counter() - started,
                }
                failures.append(failure)
                (destination / f"failure-{row['id']}-repeat-{repeat}.json").write_text(
                    json.dumps(failure, ensure_ascii=False, indent=2) + "\n"
                )
                print(json.dumps({"mode": args.mode, **failure}), flush=True)
                continue
            torch.cuda.synchronize()
            elapsed = time.perf_counter() - started
            score = score_pair(row["reference"], result["text"])
            first_pass = result.get("first_pass_text")
            if first_pass is None:
                first_pass = result["text"]
            record = {
                "id": row["id"],
                "reference": row["reference"],
                "hypothesis": result["text"],
                "first_pass_hypothesis": first_pass,
                "first_pass_metrics": score_pair(row["reference"], first_pass),
                "retry_counts": dict(
                    Counter(c["retry_status"] for c in result.get("chunks", []))
                ),
                "gated_chunks": sum(
                    c.get("control") is not None for c in result.get("chunks", [])
                ),
                "reference_sha256": row["reference_sha256"],
                "audio_sha256": row["audio_sha256"],
                "duration": row["duration"],
                "seconds": elapsed,
                "rtf": elapsed / row["duration"],
                **score,
            }
            predictions.append(record)
            stem = f"row-{row['id']}-repeat-{repeat}"
            (destination / f"{stem}.txt").write_text(
                result["text"] + "\n", encoding="utf-8"
            )
            (destination / f"{stem}.json").write_text(
                json.dumps(
                    {"prediction": record, "decode": result},
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False,
                )
                + "\n"
            )
            print(
                json.dumps(
                    {
                        "mode": args.mode,
                        "repeat": repeat + 1,
                        "id": row["id"],
                        "wer": score["wer"],
                        "cer": score["cer"],
                        "seconds": elapsed,
                        "word_sdi": score["word_sdi"],
                    }
                ),
                flush=True,
            )
        hypotheses = [p["hypothesis"] for p in predictions]
        differences.append(
            0
            if first_hypotheses is None
            else sum(a != b for a, b in zip(first_hypotheses, hypotheses))
        )
        first_hypotheses = first_hypotheses or hypotheses
        rounds.append(
            {
                "pooled": summarize(predictions),
                "first_pass_pooled": summarize(
                    [
                        dict(p, hypothesis=p["first_pass_hypothesis"])
                        for p in predictions
                    ]
                ),
                "samples": predictions,
            }
        )
    after = {str(p): sha(p) for p in tracked}
    if before != after:
        raise ValueError("Audio/reference/model/source changed while running")
    report = {
        "status": "completed_with_failures" if failures else "completed",
        "mode": args.mode,
        "samples": len(rows),
        "failures": failures,
        "seed": 42,
        "seed_scope": "per recording before timed inference; reset independently of retries",
        "decode_controller": dict(CONTROL_POLICY) if args.decode_control else None,
        "threads": 4,
        "context": False,
        "gpt2": False,
        "precision": "float16",
        "device": torch.cuda.get_device_name(),
        "normalization": NORMALIZATION,
        "preprocessing": preprocessing,
        "environment": {
            "python": platform.python_version(),
            "git_head": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            "dirty": bool(
                subprocess.check_output(["git", "status", "--porcelain"], text=True)
            ),
            "packages": {
                p: version(p)
                for p in [
                    "torch",
                    "openai-whisper",
                    "faster-whisper",
                    "ctranslate2",
                    "av",
                    "onnxruntime",
                    "jiwer",
                    "numpy",
                ]
            },
        },
        "load_seconds": load_seconds,
        "warmup_seconds": warmup_seconds,
        "timing": "CUDA-synchronized PyAV decode/resample + API call; CT2 preload and warmup excluded for both modes; one cached CT2 worker",
        "decode_config": {
            "without_timestamps": True,
            "temperature": TEMPERATURES,
            "beam_size": args.beam_size,
            "best_of": 5,
            "timestamp_source": "chunk" if args.mode == "ct2-longform" else "none",
        },
        "longform_config": asdict(config) if args.mode == "ct2-longform" else None,
        "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * 1024,
        "repeat_hypothesis_differences_vs_first": differences,
        "repetitions": rounds,
        "median_total_seconds": statistics.median(
            r["pooled"]["inference_seconds"] for r in rounds
        ),
        "files_sha256": before,
        "inputs_unchanged": True,
    }
    (destination / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": report["status"],
                "mode": args.mode,
                "median_total_seconds": report["median_total_seconds"],
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
