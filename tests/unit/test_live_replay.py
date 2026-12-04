import pytest

pytest.importorskip("jiwer")
from benchmarks.live_replay import digest, errors


def test_boundary_and_accent_preservation():
    hypothesis, metrics = errors("xin chào bạn 12", ["xin chào chào", "bạn 21"])
    assert hypothesis == "xin chào chào bạn 21"
    assert metrics == dict(
        boundary_insertions=1, boundary_deletions=0, numeric_mismatch=True
    )


def test_digest_includes_config(tmp_path):
    artifact = tmp_path / "config.json"
    artifact.write_text("{}")
    first = digest(tmp_path)
    artifact.write_text('{"changed": true}')
    assert first != digest(tmp_path)


def test_replay_paces_pcm_and_sends_stop_after_last_frame():
    import asyncio
    import json
    from time import monotonic

    import numpy as np
    from websockets.asyncio.server import serve

    from benchmarks.live_replay import replay

    async def run():
        arrivals = []

        async def socket(ws):
            assert json.loads(await ws.recv())["type"] == "start"
            await ws.send(
                json.dumps(
                    dict(
                        v=1,
                        type="ready",
                        session_id="fixture",
                        max_frame_bytes=6400,
                        max_session_ms=600000,
                    )
                )
            )
            arrivals.append(monotonic())
            assert len(await ws.recv()) == 3200
            arrivals.append(monotonic())
            assert len(await ws.recv()) == 3200
            arrivals.append(monotonic())
            assert json.loads(await ws.recv())["type"] == "stop"
            await ws.send(json.dumps(dict(v=1, type="completed", session_id="fixture")))

        async with serve(socket, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            finals, report = await replay({}, np.zeros(3200), f"ws://127.0.0.1:{port}")
        assert not finals and report["completed"] and not report["error"]
        assert min(b - a for a, b in zip(arrivals, arrivals[1:])) > 0.05

    asyncio.run(run())
