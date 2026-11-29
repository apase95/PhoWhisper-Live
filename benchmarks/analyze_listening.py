"""Audit listening_pair outputs; rank files and contiguous edit blocks.

Block edit count, not local WER, ranks passages: short spans have unstable
percentage denominators. Token positions are zero-based, not audio timestamps.
"""

import argparse
import csv
import json
from pathlib import Path

from benchmarks.ct2_vietmed import sha, summarize
from benchmarks.listening_pair import score_pair

MODES = ("native-public", "ct2-public", "ct2-longform")


def analyze(root, modes=MODES):
    root = Path(root)
    inputs = json.loads((root / "inputs.json").read_text())
    assert len(inputs) == len({r["id"] for r in inputs})
    mapping = {r["id"]: r for r in inputs}
    numbers = {r["id"]: Path(r["reference_source"]).stem for r in inputs}
    for row in inputs:
        for source, checksum in (
            ("audio_path", "audio_sha256"),
            ("reference_source", "reference_sha256"),
            ("reference_snapshot", "reference_sha256"),
        ):
            assert sha(row[source]) == row[checksum], (row["id"], source)
    reports, predictions, blocks, file_rows = {}, {}, [], []
    for mode in modes:
        report = json.loads((root / mode / "report.json").read_text())
        reports[mode] = report
        assert len(report["repetitions"]) == 1
        samples = report["repetitions"][0]["samples"]
        predictions[mode] = {s["id"]: s for s in samples}
        assert len(samples) == len(predictions[mode])
        failed = {f["id"] for f in report.get("failures", [])}
        assert not failed.intersection(predictions[mode])
        assert failed | predictions[mode].keys() == mapping.keys()
        for key, expected in report["files_sha256"].items():
            # Runner gains keep-going after the initial two workflows; all
            # inference/model/input sources must remain identical and unchanged.
            if Path(key).resolve() != Path("benchmarks/listening_pair.py").resolve():
                assert sha(key) == expected, key
        for sample in samples:
            row = mapping[sample["id"]]
            assert sample["reference"] == row["reference"]
            assert sample["reference_sha256"] == row["reference_sha256"]
            score = score_pair(row["reference"], sample["hypothesis"])
            for key, value in score.items():
                assert sample[key] == value, (mode, sample["id"], key)
            artifact = json.loads(
                (root / mode / f"row-{sample['id']}-repeat-0.json").read_text()
            )
            assert artifact["prediction"] == sample
            assert artifact["decode"]["text"] == sample["hypothesis"]
            if "first_pass_hypothesis" in sample:
                assert (
                    artifact["decode"].get(
                        "first_pass_text", artifact["decode"]["text"]
                    )
                    == sample["first_pass_hypothesis"]
                )
                assert (
                    score_pair(row["reference"], sample["first_pass_hypothesis"])
                    == sample["first_pass_metrics"]
                )
            number = numbers[sample["id"]]
            file_rows.append(
                {
                    "file": number,
                    "mode": mode,
                    "wer_percent": sample["wer"] * 100,
                    "cer_percent": sample["cer"] * 100,
                    "substitutions": score["word_sdi"][0],
                    "deletions": score["word_sdi"][1],
                    "insertions": score["word_sdi"][2],
                    "reference_tokens": score["reference_words"],
                    "seconds": sample["seconds"],
                    "rtf": sample["rtf"],
                }
            )
            for error in score["errors"]:
                ref_count = error["reference_word_end"] - error["reference_word_start"]
                hyp_count = (
                    error["hypothesis_word_end"] - error["hypothesis_word_start"]
                )
                blocks.append(
                    {
                        "file": number,
                        "mode": mode,
                        "edit_count": max(ref_count, hyp_count),
                        **error,
                    }
                )
        assert summarize(samples) == report["repetitions"][0]["pooled"]
        if "first_pass_pooled" in report["repetitions"][0]:
            assert (
                summarize(
                    [dict(s, hypothesis=s["first_pass_hypothesis"]) for s in samples]
                )
                == report["repetitions"][0]["first_pass_pooled"]
            )
    assert all(
        reports[m]["preprocessing"] == reports[modes[0]]["preprocessing"] for m in modes
    )
    common = set.intersection(*(set(p) for p in predictions.values()))
    common_summary = {
        mode: summarize([p for key, p in rows.items() if key in common])
        for mode, rows in predictions.items()
    }
    # Warn only: no human timestamp ground truth is available.
    timestamp_warnings = {}
    for key in predictions["ct2-longform"]:
        decoded = json.loads(
            (root / "ct2-longform" / f"row-{key}-repeat-0.json").read_text()
        )["decode"]
        segments = decoded["segments"]
        timestamp_warnings[numbers[key]] = {
            "segments": len(segments),
            "suspicious_short_dense": sum(
                s["end"] - s["start"] < 0.2 + 1e-9 and len(s["text"].split()) >= 5
                for s in segments
            ),
        }
    blocks.sort(key=lambda b: b["edit_count"], reverse=True)
    summary = {
        "audit": "passed: frozen references, audio, inference sources, models, waveform parity, scores and sample identities",
        "reference_tokens": sum(
            score_pair(r["reference"], "")["reference_words"] for r in inputs
        ),
        "audio_seconds": sum(r["duration"] for r in inputs),
        "full_results": {m: r["repetitions"][0]["pooled"] for m, r in reports.items()},
        "failures": {m: r.get("failures", []) for m, r in reports.items()},
        "common_files": sorted(numbers[k] for k in common),
        "common_results": common_summary,
        "timestamp_warnings": timestamp_warnings,
        "top_blocks": blocks[:30],
    }
    for name, rows in (("errors-ranked.csv", blocks), ("files.csv", file_rows)):
        with (root / name).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (root / "comparison.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--modes", nargs="+", default=MODES, choices=MODES)
    args = parser.parse_args()
    summary = analyze(args.output, args.modes)
    print(json.dumps({k: v for k, v in summary.items() if k != "top_blocks"}, indent=2))


if __name__ == "__main__":
    main()
