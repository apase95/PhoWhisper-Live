"""Offline decoder-only Whisper-small LoRA training, evaluation and merge."""

import argparse
import hashlib
import json
import math
import os
from importlib.metadata import version
from pathlib import Path

from training.local.data import AudioDataset, Collator, digest, load_manifest
from training.local.train import dependencies, load_model, positive

TARGETS = r"model\.decoder\.layers\.\d+\.(self_attn|encoder_attn)\.(q_proj|v_proj)"


def write_json(path, value):
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def snapshot_hash(path):
    """Content identity, not a cloud-machine-specific absolute path."""
    files = sorted(
        p for p in Path(path).rglob("*") if p.is_file() and ".cache" not in p.parts
    )
    if not files:
        raise ValueError("Empty base snapshot")
    return hashlib.sha256(
        json.dumps([(str(p.relative_to(path)), digest(p)) for p in files]).encode()
    ).hexdigest()


def identities(rows):
    return [{k: v for k, v in row.items() if k != "audio_path"} for row in rows]


def check_speakers(*splits):
    for rows in splits:
        if any(
            not isinstance(r.get("speaker_id"), str) or not r["speaker_id"].strip()
            for r in rows
        ):
            raise ValueError("Every pilot row requires speaker_id for leakage checks")
    for i, left in enumerate(splits):
        for right in splits[i + 1 :]:
            for key in ("id", "sha256", "audio_path"):
                if {r[key] for r in left if r.get(key)} & {
                    r[key] for r in right if r.get(key)
                }:
                    raise ValueError(f"Split overlap detected by {key}")
            if {r["speaker_id"] for r in left} & {r["speaker_id"] for r in right}:
                raise ValueError("Split overlap detected by speaker_id")
            for key in ("session_id",):
                if {r[key] for r in left if r.get(key)} & {
                    r[key] for r in right if r.get(key)
                }:
                    raise ValueError(f"Split overlap detected by {key}")


class FeatureCache:
    """One NPZ per utterance: bounded RAM, no pickle, atomic cache writes."""

    def __init__(self, rows, processor, directory):
        self.dataset = AudioDataset(rows, processor)
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        # Includes processor/tokenizer settings and versions, not just audio bytes.
        import transformers

        signature = dict(
            feature=processor.feature_extractor.to_dict(),
            vocab=processor.tokenizer.get_vocab(),
            special=processor.tokenizer.special_tokens_map,
            prefix=processor.tokenizer.prefix_tokens,
            transformers=transformers.__version__,
            numpy=__import__("numpy").__version__,
            soundfile=__import__("soundfile").__version__,
        )
        self.signature = hashlib.sha256(
            json.dumps(signature, sort_keys=True).encode()
        ).hexdigest()

    def __len__(self):
        return len(self.dataset)

    def __getitem__(self, index):
        import numpy as np

        row = self.dataset.rows[index]
        key = hashlib.sha256(
            json.dumps(
                [row["sha256"], row["reference"], self.signature], sort_keys=True
            ).encode()
        ).hexdigest()
        path = self.directory / f"{key}.npz"
        if not path.exists():
            item = self.dataset[index]
            temporary = path.with_suffix(f".{os.getpid()}.tmp")
            try:
                with temporary.open("wb") as handle:
                    np.savez(
                        handle,
                        input_features=item["input_features"],
                        labels=item["labels"],
                    )
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
        with np.load(path, allow_pickle=False) as item:
            return dict(
                input_features=item["input_features"], labels=item["labels"].tolist()
            )

    def prepare(self):
        for index in range(len(self)):
            self[index]
        return self


def attach_lora(model):
    from peft import LoraConfig, get_peft_model

    # Generic PEFT wrapper: the text Seq2Seq wrapper forwards input_ids to Whisper.
    model.config.apply_spec_augment = False
    model = get_peft_model(
        model,
        LoraConfig(
            r=4,
            lora_alpha=8,
            lora_dropout=0.05,
            bias="none",
            target_modules=TARGETS,
        ),
    )
    names = [name for name, p in model.named_parameters() if p.requires_grad]
    if not names or any(".decoder." not in n or "lora_" not in n for n in names):
        raise ValueError("Unexpected trainable parameters")
    return model


def metrics(processor):
    def compute(prediction):
        import numpy as np
        from jiwer import cer, wer

        labels = np.where(
            prediction.label_ids == -100,
            processor.tokenizer.pad_token_id,
            prediction.label_ids,
        )
        references = processor.batch_decode(labels, skip_special_tokens=True)
        hypotheses = processor.batch_decode(
            prediction.predictions, skip_special_tokens=True
        )
        return dict(wer=wer(references, hypotheses), cer=cer(references, hypotheses))

    return compute


