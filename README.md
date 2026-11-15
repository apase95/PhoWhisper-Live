# PhoWhisper-small

Vietnamese speech recognition with **PhoWhisper-small** and optional local GPT-2
rescoring. Train, validate and test on your own machine. Deploy only inference
code in an AWS Lambda CPU container.

The runtime uses OpenAI Whisper Python/PyTorch, not faster-whisper or GGML.
The upstream starting model is `vinai/PhoWhisper-small`, revision
`a86b604c346caf7148c37512eafe783a16420adb`. Architecture checks verify the small
shape, not the origin or quality of its weights.

## Install

Use a separate Python environment. Python 3.12 is the deployment target.
Install the PyTorch build for your hardware first; the Lambda image uses CPU.

```sh
pip install -e '.[conversion,dev]'
# Local training and final test evaluation:
pip install -e '.[training]'
# Optional GPT-2 rescoring:
pip install -e '.[rescore]'
```

FFmpeg is needed for CLI audio-file decoding. The Lambda boundary accepts only
PCM WAV and converts it to a waveform without calling FFmpeg.
Model weights and datasets are not included in this package.

## Prepare a model

Provision approved model files before inference. For the upstream checkpoint,
this explicit preparation command downloads and converts a pinned revision:

```sh
python -m scripts.convert.convert_phowhisper --download \
  --model-id vinai/PhoWhisper-small \
  --revision a86b604c346caf7148c37512eafe783a16420adb \
  --output models/phowhisper-small.pt
```

For a local fine-tuned snapshot, use the converter's local input options:
`python -m scripts.convert.convert_phowhisper --help`.
Keep source hashes and conversion provenance. Never rename HF weights to `.pt`.
Inference does not download model files.

## Transcribe

```sh
phowhisper --audio audio.wav
```

```python
from phowhisper.pipeline import transcribe

text = transcribe("audio.wav")
```

- CPU is the default. Set `PHOWHISPER_DEVICE=cuda` explicitly for a local GPU.
- Set `PHOWHISPER_MODEL_PATH` to override `models/phowhisper-small.pt`.
- A worker caches its model. Restart it after changing artifacts or configuration.
- GPT-2 is off by default. To use it, provision a complete local GPT-2 snapshot,
  set `PHOWHISPER_GPT2_PATH`, and use `--rescore` or `rescore=True`.
- Rescoring reads only the first 30-second window. It does not segment long audio
  and does not guarantee better accuracy. Use it only with prepared short clips.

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
[local training](docs/local-training.md) for audio requirements, resume,
split-overlap checks, provenance and conversion.

For existing transcript pairs, run quality-only evaluation:

```sh
phowhisper-evaluate pairs.jsonl
```

Each JSONL row has `reference` and `hypothesis` strings. This command reports
WER/CER; it does not run inference or measure latency.

## Production boundary

The repository includes a Lambda Function URL handler, CPU Dockerfile and a
small static frontend. The default image contains no training code or GPT-2.
Supply approved model artifacts before building it.

The current API accepts base64 mono 16-bit PCM WAV at 16 kHz, up to 30 seconds.
It does not implement long-audio jobs or S3 uploads. The frontend does not provide
authentication; configure a real authenticated gateway or signed caller before
private use. CORS is not authentication.

See [deployment](docs/deployment.md) for artifact checks, ECR, IAM, limits,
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
tests/           Supported unit and integration checks
benchmarks/      Retained metric helpers, manifests and annotations
docs/            Current guides and archive index
```

Kaggle workflows, Streamlit, legacy `src.*`/`tools.*` wrappers and historical
experiment runners are retired. Their source is recoverable from Git; see
[archive](docs/archive.md). Historical reports remain in `reports/` and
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
