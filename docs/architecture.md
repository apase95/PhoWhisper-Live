# Architecture

`src/phowhisper` is the canonical native OpenAI Whisper/PyTorch runtime.
It loads only trusted local multilingual small checkpoints, verifies all model
dimensions, caches one model per worker, and defaults to CPU. Fast inference
does not import the optional language model. Optional GPT-2 uses local snapshots
only. Historical PhoBERT experiments and compatibility wrappers are retired.

`lambda_handler` validates JSON/base64 and PCM WAV bounds before lazy model
initialization. It decodes PCM directly to an array (no FFmpeg required), uses a
temporary directory with cleanup on success/failure, and returns generic errors.
Explicit origin allowlists are browser controls, not authentication. Workers
reuse loaded models. No per-request device/model/LM settings are accepted.

`evaluation/` provides dependency-free transcript WER/CER; it neither loads
models nor measures runtime. `training/local/` owns offline train/dev/test and
export; HF artifacts must be converted before native inference. `deploy/` owns
the minimal CPU image, and `frontend/` is a static unprivileged client. Runtime
packages exclude training datasets, reports, legacy apps and development tools.

Ruff 0.14.5 is formatter-only (`select = []`); passing lint does not establish
semantic correctness. Synthetic smoke tests do not validate ASR quality,
production CPU capacity, real AWS behavior, or historical result claims.
See [usage](usage.md) and [deployment](deployment.md).
