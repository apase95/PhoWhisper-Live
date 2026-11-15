from types import SimpleNamespace
from unittest.mock import Mock, patch
import sys

import pytest
import torch

from phowhisper import rescorer


@pytest.mark.parametrize("model_type", ["gpt2", "roberta"])
def test_local_loader_checks_config_without_network(tmp_path, monkeypatch, model_type):
    transformers = Mock()
    transformers.AutoConfig.from_pretrained.return_value = SimpleNamespace(
        model_type=model_type
    )
    model = (
        transformers.AutoModelForCausalLM.from_pretrained.return_value.to.return_value
    )
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    monkeypatch.setenv("PHOWHISPER_GPT2_PATH", str(tmp_path))
    monkeypatch.setenv("PHOWHISPER_DEVICE", "cpu")
    rescorer.get_lm_model.cache_clear()
    try:
        if model_type == "gpt2":
            assert rescorer.get_lm_model()[0] is model
            transformers.AutoTokenizer.from_pretrained.assert_called_once_with(
                str(tmp_path), local_files_only=True
            )
            transformers.AutoModelForCausalLM.from_pretrained.assert_called_once_with(
                str(tmp_path), local_files_only=True
            )
            model.eval.assert_called_once()
        else:
            with pytest.raises(ValueError, match="GPT-2"):
                rescorer.get_lm_model()
            transformers.AutoModelForCausalLM.from_pretrained.assert_not_called()
        transformers.AutoConfig.from_pretrained.assert_called_once_with(
            str(tmp_path), local_files_only=True
        )
    finally:
        rescorer.get_lm_model.cache_clear()


@pytest.mark.parametrize(
    "mode", ["score", "gate", "fallback", "gap", "empty", "single"]
)
def test_causal_scoring_gate_and_fallback(mode):
    candidates = [
        {"text": " đầu ", "avg_logprob": -0.1},
        {"text": " sau ", "avg_logprob": -0.15 if mode != "gap" else -0.5},
    ]
    if mode == "empty":
        candidates = []
    elif mode == "single":
        candidates = candidates[:1]
    lm = Mock()
    lm.parameters.return_value = iter([torch.zeros(1)])
    lm.side_effect = [
        SimpleNamespace(loss=torch.tensor(5.0)),
        SimpleNamespace(loss=torch.tensor(0.0)),
    ]
    tokenizer = Mock()
    tokenizer.encode.return_value = torch.tensor([[1, 2]])
    with (
        patch.object(rescorer, "extract_standard_mel", return_value=torch.zeros(2, 2)),
        patch.object(rescorer, "NBestDecodingTask") as task,
        patch.object(rescorer, "get_lm_model", return_value=(lm, tokenizer)) as loader,
    ):
        task.return_value.run_nbest.return_value = [candidates]
        if mode == "fallback":
            loader.side_effect = RuntimeError("unavailable")
        result = rescorer.rescore_audio(
            "audio.wav",
            Mock(device="cpu"),
            confidence_threshold=-0.2 if mode == "gate" else None,
        )
    assert result == ("" if mode == "empty" else "sau" if mode == "score" else "đầu")
    if mode in {"gate", "empty", "single"}:
        loader.assert_not_called()
    if mode in {"score", "gap"}:
        assert lm.call_count == 2
        assert torch.equal(lm.call_args.args[0], lm.call_args.kwargs["labels"])
