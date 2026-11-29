"""CT2 retry policy and bounded orchestration without weights or references."""

import unittest
from unittest.mock import Mock

import numpy as np

from phowhisper.longform import LongFormConfig, Segment, run_longform


def seg(text, score=-0.2, seconds=1.0):
    return Segment(0, seconds, text, score, 0.0, "chunk")


class DecodeControlSmoke(unittest.TestCase):
    def test_budget_and_first_pass_are_preserved_and_retry_is_ct2_only(self):
        backend = Mock()
        config = LongFormConfig(decode_control=True, full_audio=False)
        first = "xin chào bạn"
        candidate = "xin chào anh"
        backend.decode.side_effect = [[seg(first)] for _ in range(4)] + [
            [seg(candidate, score=-0.05)]
        ]
        result = run_longform(
            np.zeros(8 * 16000, np.float32),
            backend,
            [(0, 1), (2, 3), (4, 5), (6, 7)],
            config,
        )
        self.assertEqual(result.first_pass_text, " ".join([first] * 4))
        self.assertEqual(len(backend.decode.call_args_list), 5)
        retry = backend.decode.call_args_list[-1]
        self.assertEqual(retry.kwargs["beam_size"], 5)
        self.assertEqual(retry.kwargs["temperature"], 0.0)
        self.assertIsNone(retry.kwargs["previous_text"])
        self.assertEqual(sum(c.retried for c in result.chunks), 1)
        self.assertEqual(
            sum(c.retry_status == "selected_unverified" for c in result.chunks), 1
        )
        self.assertIn(candidate, result.text)
        self.assertEqual(
            sum(c.retry_status == "budget_skipped" for c in result.chunks), 3
        )

    def test_quality_flag_outranks_earlier_short_chunks_and_silence_is_empty(self):
        backend = Mock()
        backend.decode.side_effect = [[seg("bản gốc")]] * 3 + [[], [seg("đã có lời")]]
        result = run_longform(
            np.zeros(8 * 16000, np.float32),
            backend,
            [(0, 1), (2, 3), (4, 5), (6, 7)],
            LongFormConfig(decode_control=True),
        )
        self.assertTrue(result.chunks[3].retried)
        self.assertFalse(any(c.retried for c in result.chunks[:3]))
        silent_backend = Mock()
        silent = run_longform(
            np.zeros(16000),
            silent_backend,
            [],
            LongFormConfig(decode_control=True, full_audio=False),
        )
        self.assertEqual(silent.text, "")
        silent_backend.decode.assert_not_called()

    def test_numeric_change_rejected_even_with_better_score(self):
        backend = Mock()
        backend.decode.side_effect = [
            [seg("giá 20 triệu")],
            [seg("giá 30 triệu", -0.01)],
        ]
        result = run_longform(
            np.zeros(2 * 16000, np.float32),
            backend,
            [(0, 1)],
            LongFormConfig(decode_control=True),
        )
        self.assertEqual(result.text, "giá 20 triệu")
        self.assertEqual(result.chunks[0].retry_status, "rejected")
        self.assertEqual(result.chunks[0].control["decision_reason"], "digits_changed")

    def test_invalid_retry_and_failure_keep_first_pass(self):
        for retry in ([Segment(0, 9, "bad", -0.01)], RuntimeError("private detail")):
            backend = Mock()
            backend.decode.side_effect = [[seg("bản gốc")], retry]
            result = run_longform(
                np.zeros(2 * 16000, np.float32),
                backend,
                [(0, 1)],
                LongFormConfig(decode_control=True),
            )
            self.assertEqual(result.text, "bản gốc")
            self.assertEqual(result.chunks[0].retry_status, "failed")
            self.assertNotIn("private detail", str(result.to_dict()))

    def test_default_is_off_and_controller_disallows_context(self):
        backend = Mock()
        backend.decode.return_value = [seg("bản gốc", -2)]
        result = run_longform(np.zeros(2 * 16000), backend, [(0, 1)], LongFormConfig())
        backend.decode.assert_called_once()
        self.assertFalse(result.chunks[0].retried)
        with self.assertRaises(ValueError):
            LongFormConfig(decode_control=True, use_context=True)
        with self.assertRaises(ValueError):
            LongFormConfig(decode_control=True, beam_size=5)

    def test_empty_first_pass_recovery_and_deletion_guard(self):
        for first, retry, expected in (
            ([], [seg("có tiếng nói")], "có tiếng nói"),
            ([seg("một hai ba bốn")], [seg("một", -0.01)], "một hai ba bốn"),
        ):
            backend = Mock()
            backend.decode.side_effect = [first, retry]
            result = run_longform(
                np.zeros(2 * 16000, np.float32),
                backend,
                [(0, 1)],
                LongFormConfig(decode_control=True),
            )
            self.assertEqual(result.text, expected)


if __name__ == "__main__":
    unittest.main()
