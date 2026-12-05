"""Loopback-only Live service. Does not change the upload application."""

import argparse
import asyncio
from contextlib import asynccontextmanager
import ipaddress
import json
from time import monotonic
from uuid import uuid4

import numpy as np
from fastapi import FastAPI, WebSocket
from starlette.websockets import WebSocketDisconnect

from phowhisper.live_artifact import digest
from phowhisper.live_session import Session, Silero
from phowhisper.live_worker import Overloaded, Results, Worker, decode
from phowhisper.pipeline import model_path, runtime_options, transcribe
from protocol import SETTINGS, VALIDATOR, allows, valid_pcm


class ProtocolError(Exception):
    pass


def loopback(host):
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def create_app(
    *,
    local=False,
    origins=("http://localhost:3000", "http://127.0.0.1:3000"),
    decoder=decode,
    vad=Silero,
    slots=2,
    warmup=True,
    limits=None,
):
    cfg = SETTINGS | (limits or {})
    worker = Worker(decoder)
    active = 0
    identity = {}

    @asynccontextmanager
    async def lifespan(app):
        if warmup:
            identity.update(
                artifact_sha256=await asyncio.to_thread(digest, model_path()),
                device=runtime_options(),
            )
            await asyncio.to_thread(transcribe, np.zeros(16000, dtype=np.float32))
            await asyncio.to_thread(vad)
        worker.start()
        yield
        await worker.close()

    app = FastAPI(lifespan=lifespan)

    @app.get("/ready")
    async def ready():
        return {"ready": True, "queue_peak": worker.peak, **identity}

    def sec(key):
        return cfg[key] / 1000

    @app.websocket("/ws/live")
    async def stream(ws: WebSocket):
        nonlocal active
        if (
            not local
            or not ws.client
            or not loopback(ws.client.host)
            or ws.headers.get("origin") not in origins
            or ws.url.query
        ):
            await ws.close(code=4403)
            return
        await ws.accept()

        async def send(message):
            await asyncio.wait_for(
                ws.send_json({"v": 1, **message}), sec("send_timeout_ms")
            )

        async def error(code):
            try:
                await send({"type": "error", "code": code})
                await asyncio.wait_for(
                    ws.close(cfg["close_codes"][code]), sec("send_timeout_ms")
                )
            except (TimeoutError, OSError, RuntimeError):
                pass

        if active >= slots:
            await error("overloaded")
            return
        active += 1
        result = Results(worker)
        core = None
        tasks = set()
        session_id = uuid4().hex

        def parse(event, state):
            if event["type"] == "websocket.disconnect":
                raise WebSocketDisconnect(event.get("code", 1006))
            text = event.get("text")
            if text is None:
                raise ProtocolError("bad_state")
            if len(text.encode()) > cfg["max_message_bytes"]:
                raise ProtocolError("too_large")
            try:
                msg = json.loads(text)
            except ValueError:
                raise ProtocolError("bad_message") from None
            if not VALIDATOR.is_valid(msg):
                raise ProtocolError("bad_message")
            if not allows(state, "client", msg["type"]):
                raise ProtocolError("bad_state")
            return msg

        def task(coro):
            item = asyncio.create_task(coro)
            tasks.add(item)
            return item

        try:
            msg = parse(
                await asyncio.wait_for(ws.receive(), sec("start_timeout_ms")),
                "await_start",
            )
            if "access_token" in msg:
                raise ProtocolError("unauthorized")
            core = Session(vad())
            await send(
                dict(
                    type="ready",
                    session_id=session_id,
                    max_frame_bytes=cfg["max_frame_bytes"],
                    max_session_ms=cfg["max_session_ms"],
                )
            )
            deadline = monotonic() + sec("max_session_ms")
            idle = monotonic() + sec("idle_timeout_ms")
            draining = False
            auto_drain = False

            def drain():
                nonlocal draining, deadline
                for window in core.stop():
                    result.submit(window)
                result.drain()
                draining = True
                deadline = monotonic() + sec("drain_timeout_ms")

            incoming = task(ws.receive())
            outgoing = task(result.queue.get())
            failed = task(result.failed.wait())
            while True:
                until = deadline if draining else min(idle, deadline)
                if monotonic() >= until:
                    if draining:
                        raise ProtocolError("timeout")
                    auto_drain = True
                    drain()
                    continue
                done, _ = await asyncio.wait(
                    {incoming, outgoing, failed},
                    timeout=max(0, until - monotonic()),
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if failed in done:
                    raise ProtocolError(result.error_code)
                if incoming in done:
                    tasks.discard(incoming)
                    event = incoming.result()
                    if event["type"] == "websocket.disconnect":
                        return
                    pcm = event.get("bytes")
                    if auto_drain:
                        # Input already in flight after server expiry cannot cancel the flush.
                        pass
                    elif draining:
                        raise ProtocolError("bad_state")
                    elif pcm is not None:
                        if len(pcm) > cfg["max_frame_bytes"]:
                            raise ProtocolError("too_large")
                        if not valid_pcm("streaming", len(pcm)):
                            raise ProtocolError("bad_message")
                        for window in core.feed(pcm):
                            result.submit(window)
                        idle = monotonic() + sec("idle_timeout_ms")
                    else:
                        parse(event, "streaming")
                        drain()
                    incoming = task(ws.receive())
                if outgoing in done:
                    tasks.discard(outgoing)
                    event = outgoing.result()
                    if event["type"] == "completed":
                        await send({**event, "session_id": session_id})
                        await asyncio.wait_for(ws.close(1000), sec("send_timeout_ms"))
                        return
                    if not draining or event["type"] != "partial":
                        await send(event)
                    outgoing = task(result.queue.get())
        except ProtocolError as exc:
            await error(str(exc))
        except Overloaded:
            await error("overloaded")
        except TimeoutError:
            await error("timeout")
        except (WebSocketDisconnect, OSError):
            pass
        finally:
            result.close()
            if core is not None:
                core.close()
            for item in tasks:
                item.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            active -= 1

    return app


def main():
    import uvicorn

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", required=True)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--origin", action="append")
    args = parser.parse_args()
    app = create_app(
        local=args.local, **({"origins": args.origin} if args.origin else {})
    )
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=args.port,
        ws="websockets",
        ws_max_size=SETTINGS["max_message_bytes"],
        ws_max_queue=4,
        access_log=False,
        proxy_headers=False,
    )


if __name__ == "__main__":
    main()
