from threading import Event

import pytest
pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("jsonschema")

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from phowhisper.streaming_server import create_app
from protocol import load

FIXTURES = load("live-v1.fixtures.json")
START = FIXTURES[0]["message"]
STOP = {"v": 1, "type": "stop"}
HEADERS = {"origin": "http://localhost:3000"}


def client(decoder=lambda _: "Xin chào", **options):
    return TestClient(
        create_app(
            local=True,
            decoder=decoder,
            vad=lambda: lambda frame: any(frame),
            warmup=False,
            **options,
        ),
        client=("127.0.0.1", 1234),
    )


def connect(c, headers=HEADERS):
    return c.websocket_connect("/ws/live", headers=headers)


def start(w):
    w.send_json(START)
    assert w.receive_json()["type"] == "ready"


def test_full_session_and_stop_without_speech():
    with client() as c, connect(c) as w:
        start(w)
        for _ in range(4):
            w.send_bytes(b"\x00\x10" * 3072)
        assert w.receive_json()["type"] == "partial"
        w.send_bytes(b"\x00\x10" * 17)
        w.send_json(STOP)
        final = w.receive_json()
        assert final["type"] == "final" and final["end_sample"] == 4 * 3072 + 17
        assert w.receive_json()["type"] == "completed"
    with client() as c, connect(c) as w:
        start(w)
        w.send_json(STOP)
        assert w.receive_json()["type"] == "completed"


@pytest.mark.parametrize(
    "case,code",
    [
        ("early", "bad_state"),
        ("big", "too_large"),
        ("repeat", "bad_state"),
        ("format", "bad_message"),
    ],
)
def test_protocol_errors(case, code):
    with client() as c, connect(c) as w:
        if case in ("big", "repeat"):
            start(w)
        if case == "early":
            w.send_bytes(b"00")
        elif case == "big":
            w.send_bytes(bytes(6402))
        elif case == "repeat":
            w.send_json(START)
        else:
            w.send_json(START | {"audio_format": {}})
        assert w.receive_json()["code"] == code


def test_origin_capacity_disconnect_and_slow_worker():
    enter, release = Event(), Event()

    def slow(_):
        enter.set()
        assert release.wait(4)
        return "Xin chào"

    try:
        with client(slow) as c:
            with pytest.raises(WebSocketDisconnect), connect(c, {}):
                pass
            with connect(c) as a:
                start(a)
                a.send_bytes(b"\x00\x10" * 512)
                a.send_json(STOP)
                assert enter.wait(2)
                with connect(c) as b:
                    start(b)
                    with connect(c) as excess:
                        assert excess.receive_json()["code"] == "overloaded"
                    b.send_json(STOP)
                    assert b.receive_json()["type"] == "completed"
            with connect(c) as fresh:
                start(fresh)
                release.set()
    finally:
        release.set()


def test_non_reading_socket_times_out_and_releases_slot():
    import asyncio
    import json

    async def run():
        app = create_app(
            local=True,
            warmup=False,
            vad=lambda: lambda _: False,
            slots=1,
            limits={"send_timeout_ms": 20},
        )
        scope = dict(
            type="websocket",
            path="/ws/live",
            root_path="",
            scheme="ws",
            query_string=b"",
            headers=[(b"origin", b"http://localhost:3000")],
            client=("127.0.0.1", 1234),
            server=("127.0.0.1", 8765),
            asgi={"version": "3.0"},
        )

        def receiver():
            messages = iter(
                [
                    {"type": "websocket.connect"},
                    {"type": "websocket.receive", "text": json.dumps(START)},
                    {"type": "websocket.receive", "text": json.dumps(STOP)},
                ]
            )

            async def receive():
                event = next(messages, None)
                if event is None:
                    await asyncio.Future()
                return event

            return receive

        async def blocked_send(event):
            if (
                event["type"] == "websocket.send"
                and json.loads(event["text"])["type"] != "ready"
            ):
                await asyncio.Future()

        observed = []

        async def healthy_send(event):
            if event["type"] == "websocket.send":
                observed.append(json.loads(event["text"])["type"])

        async with app.router.lifespan_context(app):
            await asyncio.wait_for(app(scope.copy(), receiver(), blocked_send), 1)
            await asyncio.wait_for(app(scope.copy(), receiver(), healthy_send), 1)
        assert observed == ["ready", "completed"]

    asyncio.run(run())


def test_server_age_drains_inflight_pcm():
    import time

    with client(limits={"max_session_ms": 25}) as c, connect(c) as w:
        start(w)
        w.send_bytes(b"\0\x10" * 512)
        deadline = time.monotonic() + 0.05
        while time.monotonic() < deadline:
            w.send_bytes(b"\0\x10" * 64)
            time.sleep(0.002)
        assert w.receive_json()["type"] == "final"
        assert w.receive_json()["type"] == "completed"
