"""Offline small-only training; validation loss alone selects the best checkpoint."""

import argparse
import json
import os
from pathlib import Path

from training.local.data import AudioDataset, Collator, digest, load_splits
from training.metadata import EpochMetadataCallback


def dependencies():
    # Must be set before CUDA initializes when deterministic algorithms are enabled.
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import torch
    import transformers

    return torch, transformers


def load_model(path, device, api):
    torch, hf = api
    path = Path(path).resolve()
    if not path.is_dir():
        raise ValueError(
            "Model must be an existing local Hugging Face snapshot directory"
        )
    if device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA requested but unavailable; choose --device cpu")
    config = hf.WhisperConfig.from_pretrained(str(path), local_files_only=True)
    if (config.d_model, config.encoder_layers, config.decoder_layers) != (768, 12, 12):
        raise ValueError("Only Whisper small architecture is supported")
    processor = hf.WhisperProcessor.from_pretrained(
        str(path), local_files_only=True, language="Vietnamese", task="transcribe"
    )
    model = hf.WhisperForConditionalGeneration.from_pretrained(
        str(path), local_files_only=True
    )
    model.generation_config.language = "vi"
    model.generation_config.task = "transcribe"
    model.generation_config.forced_decoder_ids = None
    return model.to(device), processor


def run(args):
    train, dev = load_splits(args.train, args.validation)
    output = args.output.resolve()
    source = args.model.resolve()
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Output must be separate from the source snapshot")
    provenance = dict(
        schema_version=1,
        model=str(source),
        seed=args.seed,
        train_sha256=digest(args.train),
        validation_sha256=digest(args.validation),
        train=train,
        validation=dev,
        selection="validation loss only",
        options=dict(
            batch=args.batch,
            accumulation=args.accumulation,
            learning_rate=args.learning_rate,
            device=args.device,
        ),
    )
    record = output / "run.json"
    if args.resume:
        checkpoint = args.resume.resolve()
        if (
            checkpoint.parent != output
            or not (checkpoint / "trainer_state.json").is_file()
        ):
            raise ValueError(
                "Resume requires a trainer checkpoint in this output directory"
            )
        previous = json.loads(record.read_text())
        if previous != provenance:
            raise ValueError("Resume provenance differs from the original run")
    elif output.exists() and any(output.iterdir()):
        raise ValueError("Output is not empty; use --resume or a new directory")
    torch, hf = dependencies()
    hf.set_seed(args.seed)
    torch.use_deterministic_algorithms(True)
    model, processor = load_model(source, args.device, (torch, hf))
    output.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps(provenance, indent=2), encoding="utf-8")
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
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        save_total_limit=2,
        report_to=[],
        dataloader_num_workers=0,
        remove_unused_columns=False,
        fp16=False,
    )

    class Callback(EpochMetadataCallback, hf.TrainerCallback):
        pass

    callback = Callback(
        dict(
            provenance, resume_from_checkpoint=str(args.resume) if args.resume else None
        )
    )
    trainer = hf.Seq2SeqTrainer(
        model=model,
        args=options,
        train_dataset=AudioDataset(train, processor),
        eval_dataset=AudioDataset(dev, processor),
        data_collator=Collator(processor, model.config.decoder_start_token_id),
        callbacks=[callback],
    )
    trainer.train(
        resume_from_checkpoint=str(args.resume.resolve()) if args.resume else None
    )
    final = output / "best"
    trainer.save_model(str(final))
    processor.save_pretrained(str(final))
    callback.final_model(final, trainer.state)
    if trainer.is_world_process_zero():
        (output / "selection.json").write_text(
            json.dumps(
                dict(
                    checkpoint=trainer.state.best_model_checkpoint,
                    validation_loss=trainer.state.best_metric,
                    artifact=str(final),
                ),
                indent=2,
            )
        )
    return trainer


def positive(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("Must be positive")
    return number


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "train", "validation", "output"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--resume", type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--epochs", type=positive, default=1)
    p.add_argument("--batch", type=positive, default=1)
    p.add_argument("--accumulation", type=positive, default=1)
    p.add_argument("--learning-rate", type=float, default=1e-5)
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if not 0 < args.learning_rate < float("inf"):
        p.error("--learning-rate must be finite and positive")
    try:
        run(args)
    except (ValueError, OSError, ImportError) as exc:
        p.exit(2, f"Training failed: {exc}\n")


if __name__ == "__main__":
    main()
