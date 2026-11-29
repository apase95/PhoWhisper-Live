"""Export a fixed, region-balanced ViMD pilot from pinned HF streams or local candidate manifests."""

import argparse
import io
import itertools
import math
from pathlib import Path

from training.local.data import digest, load_manifest
from training.lora import check_speakers, snapshot_hash, write_json

DATASET = "nguyendv02/ViMD_Dataset"
REVISION = "3a5b30157034e7eadd5c75fae1a820c6f9383398"
REGIONS = ("North", "Central", "South")


def hf_rows(split, revision):
    from datasets import Audio, load_dataset

    stream = load_dataset(DATASET, revision=revision, split=split, streaming=True)
    stream = stream.cast_column("audio", Audio(decode=False))
    for row in stream:
        yield dict(
            id=row["filename"],
            reference=row["text"],
            speaker_id=row["speakerID"],
            region=row["region"],
            audio=row["audio"],
            province=row.get("province_name", row.get("province")),
        )


def read_audio(row):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    audio = row.get("audio", {})
    source = (
        io.BytesIO(audio["bytes"])
        if audio.get("bytes") is not None
        else row.get("audio_path", audio.get("path"))
    )
    if source is None:
        raise ValueError("Candidate has no readable audio")
    samples, rate = sf.read(source, dtype="float32", always_2d=True)
    if not len(samples) or not np.isfinite(samples).all():
        raise ValueError("Invalid source audio")
    samples = samples.mean(axis=1)
    if rate != 16000:
        divisor = math.gcd(rate, 16000)
        samples = resample_poly(samples, 16000 // divisor, rate // divisor)
    if np.abs(samples).max() > 1:
        raise ValueError("Source audio clips outside PCM16 range")
    return samples


def export_split(candidates, output, split, seconds, tokenizer, max_candidates=20000):
    import soundfile as sf

    targets = {region: seconds / len(REGIONS) for region in REGIONS}
    totals = dict.fromkeys(REGIONS, 0.0)
    speakers, ids, hashes, rows = {}, set(), set(), []
    scanned = 0
    for row in itertools.islice(candidates, max_candidates):
        scanned += 1
        region = row.get("region")
        if region not in totals:
            raise ValueError(f"Unknown/missing region: {region!r}")
        if totals[region] >= targets[region]:
            continue
        if any(
            not isinstance(row.get(k), str) or not row[k].strip()
            for k in ("id", "speaker_id", "reference")
        ):
            raise ValueError("Candidates require id, speaker_id, reference")
        if row["id"] in ids:
            continue
        speaker = row["speaker_id"]
        # At most ~20% of each region from one speaker, plus one intact utterance.
        if speakers.get(speaker, 0) >= max(30, targets[region] / 5):
            continue
        samples = read_audio(row)
        duration = len(samples) / 16000
        if not 0 < duration <= 30 or len(tokenizer(row["reference"]).input_ids) > 448:
            continue
        relative = f"audio/{split}-{len(rows):05d}.wav"
        path = output / relative
        sf.write(path, samples, 16000, subtype="PCM_16")
        checksum = digest(path)
        if checksum in hashes:
            path.unlink()
            continue
        ids.add(row["id"])
        hashes.add(checksum)
        speakers[speaker] = speakers.get(speaker, 0) + duration
        totals[region] += duration
        rows.append(
            dict(
                id=row["id"],
                audio_path=relative,
                reference=row["reference"],
                speaker_id=speaker,
                region=region,
                duration=duration,
                sha256=checksum,
                province=row.get("province"),
                **({"session_id": row["session_id"]} if row.get("session_id") else {}),
            )
        )
        if all(totals[r] >= targets[r] for r in REGIONS):
            break
    if not all(totals[r] >= targets[r] for r in REGIONS):
        raise ValueError(
            f"Insufficient region coverage for {split} after {scanned} candidates: {totals}; partial output is NOT ready"
        )
    write_json(output / f"{split}.json", rows)
    return dict(
        seconds_by_region=totals,
        clips=len(rows),
        speakers=len(speakers),
        scanned=scanned,
    )


def run(args):
    if not args.acknowledge_license:
        raise ValueError(
            "Review source rights and pass --acknowledge-license; private storage does not waive CC BY-NC-ND"
        )
    from transformers import WhisperProcessor

    processor = WhisperProcessor.from_pretrained(
        str(args.model), local_files_only=True, language="Vietnamese", task="transcribe"
    )
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "audio").mkdir()
    write_json(args.output / "INCOMPLETE.json", {"status": "exporting; do not train"})
    summaries = {}
    for split, source_split, minutes in zip(
        ("train", "validation", "test"),
        ("train", "valid", "test"),
        args.minutes,
    ):
        candidates = (
            load_manifest(args.candidates / f"{split}.json")
            if args.candidates
            else hf_rows(source_split, args.revision)
        )
        summaries[split] = export_split(
            candidates,
            args.output,
            split,
            minutes * 60,
            processor.tokenizer,
            args.max_candidates,
        )
    rows = [load_manifest(args.output / f"{s}.json") for s in summaries]
    check_speakers(*rows)
    write_json(
        args.output / "provenance.json",
        dict(
            source=str(args.candidates.resolve()) if args.candidates else DATASET,
            revision=None if args.candidates else args.revision,
            license="see candidate source rights"
            if args.candidates
            else "CC-BY-NC-ND-4.0",
            base_sha256=snapshot_hash(args.model.resolve()),
            summaries=summaries,
            selection="source order, equal region duration, per-speaker cap; not random representative sampling",
            manifests={s: digest(args.output / f"{s}.json") for s in summaries},
        ),
    )
    (args.output / "INCOMPLETE.json").unlink()
    return summaries


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--model",
        type=Path,
        required=True,
        help="Local HF snapshot for tokenizer validation",
    )
    p.add_argument("--output", type=Path, required=True, help="New directory")
    p.add_argument(
        "--candidates",
        type=Path,
        help="Local train/validation/test.json; otherwise pinned HF streaming",
    )
    p.add_argument("--revision", default=REVISION)
    p.add_argument(
        "--minutes",
        type=float,
        nargs=3,
        default=[40, 7.5, 7.5],
        metavar=("TRAIN", "DEV", "TEST"),
    )
    p.add_argument(
        "--max-candidates",
        type=int,
        default=20000,
        help="Scan bound per split (NOT a download-byte limit)",
    )
    p.add_argument("--acknowledge-license", action="store_true")
    args = p.parse_args(argv)
    if (
        any(not math.isfinite(m) or m <= 0 for m in args.minutes)
        or args.max_candidates <= 0
    ):
        p.error("Minutes and max-candidates must be positive and finite")
    if len(args.revision) != 40 or any(
        c not in "0123456789abcdef" for c in args.revision
    ):
        p.error("--revision must be an immutable 40-character HF commit SHA")
    try:
        print(run(args))
    except (ValueError, OSError, ImportError) as exc:
        p.exit(2, f"Pilot preparation failed: {exc}\n")


if __name__ == "__main__":
    main()
