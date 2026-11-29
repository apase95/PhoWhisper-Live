"""No model/network: validate benchmark metrics and frozen manifest failure."""

import json
import tempfile
from pathlib import Path
import unittest

from benchmarks.ct2_vietmed import load_rows, sha, summarize

try:
    from faster_whisper.audio import decode_audio
except ModuleNotFoundError:
    decode_audio = None


class BenchmarkSmoke(unittest.TestCase):
    def test_corpus_counts_and_latency(self):
        result = summarize(
            [
                {
                    "id": "a",
                    "reference": "Xin chào!",
                    "hypothesis": "xin chào",
                    "duration": 2,
                    "seconds": 0.1,
                },
                {
                    "id": "b",
                    "reference": "một hai",
                    "hypothesis": "một",
                    "duration": 3,
                    "seconds": 0.2,
                },
            ]
        )
        self.assertEqual(result["wer"], 0.25)
        self.assertEqual(result["word_sdi"], [0, 1, 0])
        self.assertEqual(result["exact_matches"], 1)
        self.assertAlmostEqual(result["rtf"], 0.06)
        self.assertEqual(result["p95_nearest_rank_seconds"], 0.2)
        with self.assertRaises(ValueError):
            summarize([])

    def test_float_wav_manifests_and_hash_validation(self):
        import numpy as np
        import soundfile as sf

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            index = 0
            for split, count in (("train", 70), ("dev", 15), ("test", 15)):
                rows = []
                for i in range(count):
                    path = root / f"{split}-{i}.wav"
                    sf.write(
                        path,
                        np.full(800, index / 1000, np.float32),
                        16000,
                        subtype="FLOAT",
                    )
                    rows.append(
                        {
                            "id": f"{split}-{i}",
                            "split": split,
                            "audio_path": str(path),
                            "reference": "xin chào",
                            "sha256": sha(path),
                            "actual_duration": 0.05,
                        }
                    )
                    index += 1
                (root / f"{split}.json").write_text(json.dumps(rows))
            self.assertEqual(len(load_rows(root)), 100)
            (root / "test-0.wav").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                load_rows(root)

    @unittest.skipIf(
        decode_audio is None, "optional faster-whisper runtime not installed"
    )
    def test_pyav_file_decode_api_compatibility(self):
        import numpy as np
        import soundfile as sf

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "float.wav"
            sf.write(path, np.full(1600, 0.1, np.float32), 16000, subtype="FLOAT")
            audio = decode_audio(str(path), sampling_rate=16000)
            self.assertEqual(audio.shape, (1600,))
            self.assertAlmostEqual(float(audio.mean()), 0.1, places=4)

    def test_incomplete_frozen_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "train.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "70/15/15"):
                load_rows(directory)


if __name__ == "__main__":
    unittest.main()
