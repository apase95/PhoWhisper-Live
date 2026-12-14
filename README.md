# PhoWhisper-Live

**English** · [Tiếng Việt](README.vi.md)

**PhoWhisper-Live** is a real-time transcription project built on `phowhisper`, an offline speech-to-text model. The streaming layer decodes audio windows again as more audio arrives, sends draft text, and then finalizes each segment. The model weights and encoder/decoder architecture are unchanged.


![PhoWhisper architecture](docs/assets/architecture/whisper-architecture.png)
![PhoWhisper-Live architecture](docs/assets/architecture/phowhisper-live-architecture.svg)

## Live demo

![PhoWhisper Live demo: Vietnamese transcript updates in Chrome](public/assets/PhoWhisper_Live_Demo_Video.gif)

[Full-resolution recording (WebM)](public/assets/PhoWhisper_Live_Demo_Video.webm). This recording shows a local Chrome test, not an AWS deployment.

## AWS production architecture

![Production architecture](public/assets/PhoWhisper_Live_Light_Deployment_Architecture.png)


## Features

| What do you want to do? | What to use |
| --- | --- |
| Transcribe a Vietnamese audio file | `phowhisper --audio` or `phowhisper.pipeline.transcribe` |
| Transcribe a long recording | `phowhisper-longform`, Silero VAD, per-segment JSON |
| Stream transcripts in real time | Next.js + TypeScript + AudioWorklet → WebSocket → FastAPI + CT2 |

## Benchmark

| Metric | Description | Result |
| --- | --- | --- |
| **CER · short clips**| Character error rate against the reference transcript. | **5.82%** on VietBud500 |
| **WER · short clips** | Error rate on whitespace-separated tokens, including substitutions, deletions, and insertions. | **7.85%** on VietBud500 |
| **RTF** | Processing time divided by audio duration; below 1 means processing is faster than playback. | **0.045** on VietMed100, with a median of **28.1 seconds** to process **625 seconds of audio** |
| **Speed compared with native Whisper** | Compares total transcription time on the same 10 long recordings using the same GPU. | **CT2 was 2.96× as fast**: **521.7 seconds** versus **1,544.3 seconds**. |
| **WER · long recordings** | Scored separately on long recordings | **17.18% → 15.80%** on 10 long recordings |
| **p95 `final` processing time** | The processing time that about 95% of `final` windows did not exceed in the benchmark | **2.06 seconds** with CT2 CPU INT8 |

## Installation

**1. Clone the repository and install the Python runtime.**

```sh
git clone https://github.com/apase95/PhoWhisper-Live.git
cd PhoWhisper-Live
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e .
```

**2. Prepare a PhoWhisper-small CT2 artifact.**
- The runtime only loads local models and does not download weights during inference
- Use a verified CT2 artifact, or convert a local Hugging Face snapshot of `vinai/PhoWhisper-small` at revision `a86b604c346caf7148c37512eafe783a16420adb`

```sh
pip install -e '.[ct2-conversion]'
python -m scripts.convert.convert_ct2 --source /approved/hf-small \
  --output /models/ct2-small --quantization float32
export PHOWHISPER_CT2_MODEL_PATH=/models/ct2-small
```

## Quick start

```sh
phowhisper --audio audio.wav
phowhisper-longform --audio recording.wav --output transcript.json
```


## License

Project-owned source code is licensed under the [MIT License](LICENSE). This license does not change the terms for third-party code, libraries, images, icons, or benchmark data and annotations. [VinAI's PhoWhisper-small](https://huggingface.co/vinai/PhoWhisper-small) is released under BSD 3-Clause. Keep the required notices and check the original terms before distributing models or third-party materials.
