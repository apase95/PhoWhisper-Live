from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from phowhisper import pipeline, rescorer


@pytest.mark.parametrize("enabled", [False, True])
def test_fast_context_is_opt_in(enabled):
    model = Mock(device="cpu")
    model.transcribe.return_value = {"text": " xin chào "}
    with patch.object(pipeline, "get_model", return_value=model):
        kwargs = {"condition_on_previous_text": True} if enabled else {}
        assert pipeline.transcribe("audio.wav", **kwargs) == "xin chào"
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
def test_rescore_previous_text_only_when_enabled(enabled):
    with (
        patch.object(pipeline, "get_model", return_value=Mock(device="cpu")),
        patch.object(rescorer, "rescore_audio", return_value="result") as score,
    ):
        assert (
            pipeline.transcribe(
                "audio.wav",
                rescore=True,
                previous_text="previous",
                condition_on_previous_text=enabled,
            )
            == "result"
        )
    assert score.call_args.kwargs.get("previous_text") == (
        "previous" if enabled else None
    )
    assert ("previous_text" in score.call_args.kwargs) is enabled
