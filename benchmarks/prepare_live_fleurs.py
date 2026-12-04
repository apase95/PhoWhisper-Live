"""Select long FLEURS clips and build a paced Chrome fixture; artifacts stay local."""

import argparse
import hashlib
import json
from pathlib import Path
import wave

from faster_whisper.audio import decode_audio

from benchmarks.live_replay import as_pcm16


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=3, choices=range(2, 7))
    args = parser.parse_args()
    src = args.source.resolve()
    rows = json.loads(src.read_text())
    usable = sorted(
        (r for r in rows if r["source"] == "google/fleurs" and r["reference"].strip()),
        key=lambda r: (-r["duration"], r["audio_path"]),
    )
    if len(usable) < args.count:
        parser.error("Not enough FLEURS recordings with reference text")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    samples, provenance = [], []
    pcm = bytes(2 * 32000)
    for i, row in enumerate(usable[: args.count], 1):
        audio = src.parent / row["audio_path"]
        if hashlib.sha256(audio.read_bytes()).hexdigest() != row["sha256"]:
            raise SystemExit(f"Source digest mismatch for selected clip {i}")
        payload = as_pcm16(decode_audio(str(audio), sampling_rate=16000))
        samples.append(
            dict(id=f"fleurs-{i}", audio=str(audio), reference=row["reference"])
        )
        provenance.append(
            dict(
                id=f"fleurs-{i}",
                seconds=len(payload) / 32000,
                sha256=row["sha256"],
                revision=row["source_revision"],
                split=row["original_split"],
                license=row["license"],
                transcript_audit=row["transcript_audit"],
            )
        )
        pcm += payload + bytes(32000 * 2)
    with wave.open(str(args.output / "joined-mic.wav"), "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        file.writeframes(pcm)
    (args.output / "manifest.json").write_text(
        json.dumps(dict(samples=samples), ensure_ascii=False, indent=2)
    )
    (args.output / "provenance.json").write_text(
        json.dumps(
            dict(
                source="google/fleurs",
                joined_seconds=len(pcm) / 32000,
                stop_at_pcm_seconds=len(pcm) / 32000 - 0.4,
                clips=provenance,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
