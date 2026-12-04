"""Real-time loopback replay; reports contain metrics, not speech or transcripts."""

import argparse
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
from time import monotonic
from urllib.request import urlopen

from faster_whisper.audio import decode_audio
import jiwer
import numpy as np
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from phowhisper.live_artifact import digest
from phowhisper.pipeline import model_path, runtime_options, transcribe
from phowhisper.text.transcript import normalize_for_scoring as norm
from protocol import SETTINGS, valid

ORIGIN = "http://127.0.0.1:3000"


def as_pcm16(wave):
    return np.round(np.clip(wave, -1, 32767 / 32768) * 32768).astype("<i2").tobytes()


async def replay(row, wave, url):
    pcm = as_pcm16(wave)
    finals, revisions = [], Counter()
    first = last_final = stop_sent = stop_to_completed = None
    completed = False
    failure = None
    close_code = None
    try:
        async with connect(url, origin=ORIGIN, open_timeout=5, close_timeout=1) as ws:
            await ws.send(
                json.dumps(
                    dict(
                        v=1,
                        type="start",
                        audio_format=dict(
                            encoding="pcm_s16le", sample_rate=16000, channels=1
                        ),
                    )
                )
            )
            ready = json.loads(await asyncio.wait_for(ws.recv(), 6))
            if not valid("await_ready", "server", ready):
                raise ValueError("invalid ready event")
            if ready["type"] == "error":
                failure = ready["code"]
                raise ValueError("ready rejected")
            start = monotonic()

            async def send():
                nonlocal stop_sent
                for offset in range(0, len(pcm), 3200):
                    await asyncio.sleep(
                        max(
                            0,
                            start + min(offset + 3200, len(pcm)) / 32000 - monotonic(),
                        )
                    )
                    await ws.send(pcm[offset : offset + 3200])
                stop_sent = monotonic()
                await ws.send('{"v":1,"type":"stop"}')

            async def receive():
                nonlocal first, last_final, completed, failure, stop_to_completed
                async for raw in ws:
                    msg = json.loads(raw)
                    kind = msg.get("type")
                    if not valid(
                        "draining" if kind == "completed" else "streaming",
                        "server",
                        msg,
                    ):
                        raise ValueError("invalid server event")
                    if kind == "partial":
                        revisions[msg["segment_id"]] += 1
                        if first is None:
                            first = monotonic() - start
                    elif kind == "final":
                        finals.append(msg["text"])
                        last_final = monotonic() - start
                    elif kind == "error":
                        failure = msg["code"]
                        return
                    elif kind == "completed":
                        completed = msg["session_id"] == ready["session_id"]
                        if completed:
                            if stop_sent is None:
                                failure = "completed_before_stop"
                            else:
                                stop_to_completed = monotonic() - stop_sent
                        return

            tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
            try:
                async with asyncio.timeout(len(wave) / 16000 + 15):
                    done, _ = await asyncio.wait(
                        tasks, return_when=asyncio.FIRST_COMPLETED
                    )
                    for task in done:
                        task.result()
                    if tasks[0] in done:
                        await tasks[1]
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except ConnectionClosed as exc:
        close_code = exc.rcvd.code if exc.rcvd is not None else 1006
        failure = failure or type(exc).__name__
    except Exception as exc:
        failure = failure or type(exc).__name__
    onset = row.get("speech_onset_s")
    end = row.get("speech_end_s")
    return finals, dict(
        completed=completed,
        error=failure or (None if completed else "missing_completion"),
        close_code=close_code,
        first_partial_from_onset_s=first - onset
        if first is not None and onset is not None
        else None,
        last_final_from_speech_end_s=last_final - end
        if last_final is not None and end is not None
        else None,
        first_partial_received=first is not None,
        final_received=last_final is not None,
        speech_onset_annotated=onset is not None,
        speech_end_annotated=end is not None,
        stop_to_completed_s=stop_to_completed,
        draft_updates=sum(revisions.values()),
        draft_revisions=sum(max(0, n - 1) for n in revisions.values()),
        segments=len(finals),
    )


def errors(ref, segments):
    words = [norm(text).split() for text in segments]
    hyp = " ".join(" ".join(part) for part in words)
    alignment = jiwer.process_words(ref, hyp)
    boundaries = np.cumsum([len(part) for part in words])[:-1]
    # Flag insertions/deletions intersecting a ±2 output-token boundary window.
    boundary = Counter()
    for chunk in alignment.alignments[0]:
        if chunk.type in ("insert", "delete") and any(
            chunk.hyp_start_idx - 2 <= pos <= chunk.hyp_end_idx + 2
            for pos in boundaries
        ):
            boundary[chunk.type] += max(
                chunk.hyp_end_idx - chunk.hyp_start_idx,
                chunk.ref_end_idx - chunk.ref_start_idx,
            )
    return hyp, dict(
        boundary_insertions=boundary["insert"],
        boundary_deletions=boundary["delete"],
        numeric_mismatch=re.findall(r"\d+(?:[.,:/-]\d+)*", ref)
        != re.findall(r"\d+(?:[.,:/-]\d+)*", hyp),
    )


