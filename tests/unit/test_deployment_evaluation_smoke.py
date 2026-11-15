import pytest
import runpy
import sys
from types import SimpleNamespace

from phowhisper.artifacts import SMALL_DIMS, verify_small_dims
from evaluation.quality import evaluate


def test_small_artifact():
    verify_small_dims(SMALL_DIMS)
    with pytest.raises(ValueError):
        verify_small_dims({**SMALL_DIMS, "n_audio_layer": 6})


def test_quality_and_empty_reference():
    assert evaluate([{"reference": "xin chào", "hypothesis": "xin chào"}])["wer"] == 0
    result = evaluate([{"reference": "a b", "hypothesis": "a"}])
    assert result["wer"] == 0.5
    with pytest.raises(ValueError):
        evaluate([{"reference": "", "hypothesis": "insertion"}])


def test_local_model_cache_and_cpu(monkeypatch, tmp_path):
    path = tmp_path / "small.pt"
    path.touch()
    monkeypatch.setenv("PHOWHISPER_MODEL_PATH", str(path))
    monkeypatch.delenv("PHOWHISPER_DEVICE", raising=False)
    calls = []
    model = SimpleNamespace(dims=SimpleNamespace(**SMALL_DIMS))
    monkeypatch.setitem(
        sys.modules, "numpy", SimpleNamespace(ndarray=type("ndarray", (), {}))
    )
    monkeypatch.setitem(
        sys.modules, "torch", SimpleNamespace(load=lambda *a, **k: {"dims": SMALL_DIMS})
    )

    def load(path, device):
        calls.append((path, device))
        return model

    monkeypatch.setitem(sys.modules, "whisper", SimpleNamespace(load_model=load))
    module = runpy.run_path("src/phowhisper/pipeline.py")
    assert module["get_model"]() is model
    assert module["get_model"]() is model
    assert calls == [(str(path), "cpu")]
