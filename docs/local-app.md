# Optional local Gradio UI

This app is for a trusted local workstation, not a production server. It is
separate from `frontend/` (the static Lambda client) and excluded from the Lambda
Docker context. Core installs do not depend on Gradio.

## Install and prepare

Use Python 3.12 and a compatible CT2 build (GPU also needs CUDA/cuDNN).
PyAV decodes files; PyTorch/native Whisper are not runtime dependencies.
From the repository root:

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

Provision a trusted converted CT2 small artifact directory using the
[README preparation instructions](../README.md#prepare-a-model). No app build or
help command loads weights; inference uses local artifacts only. CPU INT8 is the
default; select `cuda` for FP16 with compatible CT2 libraries.
Restart after changing model paths or weights:
the pipeline caches one model per process. Gradio is pinned to `5.49.1`; the web
extra includes SoundFile, Librosa and Matplotlib for validation/visualization.

Equivalent launch: `python -m app` or `python -m app.web.app`. Help is available via
`phowhisper-app --help` or `python -m app --help`. Open `http://127.0.0.1:7860`.
There is no host/share override: launch is loopback-only with `share=False` and
inference queue concurrency one. Do not publish it through a proxy or tunnel.

## Workflow and limits

Upload a WAV or record with the microphone, inspect its Log-Mel spectrogram,
then click **Transcribe**. Browser microphone access requires browser permission
and a secure context (localhost normally qualifies). Gradio converts recording
input to WAV; callbacks require an existing, readable, nonempty WAV.

Native/GPT-2 rescoring is disabled in both UI and callbacks. CT2 public-style text
can handle longer files, with greater memory/runtime cost. For audited VAD/chunks
and enclosing chunk intervals, use the separate long-form API/CLI. This local app
does not impose the Lambda API's size/PCM limits.

Changing/deleting audio clears the previous plot/transcript. **Clear** also resets
the input and rescoring checkbox. Figures are detached from Matplotlib's open
figure registry after creation. Internal exception details are not shown to users;
verify local artifact paths and audio setup if a generic failure appears.

Audio and transcripts remain on the local workstation, but Gradio/browser caches
and temporary audio files can persist. Manage local temporary storage according
to your privacy policy. Analytics are disabled; there are no public share links
and callbacks do not log paths, audio or transcripts. This is not authentication
or a sandbox for hostile files. Do not use sensitive audio on a shared machine.

## Verification scope

Synthetic WAV tests mock only model inference and exercise actual Gradio Blocks,
event configuration and plot serialization. They do not establish transcription
quality. Browser interaction, microphone hardware and real local-model end-to-end
inference must be checked separately on the target workstation.
