# PhoWhisper-Live

**English** · [Tiếng Việt](README.vi.md)

[Documentation](docs/README.md) · [Latest release: v0.2](https://github.com/apase95/PhoWhisper-Live/releases/tag/v0.2) · [Live MVP roadmap](https://github.com/apase95/PhoWhisper-Live/milestone/1)

**PhoWhisper-Live aims to transcribe Vietnamese speech from a microphone in real time.** It uses PhoWhisper-small with CTranslate2. The streaming service will decode audio windows again as more sound arrives. It will send draft text (`partial`) and confirmed text (`final`) without changing the model weights or the encoder and decoder.

> **Status:** Offline transcription works today. The Next.js interface, WebSocket service, and AWS Live setup are designs only. There is no live command or live latency result yet.

![PhoWhisper-Live design: audio session, CT2 model, and transcript updates](docs/assets/architecture/phowhisper-live-architecture.svg)

## Features

| What do you want to do? | Use | Status |
| --- | --- | --- |
| Transcribe a Vietnamese file | `phowhisper --audio` or `phowhisper.pipeline.transcribe` | Available offline |
| Transcribe a long recording | `phowhisper-longform` with Silero VAD | Available; times are chunk ranges, not word timings |
| Try a microphone locally | `phowhisper-app` (Gradio) | Available; it transcribes after you finish recording |
| See text while you speak | Next.js + TypeScript + AudioWorklet → WebSocket → FastAPI + CT2 | [Proposed design](docs/architecture/phowhisper-live.md) |
| Compare live and offline results | Real-time replay, `partial`/`final` latency, WER/CER with Vietnamese accents | Planned |

## Installation

**1. Clone the repo and install the Python runtime.** Use a separate Python 3.12 environment.

```sh
git clone https://github.com/apase95/PhoWhisper-Live.git
cd PhoWhisper-Live
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

<a id="prepare-a-model"></a>

**2. Prepare PhoWhisper-small in CT2 format.** Use a trusted local CT2 directory, or convert an approved local Hugging Face snapshot of `vinai/PhoWhisper-small` at revision `a86b604c346caf7148c37512eafe783a16420adb`:

```sh
pip install -e '.[ct2-conversion]'
python -m scripts.convert.convert_ct2 --source /approved/hf-small \
  --output /models/ct2-small --quantization float32
export PHOWHISPER_CT2_MODEL_PATH=/models/ct2-small
```

Keep `conversion.json` and the source hashes. The runtime does not download weights. CPU defaults to INT8; set `PHOWHISPER_DEVICE=cuda` for FP16 with compatible CUDA/cuDNN libraries. Use a CT2 directory, not a `.pt` file. Restart the process after replacing the artifact.

## Quick start

```sh
phowhisper --audio audio.wav
phowhisper-longform --audio recording.wav --output transcript.json
```

- For the local UI, run `pip install -e '.[web]'`, then `phowhisper-app`.
- To score transcripts, run `phowhisper-evaluate pairs.jsonl`. Each line needs `reference` and `hypothesis`.
- See the [usage guide](docs/guides/usage.md) and [benchmark tools](benchmarks/README.md).

## Live roadmap

1. **Replay audio:** send PCM16 mono at 16 kHz at its original speed. Measure latency and compare WER/CER with offline CT2.
2. **Run a WebSocket session:** manage audio buffers, speech detection, and decode jobs. `final` closes one segment; `completed` ends the session.
3. **Build the web UI:** record with AudioWorklet and use `segment_id`/`revision` to replace draft text safely.
4. **Test the AWS pilot:** measure load and p95 latency before expanding access. The [AWS design](docs/deployment/diagrams/README.md#phowhisperlive) keeps the website apart from the audio connection.

## Learn more

- [Current architecture](docs/architecture/architecture.md) · [Live protocol](docs/architecture/phowhisper-live.md#ui-and-websocket-v1).
- [Offline training](docs/training/local-training.md) · [Kaggle LoRA](docs/training/kaggle-training.md). Neither runs inside the Live service.
- [Current Lambda WAV upload](docs/deployment/deployment.md) · [v0.1 backup](https://github.com/apase95/PhoWhisper-Live/releases/tag/v0.1) for retired experiments.

## Tests

```sh
pip install -e '.[dev,web,training,lora,conversion,ct2-conversion]'
python -m pytest tests -q
```

Synthetic tests do not prove speech quality or a latency guarantee. The repository does not include model weights, datasets, or private recordings.

## License

Project-owned source code is under the [MIT License](LICENSE). This does not change the licenses of third-party code, dependencies, images, icons, or benchmark data and annotations. [VinAI PhoWhisper-small](https://huggingface.co/vinai/PhoWhisper-small) is listed as BSD 3-Clause. Keep applicable notices and check the original terms before distributing model artifacts or third-party material.
