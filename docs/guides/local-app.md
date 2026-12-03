# Local Gradio app

**English** · [Tiếng Việt](local-app.vi.md)

Use this app on a trusted local computer. It is not a public server and is not part of the Lambda image.

## Install and start

Use Python 3.12 and a [trusted CT2 artifact](../../README.md#prepare-a-model).

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e '.[web]'
export PHOWHISPER_CT2_MODEL_PATH=/absolute/path/ct2-small
export PHOWHISPER_DEVICE=cpu
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
phowhisper-app --port 7860
```

Open `http://127.0.0.1:7860`. You can also run `python -m app`. The app binds to loopback, disables sharing, and runs one inference at a time. Do not publish it through a tunnel or proxy. CUDA FP16 needs compatible CUDA/cuDNN libraries. Restart after changing the model.

## Use the app

1. Upload a WAV or record with the microphone. Give the browser permission. Use localhost or a secure context.
2. Check the Log-Mel plot and select **Transcribe**. The WAV must exist, be readable, and not be empty. It transcribes after recording, not live.
3. Change the audio or select **Clear** to remove old results. On a generic error, check the model path and WAV.

The app does not use Lambda's format and size limits. Long files can use more memory; see [long recordings](longform.md). Analytics are off and callbacks do not log audio, paths, or text. The browser and Gradio can still keep temporary files. Do not use sensitive data on a shared machine. Smoke tests use synthetic WAVs and a fake model; test real microphones separately.
