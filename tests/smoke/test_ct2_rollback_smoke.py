"""Rollback contract: CT2 retained; no topic hints or output rewriting."""

import contextlib
import inspect
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from phowhisper import cli, longform, longform_cli, pipeline


class CT2RollbackSmoke(unittest.TestCase):
    def test_topic_api_and_glossary_removed(self):
        self.assertNotIn("topic", inspect.signature(pipeline.transcribe).parameters)
        self.assertNotIn(
            "return_details", inspect.signature(pipeline.transcribe).parameters
        )
        self.assertNotIn("topic", longform.LongFormConfig.__dataclass_fields__)
        self.assertFalse(Path("src/phowhisper/topics.py").exists())
        self.assertFalse(Path("benchmarks/manifests/listening10-topics.json").exists())

    def test_output_is_not_rewritten(self):
        text = "tô lét lô gô phòng rim"
        model = Mock()
        model.transcribe.return_value = (iter([SimpleNamespace(text=text)]), None)
        with patch.object(pipeline, "get_model", return_value=model):
            self.assertEqual(pipeline.transcribe(np.zeros(16000)), text)
        options = model.transcribe.call_args.kwargs
        self.assertNotIn("hotwords", options)
        self.assertTrue(options["without_timestamps"])

    def test_native_stays_disabled(self):
        with self.assertRaisesRegex(ValueError, "Native.*disabled"):
            pipeline.transcribe("unused.wav", rescore=True)
        with self.assertRaisesRegex(ValueError, "Native.*disabled"):
            longform.transcribe_longform(np.zeros(16000), backend="native")

    def test_cli_has_no_topic_flags(self):
        for module in (cli, longform_cli):
            output = io.StringIO()
            with (
                patch.object(sys, "argv", ["phowhisper", "--help"]),
                contextlib.redirect_stdout(output),
            ):
                with self.assertRaises(SystemExit) as result:
                    module.main()
            self.assertEqual(result.exception.code, 0)
            self.assertNotIn("--topic", output.getvalue())
            self.assertNotIn("--no-normalize", output.getvalue())


if __name__ == "__main__":
    unittest.main()
