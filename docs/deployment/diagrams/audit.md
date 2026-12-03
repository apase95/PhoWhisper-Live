# PhoWhisper diagram review

**English** · [Tiếng Việt](audit.vi.md)

## Scope

- The current [`lambda_handler.py`](../../../src/phowhisper/lambda_handler.py) accepts synchronous PCM WAV up to 30 seconds. [`pipeline.py`](../../../src/phowhisper/pipeline.py) uses local CT2.
- Batch upload and Live are proposals, not deployed services. WebSocket close codes and exact timeout values are not yet set. `final` is not `completed`; a lost socket may prevent either from arriving.
- The [Vietnamese review](audit.vi.md) records the original design checks and its complete historical inventory. The English SVGs translate the diagrams without changing their behavior.

| Asset | Source | Decision |
| --- | --- | --- |
| [activity/upload.svg](../../assets/activity/upload.svg) | [Activity](activity.md) | English labels on the same layout; Vietnamese original kept. |
| [activity/live.svg](../../assets/activity/live.svg) | [Activity](activity.md) | English labels on the same layout; Vietnamese original kept. |
| [sequence/upload-create.svg](../../assets/sequence/upload-create.svg) | [Sequence](sequence.md) | English labels on the same layout; Vietnamese original kept. |
| [sequence/upload-worker.svg](../../assets/sequence/upload-worker.svg) | [Sequence](sequence.md) | English labels on the same layout; Vietnamese original kept. |
| [sequence/upload-status.svg](../../assets/sequence/upload-status.svg) | [Sequence](sequence.md) | English labels on the same layout; Vietnamese original kept. |
| [sequence/live.svg](../../assets/sequence/live.svg) | [Sequence](sequence.md) | English labels on the same layout; Vietnamese original kept. |
| [job-state/upload.svg](../../assets/job-state/upload.svg) | [Job state](job-state.md) | English labels on the same layout; Vietnamese original kept. |
| [job-state/live.svg](../../assets/job-state/live.svg) | [Job state](job-state.md) | English labels on the same layout; Vietnamese original kept. |
| [job-state/websocket-session-vi.html](../../assets/job-state/websocket-session.html) | [Job state](job-state.md) | English labels on the same layout; Vietnamese original kept. |
| [topology/upload.svg](../../assets/topology/upload.svg) | [Topology](topology.md) | English labels on the same layout; Vietnamese original kept. |
| [topology/upload-operations.svg](../../assets/topology/upload-operations.svg) | [Topology](topology.md) | English labels on the same layout; Vietnamese original kept. |
| [topology/live.svg](../../assets/topology/live.svg) | [Topology](topology.md) | English labels on the same layout; Vietnamese original kept. |
| [deployment/aws-deployment-beta.svg](../../assets/deployment/aws-deployment-beta.svg) | [AWS design](README.md) | English labels on the same layout; Vietnamese original kept. |
| [deployment/aws-deployment-upload-beta.svg](../../assets/deployment/aws-deployment-upload-beta.svg) | [AWS design](README.md) | English labels on the archived design. The Vietnamese historical SVG was kept. |
| [deployment/deploy_architecture.png](../../assets/deployment/deploy_architecture.png) | [AWS design](README.md) | Unchanged reference or Vietnamese slide; open the English SVG for the English Live architecture. |
| [architecture/phowhisper-live-architecture.svg](../../assets/architecture/phowhisper-live-architecture.svg) | [Model design](../../architecture/phowhisper-live.md) | English labels on the same layout; Vietnamese original kept. |
| [architecture/phowhisper-live-architecture.png](../../assets/architecture/phowhisper-live-architecture.png) | [Model design](../../architecture/phowhisper-live.md) | Unchanged reference or Vietnamese slide; open the English SVG for the English Live architecture. |
| [architecture/phowhisper-lm-pipeline.png](../../assets/architecture/phowhisper-lm-pipeline.png) | [Model design](../../architecture/phowhisper-live.md) | Unchanged reference or Vietnamese slide; open the English SVG for the English Live architecture. |
| [architecture/whisper-architecture.png](../../assets/architecture/whisper-architecture.png) | [Model design](../../architecture/phowhisper-live.md) | Unchanged reference or Vietnamese slide; open the English SVG for the English Live architecture. |
