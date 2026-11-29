# Offline small-only training

For decoder-only LoRA, feature caching, dev-WER selection and a Kaggle notebook,
see [Kaggle LoRA training](kaggle-training.md). The trainer below remains FP32
full fine-tuning, not LoRA.

Run from the repository root. Training is a development workflow, not part of
the Lambda runtime. Use Python 3.11–3.12 and install PyTorch for your hardware,
`transformers==4.57.6`, `accelerate>=1.2,<2`, `numpy`, `soundfile` and `jiwer==4.0.0`
in an isolated environment. Provision all dependencies and model files beforehand.
No command downloads model artifacts: all model loads use `local_files_only=True`.

Use an operator-provided local Hugging Face Whisper **small** snapshot containing
weights, config, tokenizer and feature extractor. Architecture checks are not proof
of weight origin: retain the upstream revision and artifact checksums yourself.
CPU is the default; `--device cuda` fails if CUDA is unavailable. FP32 is used.

Each split is a nonempty JSON array, for example:

```json
[{"id":"train-001","audio_path":"audio/001.wav","reference":"xin chào"}]
```

Paths resolve relative to the manifest. IDs, resolved paths and SHA256 audio
contents must be unique within and across splits. Audio must already be finite
mono 16 kHz and at most 30 seconds; longer audio must be segmented beforehand.
Transcripts must fit the 448-token decoder context. No silent resampling/truncation.
Keep speakers/sessions disjoint during curation too; byte hashes cannot detect
different encodings or different excerpts of the same recording.

```sh
python -m training.local.train --model /models/hf-small --train /data/train.json --validation /data/dev.json --output /runs/small-01 --device cpu --seed 42 --epochs 3 --batch 1 --accumulation 4
python -m training.local.train --model /models/hf-small --train /data/train.json --validation /data/dev.json --output /runs/small-01 --device cpu --seed 42 --epochs 3 --batch 1 --accumulation 4 --resume /runs/small-01/checkpoint-100
python -m training.local.evaluate --run /runs/small-01 --test /data/test.json --output /runs/small-01/test-report.json --device cpu
```

Training accepts no test manifest and selects weights exclusively by lowest
validation loss at epoch boundaries. Trainer checkpoints retain optimizer,
scheduler and RNG state; resume requires the same output directory and manifest
provenance. Keep training options unchanged except increasing total epochs.
Increasing epochs changes the scheduler horizon and is not a trajectory-identical
continuation. Source snapshot identity must be checked against your retained
checksums; a filesystem path alone does not prove immutable model provenance.
An existing nonempty output cannot be accidentally overwritten by a fresh run.
`best/` is the selected Hugging Face snapshot, not an OpenAI Whisper `.pt` file.
`selection.json` identifies its validation checkpoint/score; `run.json` records
manifest hashes, audio hashes, source and seed. `epochs.json` records observed
epoch/save events via the existing atomic metadata writer. Treat these files as
private: they include transcript and filesystem provenance.

Final test evaluation is a separate explicit action; it rejects overlap against
the saved training/validation identities, reports raw-text WER/CER and predictions,
and never updates model selection. Preserve the frozen run and report; repeated
test-guided tuning invalidates holdout status. Seeds/deterministic Torch operations
reduce randomness, but do not promise cross-hardware/version identical results.

For native inference, convert `best/` using the repository's
`python -m scripts.convert.convert_phowhisper --help` interface, preserving its
provenance and using small architecture. Do not point native inference at an HF
directory or rename HF weights to `.pt`. Conversion/parity must be verified on
operator artifacts separately; no real training/conversion was run for this change.

Historical Kaggle training and the fixed VietMed100 trainer are retired; Git
history retains their sources. Existing data, checkpoints and previous-output
results are not removed. Do not publish them in migration commits.
