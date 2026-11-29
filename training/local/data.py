"""Explicit, nonoverlapping local manifests and lazy audio features."""

import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_manifest(path):
    path = Path(path).resolve()
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Manifest must be a nonempty JSON array")
    ids, paths, hashes = set(), set(), set()
    result = []
    for row in rows:
        if not isinstance(row, dict) or not all(
            isinstance(row.get(key), str) and row[key].strip()
            for key in ("id", "audio_path", "reference")
        ):
            raise ValueError("Each row requires nonempty id, audio_path, reference")
        audio = (path.parent / row["audio_path"]).resolve()
        if not audio.is_file():
            raise ValueError(f"Audio file missing: {audio}")
        checksum = digest(audio)
        if row.get("sha256") is not None and row["sha256"] != checksum:
            raise ValueError(f"Audio checksum mismatch: {audio}")
        if row["id"] in ids or str(audio) in paths or checksum in hashes:
            raise ValueError("Duplicate manifest identity/audio")
        ids.add(row["id"])
        paths.add(str(audio))
        hashes.add(checksum)
        result.append(dict(row, audio_path=str(audio), sha256=checksum))
    return result


def assert_disjoint(left, right):
    for key in ("id", "audio_path", "sha256"):
        if {r[key] for r in left} & {r[key] for r in right}:
            raise ValueError(f"Split overlap detected by {key}")


def load_splits(train, validation):
    left, right = load_manifest(train), load_manifest(validation)
    assert_disjoint(left, right)
    return left, right


class AudioDataset:
    def __init__(self, rows, processor):
        self.rows, self.processor = rows, processor

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        import numpy as np
        import soundfile as sf

        row = self.rows[index]
        audio, rate = sf.read(row["audio_path"], dtype="float32")
        if (
            rate != 16000
            or audio.ndim != 1
            or not 0 < len(audio) <= 480000
            or not np.isfinite(audio).all()
        ):
            raise ValueError(
                "Audio must be finite mono 16 kHz, duration >0 and <=30 seconds"
            )
        features = self.processor.feature_extractor(
            audio, sampling_rate=rate
        ).input_features[0]
        labels = self.processor.tokenizer(row["reference"]).input_ids
        if len(labels) > 448:
            raise ValueError("Transcript exceeds small decoder context")
        return dict(input_features=features, labels=labels)


class Collator:
    def __init__(self, processor, start):
        self.processor, self.start = processor, start

    def __call__(self, rows):
        batch = self.processor.feature_extractor.pad(
            [dict(input_features=r["input_features"]) for r in rows],
            return_tensors="pt",
        )
        labels = self.processor.tokenizer.pad(
            [dict(input_ids=r["labels"]) for r in rows], return_tensors="pt"
        )
        values = labels["input_ids"].masked_fill(labels.attention_mask.ne(1), -100)
        if (values[:, 0] == self.start).all().item():
            values = values[:, 1:]
        batch["labels"] = values
        return batch
