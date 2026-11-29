from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import numpy as np

from phowhisper import pipeline, rescorer


@pytest.mark.parametrize("enabled", [False, True])
def test_fast_context_is_opt_in(enabled):
    model = Mock(device="cpu")
    model.transcribe.return_value = (iter([SimpleNamespace(text=" xin chào ")]), None)
    with patch.object(pipeline, "get_model", return_value=model):
        kwargs = {"condition_on_previous_text": True} if enabled else {}
        assert pipeline.transcribe(np.zeros(16000), **kwargs) == "xin chào"
    assert model.transcribe.call_args.kwargs["condition_on_previous_text"] is enabled


def test_previous_prompt_tail_budget_and_empty_input():
    model = SimpleNamespace(
        is_multilingual=True, num_languages=99, dims=SimpleNamespace(n_text_ctx=448)
    )
    tokenizer = Mock()
    tokenizer.encode.return_value = list(range(500))
    with patch.object(
        rescorer.whisper.tokenizer, "get_tokenizer", return_value=tokenizer
    ):
        assert rescorer.previous_prompt(" previous ", model) == list(range(277, 500))
        tokenizer.encode.assert_called_once_with(" previous")
        assert rescorer.previous_prompt("  ", model) is None
        assert rescorer.previous_prompt(None, model) is None


@pytest.mark.parametrize("enabled", [False, True])
def test_native_rescore_disabled_even_with_context(enabled):
    with pytest.raises(ValueError, match="Native.*disabled"):
        pipeline.transcribe(
            "audio.wav",
            rescore=True,
            previous_text="previous",
            condition_on_previous_text=enabled,
        )
