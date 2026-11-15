# Usage

Install with `pip install -e .`. Provide a trusted converted multilingual
Whisper-small checkpoint at `models/phowhisper-small.pt` or set
`PHOWHISPER_MODEL_PATH`. CPU is the default; set `PHOWHISPER_DEVICE=cuda`
explicitly for a suitable CUDA environment. Restart workers after changing artifacts.

```sh
phowhisper --audio audio.wav
phowhisper --audio short.wav --rescore
phowhisper-evaluate pairs.jsonl
```

File inference needs FFmpeg. Python: `from phowhisper.pipeline import transcribe`;
call `transcribe("audio.wav")`. Optional speed adjustment requires the `audio`
extra. Rescoring requires `pip install -e '.[rescore]'` and
`PHOWHISPER_GPT2_PATH` pointing to a complete local GPT-2 snapshot.
No model is downloaded during inference. Rescoring only processes the first
30 seconds and can reduce accuracy; the acoustic gate may skip the LM and LM
errors fall back to top-1. Fast inference supports longer local files.

Quality input is JSONL, one `{"reference":"xin chào","hypothesis":"xin chào"}`
pair per line. The command reports corpus WER/CER, not runtime performance.
Normalization is NFC and collapsed whitespace, case and punctuation retained;
CER excludes spaces. Empty references/empty corpora are rejected. Keep held-out
test data separate from tuning; these metrics do not establish upstream non-overlap.

Serve `frontend/` with a static HTTPS host and configure the Function URL in the
page. See [deployment](deployment.md) before enabling access. Streamlit and legacy
module aliases are retired; only `phowhisper` is the supported runtime import.
