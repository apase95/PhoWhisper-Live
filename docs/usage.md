# Usage

Install with `pip install -e .`. Provide a trusted local CT2 PhoWhisper-small
artifact directory via `PHOWHISPER_CT2_MODEL_PATH`. CPU INT8 is the default;
set `PHOWHISPER_DEVICE=cuda` for CUDA FP16 with compatible CT2 libraries.
Native `.pt` inference and GPT-2 retry are disabled. Restart after artifact changes.

```sh
phowhisper --audio audio.wav
phowhisper-longform --audio recording.wav --output private.json
phowhisper-evaluate pairs.jsonl
```

PyAV decodes files. Python: `from phowhisper.pipeline import transcribe`;
call `transcribe("audio.wav")` for CT2 public-style text. No runtime model downloads,
native fallback or time stretching. For Silero VAD and bounded chunks, use
`transcribe_longform` from `phowhisper.longform`. Its timestamps are enclosing
chunk intervals (`timestamp_source="chunk"`), not word alignment/subtitles.
See [long-form details](longform.md).

Quality input is JSONL, one `{"reference":"xin chào","hypothesis":"xin chào"}`
pair per line. The command reports corpus WER/CER, not runtime performance.
Normalization is NFC and collapsed whitespace, case and punctuation retained;
CER excludes spaces. Empty references/empty corpora are rejected. Keep held-out
test data separate from tuning; these metrics do not establish upstream non-overlap.

Serve `frontend/` with a static HTTPS host and configure the Function URL in the
page. See [deployment](deployment.md) before enabling access. For the separate
optional local Gradio UI, install `pip install -e '.[web]'` and run
`phowhisper-app --port 7860` or `python -m app`. See [local app](local-app.md).
Legacy module aliases remain retired; `phowhisper` is the supported runtime import.
