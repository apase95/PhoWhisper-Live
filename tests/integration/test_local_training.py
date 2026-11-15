"""Mock external Transformers/Torch services, exercise production orchestration."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from training.local import train, evaluate


def setup_run(tmp_path):
    paths = []
    for split in ("train", "dev", "test"):
        audio = tmp_path / f"{split}.wav"
        audio.write_bytes(split.encode())
        path = tmp_path / f"{split}.json"
        path.write_text(
            json.dumps([dict(id=split, audio_path=str(audio), reference="xin")])
        )
        paths.append(path)
    model = tmp_path / "snapshot"
    model.mkdir()
    args = train.parser().parse_args(
        [
            "--model",
            str(model),
            "--train",
            str(paths[0]),
            "--validation",
            str(paths[1]),
            "--output",
            str(tmp_path / "out"),
        ]
    )
    return args, paths


def test_train_resume_and_validation_selection(tmp_path, monkeypatch):
    args, paths = setup_run(tmp_path)
    hf, torch = Mock(), Mock()
    hf.TrainerCallback = type("TrainerCallback", (), {})
    hf.WhisperConfig.from_pretrained.return_value = SimpleNamespace(
        d_model=768, encoder_layers=12, decoder_layers=12
    )
    trainer = hf.Seq2SeqTrainer.return_value
    trainer.state = SimpleNamespace(
        best_model_checkpoint="checkpoint-1",
        best_metric=0.1,
        global_step=1,
        epoch=1,
        is_world_process_zero=True,
    )
    trainer.save_model.side_effect = (
        lambda path: __import__("pathlib").Path(path).mkdir(exist_ok=True)
    )
    monkeypatch.setattr(train, "dependencies", lambda: (torch, hf))
    train.run(args)
    options = hf.Seq2SeqTrainingArguments.call_args.kwargs
    assert options["metric_for_best_model"] == "eval_loss"
    assert options["load_best_model_at_end"] is True
    wiring = hf.Seq2SeqTrainer.call_args.kwargs
    assert wiring["eval_dataset"].rows[0]["id"] == "dev"
    assert "test" not in json.loads((args.output / "run.json").read_text())
    hf.WhisperForConditionalGeneration.from_pretrained.assert_called_with(
        str(args.model), local_files_only=True
    )
    checkpoint = args.output / "checkpoint-1"
    checkpoint.mkdir()
    (checkpoint / "trainer_state.json").write_text("{}")
    args.resume = checkpoint
    train.run(args)
    trainer.train.assert_called_with(resume_from_checkpoint=str(checkpoint))
    paths[0].write_text("[]")
    with pytest.raises(ValueError):
        train.run(args)


def test_final_test_overlap_rejected_before_model_load(tmp_path, monkeypatch):
    args, paths = setup_run(tmp_path)
    args.output.mkdir()
    left, right = train.load_splits(paths[0], paths[1])
    (args.output / "run.json").write_text(
        json.dumps(dict(train=left, validation=right))
    )
    (args.output / "selection.json").write_text("{}")
    external = Mock(side_effect=AssertionError("must not load"))
    monkeypatch.setattr(evaluate, "dependencies", external)
    with pytest.raises(ValueError, match="overlap"):
        evaluate.run(
            SimpleNamespace(
                run=args.output,
                test=paths[0],
                output=tmp_path / "report.json",
                device="cpu",
            )
        )
    external.assert_not_called()


def test_final_test_happy_path(tmp_path, monkeypatch):
    import sys

    args, paths = setup_run(tmp_path)
    args.output.mkdir()
    left, right = train.load_splits(paths[0], paths[1])
    (args.output / "run.json").write_text(
        json.dumps(dict(train=left, validation=right, seed=42))
    )
    selection = dict(artifact=str(args.model), validation_loss=0.1)
    selected = args.output / "selection.json"
    selected.write_text(json.dumps(selection))
    torch, hf, model, processor = Mock(), Mock(), Mock(), Mock()
    from unittest.mock import MagicMock

    torch.no_grad.return_value = MagicMock()
    processor.batch_decode.return_value = ["xin"]
    monkeypatch.setattr(evaluate, "dependencies", lambda: (torch, hf))
    monkeypatch.setattr(evaluate, "load_model", lambda *a: (model, processor))
    monkeypatch.setattr(
        evaluate, "AudioDataset", lambda *a: [dict(input_features=[[0]])]
    )
    monkeypatch.setitem(
        sys.modules, "jiwer", SimpleNamespace(wer=lambda *a: 0.0, cer=lambda *a: 0.0)
    )
    before = selected.read_bytes()
    report = evaluate.run(
        SimpleNamespace(
            run=args.output,
            test=paths[2],
            output=tmp_path / "report.json",
            device="cpu",
        )
    )
    assert report["wer"] == report["cer"] == 0
    assert report["predictions"][0]["id"] == "test"
    assert selected.read_bytes() == before
