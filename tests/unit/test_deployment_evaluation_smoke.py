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
    from phowhisper import longform, pipeline

    path = tmp_path / "ct2-small"
    monkeypatch.setenv("PHOWHISPER_CT2_MODEL_PATH", str(path))
    monkeypatch.delenv("PHOWHISPER_DEVICE", raising=False)
    monkeypatch.delenv("PHOWHISPER_COMPUTE_TYPE", raising=False)
    calls = []
    model = object()

    def load(path, device, compute_type):
        calls.append((path, device, compute_type))
        return SimpleNamespace(model=model)

    monkeypatch.setattr(longform, "FasterWhisperBackend", load)
    pipeline.get_backend.cache_clear()
    try:
        assert pipeline.get_model() is model
        assert pipeline.get_model() is model
        assert calls == [(str(path.resolve()), "cpu", "int8")]
    finally:
        pipeline.get_backend.cache_clear()
