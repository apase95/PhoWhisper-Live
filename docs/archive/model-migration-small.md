# How small replaced base (2026-11-10)

**English** · [Tiếng Việt](model-migration-small.vi.md)

> This is the old native runtime decision. For CT2, see [model setup](../../README.md#prepare-a-model).

## Decision and artifacts

The operator chose official small after a qualitative review and more tests. The 2026-11-09 base/small gate still did not pass.

| Item | Detail |
| --- | --- |
| Active native artifact at the time | `models/phowhisper-small.pt` and provenance; `models/config.json` used the official small config. |
| Native SHA-256 | `15632cc15395f5ee8d9fec382133f3d6429c63d1c2209518984fb126058e85c5` |
| Config SHA-256 | `c9d7e721876727d437cfb145229936926b439d1ab483db572e5f9b5fb6b6d0bf` |
| Local base archive | `models/archive/phowhisper-base/` holds `.pt`, `pytorch_model.bin`, config, and manifest. These ignored weights are not a GitHub artifact. |

The upstream `_name_or_path` is metadata, not proof of local training. Use only a verified archive and the old native runtime to roll back:

```bash
PHOWHISPER_MODEL_PATH=models/archive/phowhisper-base/phowhisper-base.pt phowhisper --audio audio.wav
```

Use an absolute path where possible, restart the worker, and do not mix weights and configs across model sizes.
