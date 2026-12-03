# Fine-tune PhoWhisper-small offline

**English** · [Tiếng Việt](local-training.vi.md)

This is full FP32 fine-tuning, not LoRA. For decoder-only changes, see [Kaggle LoRA](kaggle-training.md). Run from the repo root in a separate Python 3.11–3.12 environment. Use PyTorch for your hardware, `transformers==4.57.6`, `accelerate>=1.2,<2`, NumPy, SoundFile, and `jiwer==4.0.0`. Do not install this stack in Lambda.

## Prepare model and data

- Use a local Whisper **small** Hugging Face snapshot with weights, config, tokenizer, and feature extractor. The loader never downloads weights. Keep the original revision and hashes.
- Provide one nonempty JSON array per split:

```json
[{"id":"train-001","audio_path":"audio/001.wav","reference":"xin chào"}]
```

- Resolve paths from the manifest. IDs, resolved paths, and audio hashes must not repeat within or across splits. Also split by speaker and session; hashes do not detect different extracts of the same recording.
- Audio must be finite, mono at 16 kHz, at most 30 seconds. Text must fit 448 decoder tokens. The trainer does not resample or truncate.

## Train, resume, and test

```sh
python -m training.local.train --model /models/hf-small --train /data/train.json --validation /data/dev.json --output /runs/small-01 --device cpu --seed 42 --epochs 3 --batch 1 --accumulation 4
python -m training.local.train --model /models/hf-small --train /data/train.json --validation /data/dev.json --output /runs/small-01 --device cpu --seed 42 --epochs 3 --batch 1 --accumulation 4 --resume /runs/small-01/checkpoint-100
python -m training.local.evaluate --run /runs/small-01 --test /data/test.json --output /runs/small-01/test-report.json --device cpu
```

| Step | Rule |
| --- | --- |
| Device | CPU by default; `--device cuda` fails if CUDA is unavailable. |
| Selection | Pick the lowest validation loss at the end of an epoch. Do not use test data for selection. `best/` is an HF snapshot. |
| Resume | Keep output directory and manifest provenance. Optimizer, scheduler, and RNG are in checkpoints. Raising total epochs changes the scheduler, so it is not the same trajectory. |
| Records | Keep `selection.json`, `run.json`, and `epochs.json` private when they contain transcript, file paths, or other provenance. |
| Test | Reject overlaps with train/dev; report raw-text WER/CER. Keep the selected checkpoint unchanged. Seeds do not guarantee identical results on all machines. |

## Export

Use `scripts.convert.convert_ct2` to convert `best/` for the runtime. Test quality and verify provenance. Do not rename HF weights to `.pt` or use native format in CT2. See [archive](../archive/archive.md) for the retired training tools.
