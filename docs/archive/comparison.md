# Small decode modes before CT2

**English** · [Tiếng Việt](comparison.vi.md)

> Historical benchmark at `a04fc72`, not the current CT2 runtime.

## Viet-BUD500

On 2026-11-10, official small (not locally fine-tuned) ran in OpenAI Whisper/PyTorch. There was no matched HF-small comparison for a VRAM or speed claim.

| Holdout 500 | Fast | Rescore |
| --- | --- | --- |
| WER / CER | 9.4854% / 6.4873% | 7.8500% / 5.8158% |
| Exact match | 47.8% | 52.0% |
| RTF | 0.18649 | 0.44159 |
| S / D / I | 271 / 60 / 104 | 195 / 80 / 85 |

Fast kept temperature fallback. Rescore used beam 5 and GPT-2. This compares full paths, not GPT-2 alone. WER went down while word deletions increased. See the [full report](../../reports/phowhisper-small-public-modes-vietbud500-20261110.md).

## VietMed100 and base comparison

- Small all100 fast/rescore WER: 15.8623%/15.0712%; test15: 17.4479%/18.4896%. The 100 clips total about 625 seconds. See the [four-mode report](../../reports/vietmed100-base-small-fast-rescoring-20261109.md).
- Personal audio has timing only, with no reference text. These results do not establish unseen pretraining data or guarantee that negation is preserved.
- The [base comparison](phowhisper-small-evaluation.md) used temperature 0 with no fallback. Small lowered WER but increased CER; the two-sided CI contained zero. The later manual choice of small does not change that result.
