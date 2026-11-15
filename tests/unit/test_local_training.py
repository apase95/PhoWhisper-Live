import json
import sys
from types import SimpleNamespace

import pytest

from training.local.data import load_manifest, load_splits
from training.local.train import dependencies


def test_offline_deterministic_dependency_setup(monkeypatch):
    torch, hf = SimpleNamespace(), SimpleNamespace()
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "transformers", hf)
    monkeypatch.delenv("CUBLAS_WORKSPACE_CONFIG", raising=False)
    monkeypatch.setenv("HF_HUB_OFFLINE", "0")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "0")
    assert dependencies() == (torch, hf)
    import os

    assert os.environ["CUBLAS_WORKSPACE_CONFIG"] == ":4096:8"
    assert os.environ["HF_HUB_OFFLINE"] == "1"
    assert os.environ["TRANSFORMERS_OFFLINE"] == "1"
    monkeypatch.setenv("CUBLAS_WORKSPACE_CONFIG", ":16:8")
    dependencies()
    assert os.environ["CUBLAS_WORKSPACE_CONFIG"] == ":16:8"


def manifest(tmp_path, name, identity):
    audio = tmp_path / f"{identity}.wav"
    audio.write_bytes(identity.encode())
    path = tmp_path / f"{name}.json"
    path.write_text(
        json.dumps([dict(id=identity, audio_path=str(audio), reference="xin")])
    )
    return path


def test_explicit_splits(tmp_path):
    train = manifest(tmp_path, "train", "a")
    dev = manifest(tmp_path, "dev", "b")
    assert len(load_splits(train, dev)[0]) == 1


def test_overlap_rejected(tmp_path):
    train = manifest(tmp_path, "train", "a")
    dev = manifest(tmp_path, "dev", "a")
    with pytest.raises(ValueError, match="overlap"):
        load_splits(train, dev)


def test_empty_rejected(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("[]")
    with pytest.raises(ValueError, match="nonempty"):
        load_manifest(path)
