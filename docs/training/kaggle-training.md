# Kaggle LoRA pilot for PhoWhisper-small

**English** · [Tiếng Việt](kaggle-training.vi.md)

This decoder-only LoRA pilot is separate from full FP32 training and the CT2 runtime. It does not upload data, start a cloud job, or need a Kaggle API token in the notebook.

## 1. Prepare the environment

Use Python 3.11–3.12 if possible. Keep a compatible Torch/CUDA build (`torch>=2.6`). Do not upgrade every package. Use Transformers 4.57.6 and PEFT 0.18.1. Local CPU tests do not establish T4 speed. The notebook starts training in a separate process.

```bash
python -m pip install -r requirements-lora.txt pytest==9.0.1
```

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  tests/unit/test_lora.py tests/unit/test_local_training.py
```

Tests use synthetic models/audio. They check decoder-only LoRA updates, save/load/merge, cache changes, dev selection, test evaluation, and resume after moving a run.

## 2. Prepare model and data

Use the full local HF snapshot (weights, tokenizer, and configs), not CT2 `model.bin`. It must be Whisper-small with width 768 and 12 layers on each side.

```text
models/official/ct2-preparation-20261116/hf-small/
```

Review the source license and cloud upload rights first. ViMD lists CC BY-NC-ND 4.0. Private storage and `--acknowledge-license` do not grant new rights.

```bash
python -m training.prepare_pilot \
  --model models/official/ct2-preparation-20261116/hf-small \
  --output /path/to/new-vimd-pilot-55m \
  --acknowledge-license
```

- Default: `nguyendv02/ViMD_Dataset` revision `3a5b30157034e7eadd5c75fae1a820c6f9383398`; official train/valid/test, about 40/7.5/7.5 minutes. Balance North/Central/South and cap time per speaker. The result is a pilot, not a random sample.
- Streaming Parquet can still download a large amount of data. `--max-candidates` limits records scanned, not bytes. If coverage is short or splits overlap, `INCOMPLETE.json` marks an incomplete result. Do not train or upload it as complete.
- You can use local `train.json`, `validation.json`, and `test.json` candidate arrays instead. Paths are relative to each manifest:

```bash
python -m training.prepare_pilot --model /path/to/hf-small \
  --candidates /path/to/candidate-manifests --output /path/to/new-pilot \
  --acknowledge-license
```

```json
[
  {
    "id": "utterance-001",
    "audio_path": "audio/utterance-001.wav",
    "reference": "reference transcript",
    "speaker_id": "speaker-001",
    "region": "North"
  }
]
```

Keep `speaker_id` stable across splits. An optional `session_id` also helps check overlap. The export uses mono PCM16 at 16 kHz, skips clips over 30 seconds and text over 448 tokens, and records revision, metadata, and hashes. Do not cut labels to fit.

```text
vimd-pilot-55m/
  audio/*.wav
  train.json
  validation.json
  test.json
  provenance.json
```

Expect about 106 MB for 55 minutes before caching. The on-disk Log-Mel cache keys include audio, text, settings, and package versions.

## 3. Upload code and run on Kaggle

Archive an explicit file list, not your entire repo, home, or secrets. `git archive HEAD` does not include uncommitted changes.

```bash
zip -r /tmp/phowhisper-kaggle-code.zip \
  training requirements-lora.txt notebooks docs/training/kaggle-training.vi.md \
  tests/unit/test_lora.py tests/unit/test_local_training.py \
  -x '*/__pycache__/*'
```

Attach approved private inputs. Open `notebooks/kaggle_lora.ipynb` and set `CODE`, `BASE`, and `DATA`. Use one GPU (`CUDA_VISIBLE_DEVICES=0`) and confirm the device with `nvidia-smi`. Do not assume a T4 or available quota. The real smoke batch checks finite AMP loss and gradients, frozen base weights, adapter updates, and peak CUDA allocation.

```bash
CUDA_VISIBLE_DEVICES=0 python -m training.lora smoke \
  --model /kaggle/input/base/hf-small \
  --train /kaggle/input/pilot/train.json --device cuda --batch 4

CUDA_VISIBLE_DEVICES=0 python -m training.lora train \
  --model /kaggle/input/base/hf-small \
  --train /kaggle/input/pilot/train.json \
  --validation /kaggle/input/pilot/validation.json \
  --output /kaggle/working/runs/pilot-01 \
  --cache /kaggle/working/mel-cache \
  --device cuda --epochs 5 --batch 4 --accumulation 2 --learning-rate 1e-4
```

Settings: LoRA on decoder self-/cross-attention q/v; rank 4, alpha 8, dropout 0.05; no SpecAugment. T4 uses FP16, not BF16. Effective batch is 8; on OOM start a new run at batch 2 and accumulation 4, then run smoke again. CPU uses `--device cpu` without AMP. LR `1e-4` is a starting point. Measure steps before estimating total time.

Select the best checkpoint by dev WER, not test WER. The baseline is measured first. Decode uses greedy Vietnamese transcription, at most 448 tokens, with raw WER/CER under jiwer defaults. Do not compare numbers with a different normalization rule.

## 4. Test, resume, and merge

```bash
python -m training.lora evaluate --model /kaggle/input/base/hf-small \
  --run /kaggle/working/runs/pilot-01 --test /kaggle/input/pilot/test.json \
  --cache /kaggle/working/mel-cache --device cuda \
  --output /kaggle/working/runs/pilot-01/test-adapter.json
# Run again with --baseline and write test-baseline.json.
```

Use a new output path for each report. Keep `run.json`, `baseline-dev.json`, `checkpoint-*`, `selection.json`, and `best/`. An adapter alone cannot resume training. Copy the full run, keep original model/data contents and the same options/dependencies, and add:

```text
--resume /kaggle/working/runs/pilot-01/checkpoint-25
```

Do not override provenance errors. Save a Kaggle version with outputs and download a copy; interactive `/kaggle/working` is not permanent. Do not publish data or adapters without checking permission.

```bash
python -m training.lora merge --model /path/to/original-hf-small \
  --run /path/to/pilot-01 --output /path/to/NEW-merged-hf --device cpu
python scripts/convert/convert_ct2.py --help
```

Merge into a new snapshot, convert to CT2, and compare WER/parity using the same audio and decode settings before deployment.
