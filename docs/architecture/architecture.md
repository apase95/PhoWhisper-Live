# Current architecture

**English** · [Tiếng Việt](architecture.vi.md)

| Part | Role |
| --- | --- |
| `src/phowhisper/pipeline.py` | Loads a trusted local CT2 model. Each worker caches the backend by path, device, and precision. Default: INT8 on CPU and FP16 on CUDA. |
| `src/phowhisper/longform.py` | Uses Silero VAD and non-overlapping chunks at exact sample boundaries. JSON keeps chunk times, VAD regions, and review flags. |
| `src/phowhisper/lambda_handler.py` | Validates JSON, Base64, and PCM WAV before loading the model. Reads PCM without FFmpeg, removes temporary files, and returns safe error messages. |
| `app.web` | Local Gradio app. Loopback only, no public sharing, one inference at a time. |
| `frontend/`, `deploy/` | Static upload page and small CPU Lambda image. |
| `evaluation/`, `training/local/` | Scores text with WER/CER and trains offline. Convert an HF model to CT2 before serving it. |

## Limits

- No model downloads during inference, native Whisper fallback, or GPT-2.
- `timestamp_source="chunk"` describes the input chunk, not the time of each word.
- Lambda clients cannot choose the model, device, or language model per request. An Origin allowlist is not authentication.
- Gradio is an optional extra and is not in the Lambda image. The runtime does not include datasets or training tools.
- Ruff 0.14.5 checks formatting. Synthetic tests do not prove speech quality, CPU capacity, or AWS behavior.

## Next steps

See the [usage guide](../guides/usage.md), [Lambda setup](../deployment/deployment.md), or the [proposed Live service](phowhisper-live.md).
