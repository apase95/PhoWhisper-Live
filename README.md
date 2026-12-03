# PhoWhisper-small

Vietnamese speech recognition with **PhoWhisper-small on CTranslate2 (CT2)**.
Native Whisper inference and native/GPT-2 rescoring are temporarily disabled;
there is no native fallback. Training/conversion remain offline tools.

The runtime uses faster-whisper/CTranslate2 only; GGML is not used.
The upstream starting model is `vinai/PhoWhisper-small`, revision
`a86b604c346caf7148c37512eafe783a16420adb`. Architecture checks verify the small
shape, not the origin or quality of its weights.

[Tài liệu tiếng Việt](docs/README.vi.md)

## Install

Use a separate Python environment. Python 3.12 is the deployment target.
PyAV handles file decoding; CT2 GPU inference needs compatible CUDA/cuDNN libraries.

```sh
pip install -e '.[dev]'
# Only for offline training/conversion:
pip install -e '.[training,ct2-conversion]'
```

The Lambda boundary accepts only PCM WAV. PyTorch/OpenAI Whisper are no longer
runtime dependencies; optional historical conversion/rescore tools may use them.
Model weights and datasets are not included in this package.

## Prepare a model

Provision an approved local CT2 artifact before inference. Convert a local HF
snapshot explicitly; inference never downloads weights:

```sh
python -m scripts.convert.convert_ct2 --source /approved/hf-small \
  --output /models/ct2-small --quantization float32
export PHOWHISPER_CT2_MODEL_PATH=/models/ct2-small
```

Keep source hashes and `conversion.json`. The repository's default local path is
`models/official/ct2-preparation-20261116/ct2-small-fp32`, already provisioned on
this workstation. `PHOWHISPER_MODEL_PATH` and native `.pt` files are not used.

## Transcribe

```sh
phowhisper --audio audio.wav
```

```python
from phowhisper.pipeline import transcribe

text = transcribe("audio.wav")
```

- CPU is the default. Set `PHOWHISPER_DEVICE=cuda` explicitly for a local GPU.
- Set `PHOWHISPER_CT2_MODEL_PATH` to an approved local CT2 directory.
- Compute type defaults to CPU INT8 or CUDA FP16; override with
  `PHOWHISPER_COMPUTE_TYPE` when supported.
- A worker caches its CT2 backend. Restart after changing artifact contents.
- `rescore=True` and native long-form backends are rejected, not silently ignored.
- The ordinary API is CT2 public-style text-only; use long-form for VAD/chunks.

## Optional long-form inference

VAD and chunking are included in the CT2 runtime:

```sh
phowhisper-longform --audio recording.wav --output transcript.json
```

This file-based pipeline adds bundled Silero VAD and bounded chunks. CT2 decodes
text-only with temperature fallback; timestamps are **original-file chunk
intervals**, explicitly `timestamp_source="chunk"`, not aligned words/subtitles.
`--context` remains opt-in. Native/GPT-2 retry is disabled. Use
`--ct2-model /models/ct2-small` to override the environment path.
See [setup, conversion, limitations and checks](docs/guides/longform.vi.md), and the
[dataset shortlist](docs/evaluation/longform-datasets.vi.md) (no datasets downloaded).
[VietMed100 GPU measurements](reports/ct2-vietmed100-20261116.md) cover short-clip
CT2/native speed and quality, not long-form validation or guaranteed conversion
parity. VAD chunking is not exposed by the Lambda handler or local browser UI.

## Optional local browser UI

Install `pip install -e '.[web]'`, then run `phowhisper-app` or `python -m app`.
The restored Gradio UI supports WAV upload/microphone recording, a spectrogram,
CT2 transcription with the native/GPT-2 control disabled. It binds only to `127.0.0.1`
and never creates a public share link. See [local app](docs/guides/local-app.vi.md) for
environment setup, local snapshots and privacy.
This is separate from the static `frontend/` and is excluded from the Lambda image.

## Local train, validation and test

Use explicit, disjoint JSON manifests and a local HF small snapshot:

```sh
phowhisper-train --model /models/hf-small \
  --train /data/train.json --validation /data/dev.json \
  --output /runs/small-01 --device cpu --epochs 3
python -m training.local.evaluate --run /runs/small-01 \
  --test /data/test.json --output /runs/small-01/test-report.json
```

Training selects the best checkpoint using validation loss only. The final test
is a separate action and does not change model selection. See
[local training](docs/training/local-training.vi.md) for audio requirements, resume,
split-overlap checks, provenance and conversion.

For existing transcript pairs, run quality-only evaluation:

```sh
phowhisper-evaluate pairs.jsonl
```

Each JSONL row has `reference` and `hypothesis` strings. This command reports
WER/CER; it does not run inference or measure latency.

## Production boundary

The repository includes a Lambda Function URL handler, CPU Dockerfile and a
small static frontend. The default image uses CT2 CPU and contains no native Whisper, training code or GPT-2.
Supply approved model artifacts before building it.

The current API accepts base64 mono 16-bit PCM WAV at 16 kHz, up to 30 seconds.
It does not implement long-audio jobs or S3 uploads. The frontend does not provide
authentication; configure a real authenticated gateway or signed caller before
private use. CORS is not authentication.

See [deployment](docs/deployment/deployment.vi.md) for artifact checks, ECR, IAM, limits,
concurrency and privacy. CPU capacity and cold start have **not** been measured
for this deployment. No AWS resources are created by these files.

## Source layout

```text
src/phowhisper/   Inference, GPT-2 rescoring and Lambda boundary
training/local/  Offline training and final test evaluation
evaluation/      Transcript-pair WER/CER
scripts/         Data preparation, conversion and model activation
deploy/          CPU Lambda image and dependency pins
frontend/        Static browser UI
app/             Optional local Gradio UI (web extra)
tests/           Supported unit and integration checks
benchmarks/      Retained metric helpers, manifests and annotations
docs/            Current guides and archive index
```

For the current LoRA pilot, see [Kaggle training](docs/training/kaggle-training.vi.md).
Legacy Kaggle workflows, `src.*`/`tools.*` wrappers and historical experiment
runners are retired. Their source is recoverable from Git; see
[archive](docs/archive/archive.vi.md). Historical reports remain in `reports/` and
`outputs/`. They are not measurements of this deployment or evidence that a
new fine-tuned model is better. Old reproduction commands belong to their
recorded revision, not the current package.

## Development checks

```sh
python -m pytest tests -q
ruff format --check src training evaluation scripts tests benchmarks
git diff --check
```

Ruff is pinned to `0.14.5`. It currently enforces formatting only; semantic lint
rules are not enabled. Tests use small fixtures and mocks, not model downloads
or real training. Artifact parity, actual ASR quality and deployment capacity
must be verified separately before release.

## Licenses

Review the [PhoWhisper-small model card](https://huggingface.co/vinai/PhoWhisper-small)
and [Vietnamese GPT-2 model card](https://huggingface.co/NlpHUST/gpt2-vietnamese).
The repository has no source LICENSE file; do not assume an MIT license.
