# Compare decode modes on VietMed100

**English** · [Tiếng Việt](vietmed-mode-comparison.vi.md)

> The runner at `a04fc72` is retired. See [archive](archive.md). These results are not measurements of Live or current CT2.

## Historical commands

Full run:

```
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_vietmed_modes --output-dir outputs/benchmarks/vietmed-base-small-modes-20261109-full
```

Smoke only, not evidence for the full set:

```
PYTHONPATH=.:src .venv-benchmark/bin/python -m benchmarks.runners.compare_vietmed_modes --output-dir outputs/benchmarks/vietmed-base-small-modes-20261109-pilot --limit 2
```

## Test design

- Four fresh runs: official base/small × fast/rescore. Fast keeps temperature fallback. Rescore uses beam 5, alpha `0.2`, beta `-0.02`, gamma `-0.2`, and acoustic gate `-0.020`. It tests the full workflow, not the language model alone.
- ASR FP16 CUDA; language model FP32, revision `65818d14816b42be09e2201933bf07106d9a2647`. Batch 1, seed 42, four threads, warm-up on `dev[0]`. No CPU fallback. Synchronize timings including audio I/O. RSS is total process high water, not incremental model memory.
- Verify input/code/artifact hashes, preserve per-sample JSONL, and reject incomplete runs. Compare ordered samples and use 2,000 paired WER bootstrap draws. One-sided p-values are not the same as two-sided intervals.

## Saved results (2026-11-09)

Four × 100 clips, no errors. About 625 seconds total, at most eight seconds per clip. Do not generalize test15 or assume the data was unseen in pretraining.

| Small | Fast WER / CER | Rescore WER / CER |
| --- | --- | --- |
| All100 | 15.8623% / 11.6275% | 15.0712% / 11.1571% |
| Test15 | 17.4479% / 12.4456% | 18.4896% / 13.2545% |

See the [full report](../../reports/vietmed100-base-small-fast-rescoring-20261109.md) and `a04fc72:configs/evaluations/vietmed100-base-small-modes.json`. This run did not change the default model.