def train(args):
    for manifest in (args.train, args.validation):
        if (manifest.parent / "INCOMPLETE.json").exists():
            raise ValueError(
                "Pilot export is incomplete; do not train from partial data"
            )
    train_rows, dev = load_manifest(args.train), load_manifest(args.validation)
    check_speakers(train_rows, dev)
    output, source = args.output.resolve(), args.model.resolve()
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Output must be separate from base model")
    torch, hf = dependencies()
    if int(os.environ.get("WORLD_SIZE", "1")) != 1:
        raise ValueError("Distributed training is not supported by this pilot")
    if args.device == "cuda" and torch.cuda.device_count() > 1:
        raise ValueError("Use CUDA_VISIBLE_DEVICES=0: this pilot uses one GPU")
    hf.set_seed(args.seed)
    torch.use_deterministic_algorithms(True)
    provenance = dict(
        schema_version=1,
        base_sha256=snapshot_hash(source),
        train=identities(train_rows),
        validation=identities(dev),
        options={
            k: getattr(args, k)
            for k in (
                "seed",
                "epochs",
                "batch",
                "accumulation",
                "learning_rate",
                "device",
            )
        },
        lora=dict(targets=TARGETS, rank=4, alpha=8, dropout=0.05),
        normalization="raw text; jiwer default transforms",
        selection="dev WER",
        versions={
            name: version(name)
            for name in (
                "torch",
                "transformers",
                "peft",
                "accelerate",
                "numpy",
                "soundfile",
                "jiwer",
            )
        },
    )
    if args.resume:
        checkpoint = args.resume.resolve()
        if (
            checkpoint.parent != output
            or not (checkpoint / "trainer_state.json").is_file()
        ):
            raise ValueError(
                "Resume requires a checkpoint in --output (copy the whole run when relocating)"
            )
        if json.loads((output / "run.json").read_text()) != provenance:
            raise ValueError(
                "Resume provenance differs (data/base/options/versions must match)"
            )
    elif output.exists() and any(output.iterdir()):
        raise ValueError("Output is not empty; use --resume or a new directory")
    model, processor = load_model(source, args.device, (torch, hf))
    model = attach_lora(model)
    model.print_trainable_parameters()
    cache = args.cache.resolve()
    if (
        cache == output
        or output in cache.parents
        or cache == source
        or source in cache.parents
    ):
        raise ValueError(
            "Keep feature cache outside the run and base model directories"
        )
    datasets = [
        FeatureCache(rows, processor, cache).prepare() for rows in (train_rows, dev)
    ]
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "run.json", provenance)
    options = hf.Seq2SeqTrainingArguments(
        output_dir=str(output),
        use_cpu=args.device == "cpu",
        seed=args.seed,
        data_seed=args.seed,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.accumulation,
        learning_rate=args.learning_rate,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="wer",
        greater_is_better=False,
        save_total_limit=2,
        predict_with_generate=True,
        generation_max_length=448,
        generation_num_beams=1,
        report_to=[],
        dataloader_num_workers=0,
        remove_unused_columns=False,
        label_names=["labels"],
        fp16=args.device == "cuda",
        bf16=False,
    )

    class Relocate(hf.TrainerCallback):
        def on_train_begin(self, args, state, control, **kwargs):
            if state.best_model_checkpoint:
                best = output / Path(state.best_model_checkpoint).name
                if not best.is_dir():
                    raise ValueError(
                        "Missing best checkpoint; copy the entire run before resume"
                    )
                state.best_model_checkpoint = str(best)

    trainer = hf.Seq2SeqTrainer(
        model=model,
        args=options,
        train_dataset=datasets[0],
        eval_dataset=datasets[1],
        data_collator=Collator(processor, model.config.decoder_start_token_id),
        processing_class=processor,
        compute_metrics=metrics(processor),
        callbacks=[Relocate()],
    )
    if not args.resume:
        # LoRA B starts at zero, so this is the unmodified base with identical decoding.
        write_json(output / "baseline-dev.json", trainer.evaluate())
    trainer.train(
        resume_from_checkpoint=str(args.resume.resolve()) if args.resume else None
    )
    best = output / "best"
    trainer.save_model(str(best))
    processor.save_pretrained(str(best))
    write_json(
        output / "selection.json",
        dict(
            checkpoint=Path(trainer.state.best_model_checkpoint).name,
            dev_wer=trainer.state.best_metric,
            artifact="best",
        ),
    )
    return trainer


def smoke(args):
    """One real batch, including an AMP optimizer update, without saving weights."""
    torch, hf = dependencies()
    hf.set_seed(42)
    model, processor = load_model(args.model, args.device, (torch, hf))
    model = attach_lora(model)
    data = AudioDataset(load_manifest(args.train), processor)
    batch = Collator(processor, model.config.decoder_start_token_id)(
        [data[i] for i in range(min(args.batch, len(data)))]
    )
    batch = {k: value.to(args.device) for k, value in batch.items()}
    parameters = [p for p in model.parameters() if p.requires_grad]
    before = [p.detach().clone() for p in parameters]
    optimizer = torch.optim.AdamW(parameters, lr=1e-4)
    cuda = args.device == "cuda"
    if cuda:
        torch.cuda.reset_peak_memory_stats()
    scaler = torch.amp.GradScaler("cuda", enabled=cuda, init_scale=1024)
    model.train()
    with torch.autocast(device_type=args.device, dtype=torch.float16, enabled=cuda):
        loss = model(**batch).loss
    if not torch.isfinite(loss):
        raise ValueError("Smoke loss is not finite")
    scaler.scale(loss).backward()
    scaler.unscale_(optimizer)
    if any(p.grad is None or not torch.isfinite(p.grad).all() for p in parameters):
        raise ValueError("Smoke adapter gradients missing or nonfinite")
    if any(p.grad is not None for p in model.parameters() if not p.requires_grad):
        raise ValueError("Frozen base unexpectedly has gradients")
    torch.nn.utils.clip_grad_norm_(parameters, 1.0)
    scaler.step(optimizer)
    scaler.update()
    if not any(not torch.equal(old, new) for old, new in zip(before, parameters)):
        raise ValueError("Smoke optimizer did not update the adapter")
    print(
        json.dumps(
            dict(
                loss=loss.detach().item(),
                batch=len(batch["labels"]),
                trainable_parameters=sum(p.numel() for p in parameters),
                peak_cuda_bytes=torch.cuda.max_memory_allocated() if cuda else None,
            )
        )
    )


