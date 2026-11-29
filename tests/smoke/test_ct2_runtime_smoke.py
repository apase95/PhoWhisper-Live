"""CT2-only routing and text-only chunk timing, without loading weights."""

from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

from phowhisper import longform, pipeline


def raw_segment(text="xin chào", start=0, end=19.76):
    return SimpleNamespace(
        text=text, start=start, end=end, avg_logprob=-0.2, no_speech_prob=0.1
    )


class CT2RuntimeSmoke(unittest.TestCase):
    def test_text_only_decode_uses_audio_interval_not_generated_timestamps(self):
        backend = object.__new__(longform.FasterWhisperBackend)
        backend.model = Mock()
        backend.model.transcribe.return_value = (iter([raw_segment()]), None)
        # Reproduces 03: model end=19.76, actual chunk duration=8.944.
        audio = np.zeros(143104, np.float32)
        result = backend.decode(audio)
        self.assertEqual(result[0].text, "xin chào")
        self.assertEqual((result[0].start, result[0].end), (0, 8.944))
        self.assertEqual(result[0].timestamp_source, "chunk")
        options = backend.model.transcribe.call_args.kwargs
        self.assertTrue(options["without_timestamps"])
        self.assertFalse(options["vad_filter"])
        self.assertEqual(options["temperature"], [0.0, 0.2, 0.4, 0.6, 0.8, 1.0])

    def test_empty_decode_stays_empty(self):
        backend = object.__new__(longform.FasterWhisperBackend)
        backend.model = Mock()
        backend.model.transcribe.return_value = (iter([]), None)
        self.assertEqual(backend.decode(np.zeros(16000, np.float32)), [])

    def test_native_and_native_retry_fail_before_any_model_load(self):
        with self.assertRaisesRegex(ValueError, "Native.*disabled"):
            longform.transcribe_longform(np.zeros(16000), backend="native")
        with self.assertRaisesRegex(ValueError, "Native.*disabled"):
            longform.transcribe_longform(
                np.zeros(16000), config=longform.LongFormConfig(rescore_hard=True)
            )
        with patch.object(pipeline, "get_model") as loader:
            with self.assertRaisesRegex(ValueError, "Native.*disabled"):
                pipeline.transcribe("unused.wav", rescore=True)
            loader.assert_not_called()

    def test_public_api_consumes_ct2_generator(self):
        model = Mock()
        model.transcribe.return_value = (iter([raw_segment(" xin chào ")]), None)
        with patch.object(pipeline, "get_model", return_value=model):
            self.assertEqual(pipeline.transcribe(np.zeros(16000)), "xin chào")
        options = model.transcribe.call_args.kwargs
        self.assertTrue(options["without_timestamps"])
        self.assertFalse(options["condition_on_previous_text"])
        self.assertNotIn("fp16", options)

    def test_ct2_worker_cache_uses_path_device_precision_key(self):
        loader = Mock()
        pipeline.get_backend.cache_clear()
        with patch.object(longform, "FasterWhisperBackend", loader):
            a = pipeline.get_backend("local-model", "cuda", "float16")
            b = pipeline.get_backend("local-model", "cuda", "float16")
            self.assertIs(a, b)
            loader.assert_called_once()
            pipeline.get_backend("local-model", "cpu", "int8")
            self.assertEqual(loader.call_count, 2)
        pipeline.get_backend.cache_clear()

    def test_offsets_preserve_chunk_source_and_vad_coverage(self):
        backend = Mock()
        backend.decode.return_value = [
            longform.Segment(0, 2.4, "xin chào", timestamp_source="chunk")
        ]
        result = longform.run_longform(
            np.zeros(5 * 16000, np.float32),
            backend,
            [(1, 3)],
            longform.LongFormConfig(full_audio=False),
        )
        self.assertAlmostEqual(result.segments[0].start, 0.8)
        self.assertAlmostEqual(result.segments[0].end, 3.2)
        self.assertEqual(result.segments[0].timestamp_source, "chunk")
        self.assertEqual(result.speech_regions, [(1, 3)])
        for start, end in result.speech_regions:
            self.assertTrue(any(c.start <= start < end <= c.end for c in result.chunks))

    def test_invalid_raw_timing_still_rejected_in_orchestrator(self):
        backend = Mock()
        backend.decode.return_value = [longform.Segment(0, 19.76, "bad")]
        with self.assertRaisesRegex(ValueError, "timestamp"):
            longform.run_longform(
                np.zeros(5 * 16000), backend, [(1, 3)], longform.LongFormConfig()
            )


if __name__ == "__main__":
    unittest.main()
