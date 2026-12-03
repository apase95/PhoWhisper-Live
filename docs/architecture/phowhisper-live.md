# PhoWhisperLive: proposed architecture

**English** · [Tiếng Việt](phowhisper-live.vi.md)

![PhoWhisperLive design](../assets/architecture/phowhisper-live-architecture.svg)

## Read the diagram

- **Left:** the browser sends PCM16 audio over WebSocket. The server keeps a short audio buffer per session and uses Silero VAD to detect speech and pauses.
- **Center:** the same PhoWhisper-small CT2 artifact serves all sessions in a worker. The model has 80 Mel bands, two Conv1D layers, 12 encoder blocks, and 12 decoder blocks. Cross-attention reads keys and values from the encoder. The decoder uses Vietnamese, transcription mode, and no timestamp tokens.
- **Right:** `partial` replaces the draft for one segment. `final` locks that segment. The service sends `completed` only when the full session ends.
- The model still decodes a whole window. **Streaming means running it again as more audio arrives**, not changing its weights or making it a native streaming model.

## Stack and responsibilities

| Part | Technology | Work |
| --- | --- | --- |
| Browser | Next.js, TypeScript, AudioWorklet | Record the microphone, mix to mono, and convert the browser sample rate to 16 kHz. Send binary PCM16 little-endian. |
| Connection | FastAPI, Uvicorn, WebSocket | Validate frames, enforce session limits, and send JSON results. Use HTTPS or localhost for microphone access. |
| Session | NumPy, Silero VAD, ONNX Runtime | Keep a bounded ring buffer and VAD state per session. Preserve a little audio before speech starts. Use sample indexes for boundaries. |
| Decode scheduler | `asyncio` and a bounded worker queue | Schedule updates or a final flush. Coalesce pending partials; keep final jobs. Run inference and consume all segments off the event loop. |
| Speech recognition | faster-whisper + CT2 | Reuse [`pipeline.py`](../../src/phowhisper/pipeline.py) and the local model. Keep `vi`, `transcribe`, and text-only output. |
| Pilot | CloudFront, S3, Cognito, ALB, ECS Fargate | Host the static UI and keep WSS separate. Test CPU INT8 first. Do not use Lambda or SQS for live audio. |

The current WAV upload remains separate. The one-process MVP does not need a database, Redis, Kafka, or PyTorch.

## UI and WebSocket v1

- JSON `start` carries `v: 1`, `access_token`, and `audio_format`. Send binary audio only after `ready`. Send `stop` after the last PCM frame. Never put access tokens in query strings.
- `ready` returns session ID and limits. `partial` and `final` carry `segment_id`, `revision`, and `text`. `error` has a machine-readable code. A sudden disconnect may prevent delivery of `final` or `completed`.
- The UI shows microphone/connection state, draft text, and confirmed text. After Stop, wait for `completed`. Keep received finals if the connection drops; mark any unfinished text and do not join it to a new session.
- Proposed folders: `web/` for the UI, recorder, socket client, and reducer; `protocol/` for shared JSON Schema and fixtures. Validate data at runtime in both languages.

## Implementation and evaluation

1. Save an offline baseline from the same model and audio. Record the artifact digest and decode options.
2. Build and test a session core first. Test silence, pre-roll, buffer limits, late worker results, and two independent sessions. Start with 500–800 ms between updates and 500–800 ms of silence as test settings, not promises.
3. Replay PCM at its original speed. Add the WebSocket server and microphone UI after the core works. Test 44.1/48 kHz inputs, Stop, lost connections, and long speech without pauses.
4. Compare WER/CER with accents, p50/p95 first partial and final latency, draft edits, queue depth, and CPU/GPU load. Use Vietnamese accents, names, digits, noise, and long conversations. Fix VAD and segment boundaries before training a new model.
5. Package Live separately and test load before inviting users. See the [MVP issues](https://github.com/apase95/PhoWhisper-Live/milestone/1) and [AWS design](../deployment/diagrams/README.md#phowhisperlive).

## References

| Source | What to look at |
| --- | --- |
| [WhisperLiveKit architecture](https://github.com/QuentinFuxa/WhisperLiveKit#architecture) | WebSocket, session state, and shared model. |
| [Whisper-Streaming, Fig. 1](https://aclanthology.org/2023.ijcnlp-demo.3.pdf#page=2) | Repeated decoding and LocalAgreement. The proposed MVP does not use LocalAgreement. |
| [Simul-Whisper, Fig. 1](https://arxiv.org/pdf/2406.10052#page=2) | Another method: use cross-attention to decide when to emit tokens. |
| [Collabora WhisperLive](https://github.com/collabora/WhisperLive) | Server, client, and custom faster-whisper/CT2 models. This is not WhisperLiveKit. |
