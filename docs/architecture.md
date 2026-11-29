# Architecture

`src/phowhisper` is the canonical CT2/faster-whisper runtime. It loads only
trusted local converted small artifacts and caches one backend per worker keyed
by path/device/precision. CPU defaults to INT8, CUDA to FP16. Native Whisper and
native/GPT-2 retry are disabled at the public APIs; no automatic native fallback.
PyTorch/native weights are reserved for offline training/conversion tooling.

`longform` uses bundled Silero VAD and nonoverlapping, sample-quantized chunks.
Text-only CT2 decoding uses temperature fallback; timestamps are actual enclosing
chunk intervals, not timestamp-token predictions or aligned words. JSON retains
VAD regions, chunks, review signals and `timestamp_source="chunk"`.

`lambda_handler` validates JSON/base64 and PCM WAV bounds before lazy model
initialization. It decodes PCM directly to an array (no FFmpeg required), uses a
temporary directory with cleanup on success/failure, and returns generic errors.
Explicit origin allowlists are browser controls, not authentication. Workers
reuse loaded models. No per-request device/model/LM settings are accepted.

`evaluation/` provides dependency-free transcript WER/CER; it neither loads
models nor measures runtime. `training/local/` owns offline train/dev/test and
export; HF artifacts must be converted to CT2 before inference. `deploy/` owns
the minimal CPU image, and `frontend/` is a static unprivileged client. Runtime
packages exclude training datasets, reports, legacy apps and development tools.

`app.web` is an optional local Gradio client, not the static AWS frontend.
UI construction, WAV validation/callbacks and CLI launch are separate small modules.
Inference imports are lazy and reuse the canonical pipeline cache. The native/GPT-2
rescoring checkbox is disabled and callbacks reject attempts to enable it.
Inference is queued at concurrency one; launch uses loopback with sharing disabled.
The `web` extra is not a core dependency and the Lambda build excludes `app/`.

Ruff 0.14.5 is formatter-only (`select = []`); passing lint does not establish
semantic correctness. Synthetic smoke tests do not validate ASR quality,
production CPU capacity, real AWS behavior, or historical result claims.
See [usage](usage.md) and [deployment](deployment.md).
