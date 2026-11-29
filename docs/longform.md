# CT2-only long-form inference

Native Whisper and native/GPT-2 retry are temporarily disabled. The runtime uses
local faster-whisper/CTranslate2; it does not download weights. Offline native
conversion/training tools and historical reports are not active runtime paths.

## Setup

```sh
pip install -e .
export PHOWHISPER_CT2_MODEL_PATH=/approved/ct2-small
export PHOWHISPER_DEVICE=cuda
export PHOWHISPER_COMPUTE_TYPE=float16
phowhisper-longform --audio recording.wav --output transcript.json
```

CPU defaults to `int8`; CUDA defaults to `float16`. CT2 GPU needs compatible
CUDA/cuBLAS/cuDNN libraries, independently of PyTorch. PyAV is pinned to16.1.0
for faster-whisper1.2.1 compatibility. No PyTorch model is loaded at inference.

The current workstation's default CT2 path is
`models/official/ct2-preparation-20261116/ct2-small-fp32`. Override with the env
variable or `--ct2-model`. A `.pt` checkpoint is not a CT2 artifact. Convert only
an operator-approved local HF snapshot with `scripts.convert.convert_ct2`, retain
`conversion.json` and independently verify source identity/hashes. The official
source revision used here is `a86b604c346caf7148c37512eafe783a16420adb`.

## VAD and chunking

- Decode the file to mono float32 16kHz using PyAV. Array inputs must already be
  finite mono floats at16kHz, in[-1,1]. The whole waveform resides in memory;
  this is not streaming or bounded-memory transcription.
- Bundled Silero ONNX VAD, minimum silence500ms; model defaults for speech
  threshold/minimum speech duration. No Torch Hub download.
- Maximum VAD speech core24.6s, maximum padded chunk25s, padding200ms.
- Merge nearby regions only within the chunk budget. Neighbor padding is clamped
  at the midpoint, without overlap. Continuous speech may still need a hard cut.
- Quantize each chunk boundary once to actual sample indices. All detected speech
  must be covered, every sample offset remains in the original file timeline.
- Full audio is the default: VAD suggests cuts, but every sample is sent to ASR.
  Use `--no-full-audio` or `LongFormConfig(full_audio=False)` to skip VAD gaps.
- `speech_regions` and `chunks` are retained in JSON for auditing. In VAD-only
  mode, skipped audio is not necessarily silence.

## Decoding and timestamps

CT2 beam1, best_of5 on temperature fallback `[0,.2,.4,.6,.8,1]`, Vietnamese,
`without_timestamps=True`, `word_timestamps=False`, internal VAD off because the
outer pipeline already segmented audio. The CT2 backend is cached per worker
and reused by the public text API and long-form API with identical path/device/
precision. No native fallback. No reference prompts.

`LongFormConfig(beam_size=5)` enables an experimental wider search; default stays1.
Beam size is passed per request, not stored on the cached backend. Sampling fallback
still uses best_of5. On03/07/10, beam5reduced pooled WER only0.219percentage points,
was15.48%slower and worsened07WER; it is not an always-more-accurate preset.
See [measured beam comparison](../reports/beam1-vs5-3samples-20261117.md).

**All exposed segment times are exact enclosing chunk intervals**, with
`timestamp_source="chunk"`. They are not sentence/word alignment. Text-only
backend timestamps are ignored because they are not meaningful acoustic
alignment; the orchestrator's finite/monotonic/in-bounds validation remains.
We do not clamp invalid model-generated timestamps or call broad chunk timing
"fixed subtitles". Gold word times or a separately validated forced aligner are
needed before claiming subtitle alignment accuracy.

This replaces the timestamp-token first pass, which emitted an end time19.76s
for an8.944s chunk on03 and2s for a1.68s chunk on07. See the
[real two-file rerun](../reports/ct2-0307-repair-20261117.md).

## Experimental CT2 decode controller (off by default)

`LongFormConfig(decode_control=True)` or CLI `--decode-control` enables a fixed
reference-free policy. It requires beam1/context off and never calls native/GPT-2.
All first passes finish before selecting retry targets; no new prompts/hotwords.

Gates: existing quality flags, avg logprob below-0.35 or chunk<=2s. Rank existing
quality flags first, then signal count, then lowest score. Retry at most
floor(25%ofchunks), minimum1for nonempty files, with the same cached CT2 on the
same audio interval at beam5/temperature0 (no fallback). No changed VAD/chunking.

Selection rejects empty/abnormal candidates. With a nonempty original, reject
changed digit sequences and lengths outside75–125%of the original whitespace-token
count, then require available score and either cleared quality flags without
worse score or at least0.08logprob gain. Empty-to-nonempty recovery is a separate,
unverified path. These heuristics are NOT proof of correctness and do not protect
numbers spelled as words. Retry failure/invalid timing keeps the
first pass; selected output is explicitly `selected_unverified`.

JSON retains `first_pass_text` and `chunks[].control` with original/candidate
segments, scores, gates and decision reason. `retry_status` also reports
`unchanged`, `rejected`, `failed`, `budget_skipped`. Chunk intervals remain coarse,
not word alignment. No postprocessing or topic feature is restored.

**Measured result on01/07/10: WER27.2454%→27.2685%, time+7.65%.** Twenty retries
selected one changed candidate, which worsened the reference score. Keep the
controller disabled for normal use. See [full negative experiment and audit](
../reports/decode-control-worst3-20261117.md). Gradio/public short-clip API remains
unchanged; this experiment is in the long-form API/CLI only.

## Context and review signals

Context remains off by default. `--context` uses only a short tail from an
unflagged previous chunk, capped32whitespace tokens/256characters/64Whisper
vocabulary tokens. It resets after a gap>=3s or flagged chunk. It cannot certify
accuracy and may propagate errors.

Empty output, low log probability, repetition, high word rate and no-speech/VAD
conflict remain review signals. They are heuristics, not correctness
probabilities. `--rescore-hard` is removed; `rescore_hard=True` or a native backend
at the public API fails explicitly. No CT2/native/GPT-2 triple loading.

## API and verification

```python
from phowhisper.longform import transcribe_longform
result = transcribe_longform("recording.wav")
# Keep text and JSON private; JSON includes original-file chunk intervals.
```

The CLI refuses overwrite and creates private JSON files. Apply upload/duration
limits and access/retention controls outside this local file API. This does not
extend the30s Lambda boundary, add jobs, or make a public authenticated service.

```sh
PYTHONPATH=.:src python -m unittest discover -s tests/smoke \
  -p test_ct2_runtime_smoke.py -v
PYTHONPATH=.:src python -m unittest discover -s tests/smoke \
  -p test_longform_smoke.py -v
```

Smoke uses synthetic audio and model/VAD mocks, not quality evidence. The03/07
rerun is one exploratory configuration on two known samples, not a held-out
validation of all10recordings or CPU/Lambda speed.
