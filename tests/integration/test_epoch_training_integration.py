"""Local callback persistence, with no model dependencies."""

import json
from types import SimpleNamespace

from training.metadata import EpochMetadataCallback


def test_local_callback(tmp_path):
    args = SimpleNamespace(output_dir=str(tmp_path))
    state = SimpleNamespace(is_world_process_zero=True, global_step=4, epoch=1.0)
    callback = EpochMetadataCallback({"selection": "validation loss only"})
    callback.on_train_begin(args, state, None)
    checkpoint = tmp_path / "checkpoint-4"
    checkpoint.mkdir()
    callback.on_save(args, state, None)
    callback.on_epoch_end(args, state, None)
    callback.on_evaluate(args, state, None, metrics={"eval_loss": 0.2})
    callback.final_model(checkpoint, state)
    data = json.loads((tmp_path / "epochs.json").read_text())
    assert data["epochs"][0]["metrics"] == {"eval_loss": 0.2}
    assert data["epochs"][0]["checkpoint_steps"] == [4]


def test_nonzero_does_not_write(tmp_path):
    callback = EpochMetadataCallback({})
    callback.on_train_begin(
        SimpleNamespace(output_dir=str(tmp_path)),
        SimpleNamespace(is_world_process_zero=False),
        None,
    )
    assert not (tmp_path / "epochs.json").exists()