def selected_model(args):
    torch, hf = dependencies()
    provenance = json.loads((args.run / "run.json").read_text())
    if snapshot_hash(args.model.resolve()) != provenance["base_sha256"]:
        raise ValueError("Base snapshot differs from training")
    model, processor = load_model(args.model, args.device, (torch, hf))
    if not getattr(args, "baseline", False):
        from peft import PeftModel

        selection = json.loads((args.run / "selection.json").read_text())
        model = PeftModel.from_pretrained(
            model, str(args.run / selection["artifact"]), is_trainable=False
        )
    return model, processor, provenance, torch


def evaluate(args):
    if args.output.exists():
        raise ValueError("Evaluation output already exists")
    # Require a completed selection even for the paired baseline test.
    json.loads((args.run / "selection.json").read_text())
    model, processor, provenance, torch = selected_model(args)
    rows = load_manifest(args.test)
    check_speakers(provenance["train"], provenance["validation"], rows)
    model.eval()
    hypotheses = []
    data = FeatureCache(rows, processor, args.cache)
    with torch.inference_mode():
        for index in range(len(data)):
            features = (
                torch.as_tensor(data[index]["input_features"])
                .unsqueeze(0)
                .to(args.device)
            )
            tokens = model.generate(
                features,
                language="vi",
                task="transcribe",
                do_sample=False,
                num_beams=1,
                max_length=448,
            )
            hypotheses.extend(processor.batch_decode(tokens, skip_special_tokens=True))
    from jiwer import cer, wer

    references = [row["reference"] for row in rows]
    report = dict(
        baseline=args.baseline,
        test=identities(rows),
        normalization=provenance["normalization"],
        wer=wer(references, hypotheses),
        cer=cer(references, hypotheses),
        predictions=[
            dict(id=r["id"], reference=r["reference"], hypothesis=h)
            for r, h in zip(rows, hypotheses)
        ],
    )
    write_json(args.output, report)
    return report


def merge(args):
    if args.output.exists():
        raise ValueError("Merged output must be a new directory")
    source, run, output = (
        args.model.resolve(),
        args.run.resolve(),
        args.output.resolve(),
    )
    if (
        output in source.parents
        or source in output.parents
        or output in run.parents
        or run in output.parents
    ):
        raise ValueError("Merged output must be separate from source and run")
    model, processor, provenance, _ = selected_model(args)
    model = model.merge_and_unload()
    model.save_pretrained(args.output, safe_serialization=True)
    processor.save_pretrained(args.output)
    write_json(args.output / "lora-provenance.json", provenance)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    t = commands.add_parser("train")
    for name in ("train", "validation", "output", "cache"):
        t.add_argument(f"--{name}", type=Path, required=True)
    t.add_argument("--resume", type=Path)
    t.add_argument("--epochs", type=positive, default=5)
    t.add_argument("--batch", type=positive, default=4)
    t.add_argument("--accumulation", type=positive, default=2)
    t.add_argument("--seed", type=int, default=42)
    t.add_argument("--learning-rate", type=float, default=1e-4)
    t.set_defaults(action=train)
    e = commands.add_parser("evaluate")
    for name in ("test", "cache", "output"):
        e.add_argument(f"--{name}", type=Path, required=True)
    e.add_argument("--baseline", action="store_true")
    e.set_defaults(action=evaluate)
    m = commands.add_parser("merge")
    m.add_argument("--output", type=Path, required=True)
    m.set_defaults(action=merge)
    s = commands.add_parser("smoke")
    s.add_argument("--train", type=Path, required=True)
    s.add_argument("--batch", type=positive, default=4)
    s.set_defaults(action=smoke)
    for command in (t, e, m, s):
        command.add_argument("--model", type=Path, required=True)
        command.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
        if command in (e, m):
            command.add_argument("--run", type=Path, required=True)
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if hasattr(args, "learning_rate") and (
        not math.isfinite(args.learning_rate) or args.learning_rate <= 0
    ):
        p.error("--learning-rate must be finite and positive")
    try:
        args.action(args)
    except (ValueError, OSError, ImportError) as exc:
        p.exit(2, f"LoRA failed: {exc}\n")


if __name__ == "__main__":
    main()
