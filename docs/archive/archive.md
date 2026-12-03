# Archive and retired tools

**English** · [Tiếng Việt](archive.vi.md)

## Recover an older version

- **`v0.1`:** the snapshot before the Live cleanup. It keeps GPT-2 rescoring, the experimental decode controller, and native `.pt` activation. See [Release v0.1](https://github.com/apase95/PhoWhisper-Live/releases/tag/v0.1).
- **`a04fc72`:** older research runners, audits, and compatibility modules. Use `git show a04fc72:path/to/file` or `git ls-tree -r --name-only a04fc72 -- benchmarks/runners benchmarks/audits tools`. The exact path inventory stays in the [Vietnamese archive](archive.vi.md). Old scripts need their old environment.
- [Five-minute batch upload](../deployment/diagrams/README.md#batch-upload-design) is on hold, not part of Live MVP.

## Read the historical results

| Document | Topic |
| --- | --- |
| [Official base vs. small](phowhisper-small-evaluation.md) | Evaluation and the model-choice rule |
| [Small decode modes](comparison.md) · [VietMed100](vietmed-mode-comparison.md) | Public fast mode and GPT-2 rescoring |
| [Small activation](model-migration-small.md) · [Upgrade notes](upgrade.md) | Native pipeline history before CT2 |

## Tools still in use

- `phowhisper.*`, `evaluation.quality`, CT2 conversion, data preparation and reference normalization, and `benchmarks/metrics.py` / `benchmarks/checkpoints.py`.
- `scripts/convert/convert_phowhisper.py` remains for offline native comparisons, not production. Environment checks use `scripts/env/check_environment.py`.
- Reports, manifests, and annotations keep their history. Do not publish private audio, reports, or checkpoints. Old benchmark lock files are available at the archive revision; ignored notebook outputs stay local.
