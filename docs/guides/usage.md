# Get started

**English** · [Tiếng Việt](usage.vi.md)

## Install and prepare the model

```sh
pip install -e .
export PHOWHISPER_CT2_MODEL_PATH=/path/to/ct2-small
```

Use a trusted local CT2 model. See [model setup](../../README.md#prepare-a-model). CPU uses INT8 by default; set `PHOWHISPER_DEVICE=cuda` for FP16 with compatible libraries. Restart after changing the artifact. The runtime does not download weights or run native `.pt` models, GPT-2, or time stretching.

| Task | Command |
| --- | --- |
| Transcribe a file | `phowhisper --audio audio.wav` |
| Transcribe from Python | `phowhisper.pipeline.transcribe("audio.wav")` |
| Transcribe a long recording | `phowhisper-longform --audio recording.wav --output private.json` |
| Score transcript pairs | `phowhisper-evaluate pairs.jsonl` |
| Use the local UI | `pip install -e '.[web]'`, then `phowhisper-app --port 7860` |

- PyAV decodes files. [Long transcription](longform.md) uses Silero VAD and reports chunk ranges, not word timings.
- See [Gradio](local-app.md) or [Lambda deployment](../deployment/deployment.md). The static upload page needs HTTPS and a configured Function URL.

## Score transcripts

Use one JSON pair per line: `{"reference":"xin chào","hypothesis":"xin chào"}`. WER/CER apply NFC and collapse whitespace; case, punctuation, and Vietnamese accents stay. CER excludes spaces. Empty references and empty datasets are rejected. Keep test data separate from tuning data. Scores do not prove that pretraining data did not overlap.
