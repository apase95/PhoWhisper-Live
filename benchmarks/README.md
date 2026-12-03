# Retained benchmark assets

Historical runners, cached-evaluation commands, audits and report generators are
retired. See [the archive index](../docs/archive/archive.vi.md) for Git recovery instructions.
Reports, annotations and manifests remain historical evidence; cleanup does not
rerun or revalidate their measurements.

Supported evaluation lives in `evaluation.quality` (`phowhisper-evaluate --help`).
`benchmarks.metrics` and `benchmarks.checkpoints` remain model-independent helpers.

Retained data preparation from a checkout:

```bash
python scripts/data/download_viet_bud500_subset.py --help
python scripts/data/normalize_benchmark_references.py --help
```

The downloader requires operator-provided metadata and a local Kaggle CLI, and
accesses the network only when explicitly run. Reference normalization is a
text-only, annotation-driven transformation: it checks identities, provenance and
partition coherence, preserves original reference text and backs up changed files.
It does not validate audio, evaluate models, seal datasets or generate reports.
Never use held-out test results to select training or decoding settings.
