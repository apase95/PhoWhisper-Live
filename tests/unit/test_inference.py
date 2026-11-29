"""Public CT2 inference contract; native routing is intentionally retired."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from phowhisper import pipeline


class InferenceTests(unittest.TestCase):
    def test_public_style_options_and_generator_consumption(self):
        model = Mock()
        model.transcribe.return_value = (
            iter([SimpleNamespace(text=" xin chào ")]),
            None,
        )
        with patch.object(pipeline, "get_model", return_value=model):
            self.assertEqual(pipeline.transcribe(np.zeros(16000)), "xin chào")
        options = model.transcribe.call_args.kwargs
        self.assertTrue(options["without_timestamps"])
        self.assertFalse(options["vad_filter"])
        self.assertEqual(options["beam_size"], 1)
        self.assertNotIn("fp16", options)

    def test_native_rescore_and_stretch_rejected_before_load(self):
        with patch.object(pipeline, "get_model") as model:
            for kwargs in ({"rescore": True}, {"time_stretch_rate": 0.9}):
                with self.assertRaises(ValueError):
                    pipeline.transcribe("unused.wav", **kwargs)
            model.assert_not_called()

    def test_invalid_waveform_rejected(self):
        for audio in (np.zeros((2, 10)), np.array([np.nan]), np.array([2.0])):
            with self.assertRaises(ValueError):
                pipeline.transcribe(audio)


if __name__ == "__main__":
    unittest.main()
