# Official base vs. small without rescoring

**English** · [Tiếng Việt](phowhisper-small-evaluation.vi.md)

> Historical protocol at `a04fc72`; see the [archive](archive.md). This is not the current runtime.

## Results

Holdout 500 WER fell from 10.8155255% to 9.4853903%. CER rose from 6.2704875% to 6.4872581%. The two-sided paired 95% WER interval was `[-2.75725059, +0.04330839]` percentage points, so the old gate failed. A one-sided p-value of 0.0295 does not meet the CI rule. Small was [chosen manually](model-migration-small.md) on 2026-11-10. See the [report](../../reports/phowhisper-base-small-vietbud500-20261109.md).

## Protocol and selection rule

- Seed 42, Vietnamese, temperature 0, no fallback, no timestamps, no prompt, no rescoring, no stretch or padding; FP16 only on CUDA. Use the same ordered IDs, hashes, references, and settings for both models.
- WER/CER keep accents and digits. Use 2,000 paired bootstrap samples by utterance and report small minus base in percentage points. Reject errors or incomplete runs.
- Use fresh processes and identical warm-up. Default warm-up is off; do not claim steady-state latency. RTF includes loading/preprocessing audio and decoding, but not model load. CPU RSS and CUDA allocator peaks are not total GPU memory.
- To pass: complete holdout 500, no failures, lower WER, no higher CER, upper WER CI below zero, RTF below 1, and both CUDA peaks fit available memory. Do not tune on holdout. Report median and p95 latency and provenance.

## Re-run with the historical tools

Use local verified WAVs and checkpoints. Run dev first; pick new output directories. The test manifest must remain fixed.

```sh
BASE=models/official/acquisition-20261109/vinai/PhoWhisper-base/7ebdb9e88f5cc5271fb88f4d642c82ff9388650e/native.pt
SMALL=models/official/acquisition-20261109/vinai/PhoWhisper-small/a86b604c346caf7148c37512eafe783a16420adb/native.pt
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_model_sizes --base-checkpoint "$BASE" --small-checkpoint "$SMALL" --manifest benchmarks/manifests/viet_bud500_dev_250.csv --disjoint-from benchmarks/manifests/viet_bud500_holdout_500.csv --output-dir outputs/benchmarks/official-base-small-dev250-rerun --warmup 0
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_model_sizes --base-checkpoint "$BASE" --small-checkpoint "$SMALL" --manifest benchmarks/manifests/viet_bud500_holdout_500.csv --disjoint-from benchmarks/manifests/viet_bud500_dev_250.csv --output-dir outputs/benchmarks/official-base-small-holdout500-rerun --warmup 0
```

Use `--limit 2` with a separate output only for a pilot. For the saved result, inspect `comparison.json` and `comparison.md`; raw outputs are in `base/` and `small/`. The retired config is at `a04fc72:configs/evaluations/phowhisper-base-small-vietbud500.json`.
