# Historical PhoWhisper and GPT-2 experiments

**English** · [Tiếng Việt](upgrade.vi.md)

> Notes from `a04fc72`. These are old native experiments, not features or performance promises of [current CT2](../architecture/architecture.md).

Official small was [chosen on 2026-11-10](model-migration-small.md). At the time, the public fast path kept temperature fallback and rescoring covered the first 30-second window only. The following results describe older base experiments, not small or Live. See the [small report](../../reports/phowhisper-small-public-modes-vietbud500-20261110.md).

| Experiment | Historical observation |
| --- | --- |
| Native `.pt`, GPU FP16 | About 560 MB VRAM and RTF about 0.2. Not a CT2 benchmark. |
| No timestamp tokens | On Viet-BUD500, deletions fell from 1,318 to 99 and WER from 41.78% to 10.49%. |
| No previous-text prompt | Repeats and extra text were not seen in the old independent-file test. |
| Greedy and beam 5 | Greedy RTF about 0.25; beam 5 reduced WER from 10.49% to 9.57% and raised whole-sentence accuracy from 42.7% to 45.1%. |
| Remove silence padding | Padding 200–500 ms more than doubled repeated insertions in the test. |
| WSOLA time stretch | `atempo` kept pitch; 0.9× helped 42 difficult dev clips in the old test. |
| Tone placement | Harmonized examples such as `hóa`/`hoá` for scoring, not output. |
| Log-Mel consistency | Used the same features for N-best and native decode. |
| Conservative GPT-2 rerank | Five-fold acoustic margin `-0.20`; OOF WER 8.00%, test WER 8.32%, exact match 51.40%. |
| Fast vs. Accurate modes | Old CLI and UI exposed greedy vs. beam 5 plus language model. |
| PhoBERT challenge | Deletions 160 → 139, CER 5.31%; WER difference from GPT-2 was not significant. |
| Acoustic confidence gate | Skip LM at `avg_logprob >= -0.020`; saved about 30% of LM time, with historical WER 8.27%–8.33%. |

See the [archive](archive.md) for the old runners and reproducibility limits.
