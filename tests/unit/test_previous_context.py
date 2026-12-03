from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import numpy as np

from phowhisper import pipeline


@pytest.mark.parametrize("enabled", [False, True])
def test_fast_context_is_opt_in(enabled):
    model = Mock(device="cpu")
    model.transcribe.return_value = (iter([SimpleNamespace(text=" xin chào ")]), None)
    with patch.object(pipeline, "get_model", return_value=model):
        kwargs = {"condition_on_previous_text": True} if enabled else {}
        assert pipeline.transcribe(np.zeros(16000), **kwargs) == "xin chào"
    assert model.transcribe.call_args.kwargs["condition_on_previous_text"] is enabled
