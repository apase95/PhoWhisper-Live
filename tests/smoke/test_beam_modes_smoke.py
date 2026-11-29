"""Beam is a per-request decode option, not cached model state."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import numpy as np

from phowhisper.longform import FasterWhisperBackend, LongFormConfig, run_longform


class BeamModesSmoke(unittest.TestCase):
    def test_beam_five_and_one_share_backend_without_leaking_options(self):
        backend = object.__new__(FasterWhisperBackend)
        backend.model = Mock()
        backend.model.transcribe.side_effect = lambda *a, **kw: (
            iter(
                [SimpleNamespace(text="xin chào", avg_logprob=-0.2, no_speech_prob=0)]
            ),
            None,
        )
        audio = np.zeros(4 * 16000, np.float32)
        accurate = run_longform(audio, backend, [(1, 3)], LongFormConfig(beam_size=5))
        fast = run_longform(audio, backend, [(1, 3)], LongFormConfig())
        calls = backend.model.transcribe.call_args_list
        self.assertEqual([c.kwargs["beam_size"] for c in calls], [5, 1])
        for c in calls:
            self.assertTrue(c.kwargs["without_timestamps"])
            self.assertFalse(c.kwargs["condition_on_previous_text"])
            self.assertEqual(c.kwargs["temperature"], [0, 0.2, 0.4, 0.6, 0.8, 1])
            self.assertNotIn("hotwords", c.kwargs)
        self.assertEqual(accurate.text, fast.text)
        self.assertEqual(accurate.chunks, fast.chunks)
        self.assertEqual(accurate.segments[0].timestamp_source, "chunk")

    def test_invalid_beam_rejected_before_model(self):
        for value in (0, -1, True, 2.5, "5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                LongFormConfig(beam_size=value)


if __name__ == "__main__":
    unittest.main()
