"""Offline checks for using edited references, not stale download labels."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import soundfile as sf

from benchmarks.listening_pair import freeze_inputs, score_pair


class ListeningPairSmoke(unittest.TestCase):
    def test_edited_reference_is_snapshotted_without_overwriting_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            root.mkdir()
            sf.write(root / "sample.wav", np.zeros(1600, np.float32), 16000)
            original_audio = (root / "sample.wav").read_bytes()
            edited = "Xin chào, đây là bản đã sửa.\n"
            (root / "sample.txt").write_text(edited, encoding="utf-8")
            original_manifest = [
                {
                    "row_index": 1,
                    "audio_filename": "sample.wav",
                    "transcript_filename": "sample.txt",
                    "audio_sha256": hashlib.sha256(original_audio).hexdigest(),
                    "transcript_sha256": hashlib.sha256(
                        b"old machine label"
                    ).hexdigest(),
                    "actual_duration_seconds": 0.1,
                }
            ]
            (root / "manifest.json").write_text(json.dumps(original_manifest))
            manifest = freeze_inputs(root, Path(directory) / "run")
            self.assertEqual(manifest[0]["reference"], edited.strip())
            self.assertTrue(manifest[0]["reference_changed_since_download"])
            self.assertEqual(
                Path(manifest[0]["reference_snapshot"]).read_text(), edited
            )
            self.assertEqual((root / "sample.txt").read_text(), edited)
            self.assertEqual(
                json.loads((root / "manifest.json").read_text()), original_manifest
            )

    def test_audio_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.wav").write_bytes(b"changed")
            (root / "sample.txt").write_text("new reference")
            (root / "manifest.json").write_text(
                json.dumps(
                    [
                        {
                            "row_index": 1,
                            "audio_filename": "sample.wav",
                            "transcript_filename": "sample.txt",
                            "audio_sha256": "0" * 64,
                            "transcript_sha256": "old",
                        }
                    ]
                )
            )
            with self.assertRaisesRegex(ValueError, "Audio changed"):
                freeze_inputs(root, root / "run")

    def test_score_normalization_edit_counts_and_examples(self):
        result = score_pair("Xin chào, bạn!", "xin chào em")
        self.assertAlmostEqual(result["wer"], 1 / 3)
        self.assertEqual(result["word_sdi"], [1, 0, 0])
        self.assertEqual(result["reference_words"], 3)
        self.assertEqual(result["errors"][0]["reference"], "bạn")
        self.assertEqual(result["errors"][0]["hypothesis"], "em")
        self.assertEqual(score_pair("Xin chào!", "xin chào")["wer"], 0)
        with self.assertRaises(ValueError):
            score_pair("...", "text")


if __name__ == "__main__":
    unittest.main()
