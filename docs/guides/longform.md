# Transcribe long files with CTranslate2

**English** · [Tiếng Việt](longform.vi.md)

This is file processing, **not streaming**. The full waveform stays in RAM. It uses local CT2 without native or GPT-2 retries.

## Setup

```sh
pip install -e .
export PHOWHISPER_CT2_MODEL_PATH=/approved/ct2-small
export PHOWHISPER_DEVICE=cuda
export PHOWHISPER_COMPUTE_TYPE=float16
phowhisper-longform --audio recording.wav --output transcript.json
```

CPU defaults to INT8; CUDA defaults to FP16 with compatible libraries. Use an approved HF snapshot for conversion, verify hashes, and keep `conversion.json`. The checked upstream revision is `a86b604c346caf7148c37512eafe783a16420adb`. Use `--ct2-model` or the environment variable for your CT2 path, not `.pt`.

## Audio and decode

| Step | Default and limits |
| --- | --- |
| Input | PyAV reads mono float32 at 16 kHz. Arrays must be finite and in `[-1,1]`. |
| Speech detection | Silero ONNX VAD; at least 500 ms of silence; other speech thresholds use model defaults. |
| Chunking | Up to 24.6 seconds of speech plus padding; padded chunks up to 25 seconds, with 200 ms padding. No overlap. Long continuous speech may need a hard cut. |
| Coverage | The default sends all audio to ASR. `--no-full-audio` can skip VAD gaps, which may not all be silence. JSON retains `speech_regions` and `chunks`. |
| Decode | Vietnamese, beam 1, fallback temperatures `[0,.2,.4,.6,.8,1]`, `best_of=5` during fallback. Model timestamps, word timestamps, and internal VAD are off. |

Use `LongFormConfig(beam_size=5)` only if your measurements support it. On 03/07/10, beam 5 improved pooled WER by 0.219 percentage points, was 15.48% slower, and made 07 worse. See the [beam report](../../reports/beam1-vs5-3samples-20261117.md).

## Times and context

- `timestamp_source="chunk"` uses the exact range of the input chunk in the original file. It is not word alignment. The [03/07 report](../../reports/ct2-0307-repair-20261117.md) shows why model time tokens are not used here.
- `--context` is off by default. It uses only the tail of the last unflagged chunk (up to 32 words, 256 characters, or 64 Whisper tokens). A gap of at least three seconds or a flagged chunk resets context.
- Empty output, low log probability, repeats, high word rate, or VAD conflicts are review flags, not proof of errors. The experimental retry controller is retired; see the [report](../../reports/decode-control-worst3-20261117.md) and tag `v0.1`.

## Python API and tests

```python
from phowhisper.longform import transcribe_longform
result = transcribe_longform("recording.wav")
```

The CLI refuses to overwrite JSON and writes private output. Set your own access and retention limits. This guide does not extend Lambda's 30-second limit.

```sh
PYTHONPATH=.:src python -m unittest discover -s tests/smoke \
  -p test_ct2_runtime_smoke.py -v
PYTHONPATH=.:src python -m unittest discover -s tests/smoke \
  -p test_longform_smoke.py -v
```

Smoke tests use synthetic audio and model/VAD mocks. They do not prove production speed or quality.
