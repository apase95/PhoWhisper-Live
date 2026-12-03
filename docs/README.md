# PhoWhisper documentation

**English** · [Tiếng Việt](README.vi.md)

| Area | Start here |
| --- | --- |
| Use the model | [Quick start](guides/usage.md) · [Local Gradio](guides/local-app.md) · [Long recordings](guides/longform.md) |
| Architecture | [Current system](architecture/architecture.md) · [Proposed PhoWhisperLive](architecture/phowhisper-live.md) |
| Deployment | [Current Lambda](deployment/deployment.md) · [AWS diagrams](deployment/diagrams/README.md) |
| Training | [Offline fine-tuning](training/local-training.md) · [Kaggle LoRA pilot](training/kaggle-training.md) |
| Evaluation | [Vietnamese long-recording data](evaluation/longform-datasets.md) |
| Archive | [History and retired tools](archive/archive.md) |

## Diagram files

- English diagrams use `<file>.svg`; Vietnamese diagrams use `<file>-vi.svg`.
- `assets/architecture/` and `assets/deployment/` hold system views. `assets/topology/`, `assets/sequence/`, `assets/activity/`, and `assets/job-state/` show details.
- **Current:** synchronous Lambda WAV upload, up to 30 seconds. **Proposed:** batch upload and Live. No AWS resources are created by these docs.