def cpu_name():
    try:
        return next(
            line.split(":", 1)[1].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        )
    except (OSError, StopIteration):
        return platform.processor() or None


def rss(pid):
    if pid:
        try:
            return next(
                int(line.split()[1])
                for line in Path(f"/proc/{pid}/status").read_text().splitlines()
                if line.startswith("VmRSS:")
            )
        except (OSError, StopIteration):
            pass
    return None


async def main_async(args):
    manifest = json.loads(args.manifest.read_text())
    digest_value = digest(model_path())
    if digest_value != args.artifact_sha256:
        raise SystemExit("CT2 artifact digest mismatch")
    health_url = "http://" + args.url.split("/")[2] + "/ready"
    with urlopen(health_url, timeout=2) as response:
        identity = json.load(response)
    if identity.get("artifact_sha256") != digest_value or identity.get(
        "device"
    ) != list(runtime_options()):
        raise SystemExit("Server and offline CT2 artifact/runtime settings differ")
    samples = manifest["samples"]
    if not samples or len({r["id"] for r in samples}) != len(samples):
        raise SystemExit("Expected nonempty manifest with unique IDs")
    if args.concurrency < 1:
        raise SystemExit("Concurrency must be positive")
    waves = [
        decode_audio(str(args.manifest.parent / r["audio"]), sampling_rate=16000)
        for r in samples
    ]
    semaphore = asyncio.Semaphore(args.concurrency)
    peak = []

    async def poll():
        while True:
            value = rss(args.server_pid)
            if value is not None:
                peak.append(value)
            await asyncio.sleep(0.2)

    async def run(row, wave):
        async with semaphore:
            return await replay(row, wave, args.url)

    watcher = asyncio.create_task(poll())
    try:
        live = await asyncio.gather(
            *(run(r, w) for r, w in zip(samples, waves, strict=True))
        )
    finally:
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)
    refs, offline, online, details = [], [], [], []
    for row, wave, (segments, stats) in zip(samples, waves, live, strict=True):
        ref = norm(row["reference"])
        refs.append(ref)
        try:
            pcm_wave = (
                np.frombuffer(as_pcm16(wave), dtype="<i2").astype(np.float32) / 32768
            )
            offline.append(norm(transcribe(pcm_wave)))
        except Exception as exc:
            offline.append("")
            stats["offline_error"] = type(exc).__name__
        hyp, boundary = errors(ref, segments)
        online.append(hyp)
        details.append(dict(id=row["id"], **stats, **boundary))

    def score(hyps):
        return dict(wer=jiwer.wer(refs, hyps), cer=jiwer.cer(refs, hyps))

    def percentiles(key):
        values = [d[key] for d in details if d[key] is not None]
        return dict(
            n=len(values),
            missing=len(details) - len(values),
            p50=float(np.percentile(values, 50)) if values else None,
            p95=float(np.percentile(values, 95)) if values else None,
        )

    try:
        with urlopen(health_url, timeout=2) as response:
            queue_peak = json.load(response)["queue_peak"]
    except (OSError, ValueError, KeyError):
        queue_peak = None
    result = dict(
        artifact_sha256=digest_value,
        manifest_sha256=sha256(args.manifest.read_bytes()).hexdigest(),
        device=runtime_options(),
        hardware={"arch": platform.machine(), "cpu": cpu_name()},
        settings={
            "profile": "live-beta-v1",
            "language": "vi",
            "task": "transcribe",
            "beam_size": 1,
            "sample_rate": 16000,
            "max_frame_bytes": SETTINGS["max_frame_bytes"],
        },
        concurrency=args.concurrency,
        offline=score(offline),
        live=score(online),
        failed=sum(bool(d["error"] or d.get("offline_error")) for d in details),
        events=dict(
            missing_partial=sum(not row["first_partial_received"] for row in details),
            missing_final=sum(not row["final_received"] for row in details),
            missing_onset_annotation=sum(
                not row["speech_onset_annotated"] for row in details
            ),
            missing_end_annotation=sum(
                not row["speech_end_annotated"] for row in details
            ),
        ),
        stop_to_completed=percentiles("stop_to_completed_s"),
        first_partial=percentiles("first_partial_from_onset_s"),
        final=percentiles("last_final_from_speech_end_s"),
        process_peak_rss_kib=max(peak, default=None),
        server_lifetime_queue_peak=queue_peak,
        recordings=details,
    )
    with args.output.open("x") as file:
        json.dump(result, file, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "recordings"}, indent=2))
    return int(bool(result["failed"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--digest", action="store_true")
    parser.add_argument("--artifact-sha256")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--url", default="ws://127.0.0.1:8765/ws/live")
    parser.add_argument("--server-pid", type=int)
    args = parser.parse_args()
    if args.digest:
        print(digest(model_path()))
        return
    if not args.artifact_sha256 or not args.manifest or not args.output:
        parser.error("Provide --artifact-sha256, --manifest and --output")
    raise SystemExit(asyncio.run(main_async(args)))


if __name__ == "__main__":
    main()
