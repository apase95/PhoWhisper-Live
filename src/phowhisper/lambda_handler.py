"""Function URL boundary: JSON with base64 mono PCM WAV, no remote inputs."""

import base64
import binascii
import io
import json
import os
from pathlib import Path
import tempfile
import wave

MAX_BODY = 5_000_000
MAX_AUDIO = 3_500_000
MAX_SECONDS = 30


def _transcribe(path):
    # Import lazily so malformed requests never initialize the model.
    from phowhisper.pipeline import transcribe
    import numpy as np

    with wave.open(path, "rb") as wav:
        audio = (
            np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype(
                np.float32
            )
            / 32768
        )
    return transcribe(audio, rescore=os.environ.get("PHOWHISPER_RESCORE", "0") == "1")


def handler(event, context):
    headers = {str(k).lower(): v for k, v in (event.get("headers") or {}).items()}
    origin = headers.get("origin")
    allowed = set(
        filter(None, os.environ.get("PHOWHISPER_CORS_ORIGINS", "").split(","))
    )
    cors = {"Content-Type": "application/json", "Vary": "Origin"}
    if origin and origin in allowed and origin != "*":
        cors.update(
            {
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Methods": "POST, OPTIONS",
                "Access-Control-Allow-Headers": "content-type",
            }
        )

    def reply(status, **body):
        return {"statusCode": status, "headers": cors, "body": json.dumps(body)}

    if origin and origin not in allowed:
        return reply(403, error="Origin not allowed")
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    if method == "OPTIONS":
        return reply(204)
    if method != "POST":
        return reply(405, error="Method not allowed")
    body = event.get("body", "")
    if not isinstance(body, str):
        return reply(400, error="Invalid request")
    if len(body.encode("utf-8")) > MAX_BODY:
        return reply(413, error="Payload too large")
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body, validate=True).decode("utf-8")
        request = json.loads(body)
        if not isinstance(request, dict) or set(request) != {"audio"}:
            raise ValueError
        encoded = request["audio"]
        if not isinstance(encoded, str):
            raise ValueError
        audio = base64.b64decode(encoded, validate=True)
        if len(audio) > MAX_AUDIO:
            return reply(413, error="Audio too large")
        with wave.open(io.BytesIO(audio), "rb") as wav:
            frames = wav.getnframes()
            if (
                wav.getnchannels() != 1
                or wav.getsampwidth() != 2
                or wav.getframerate() != 16000
                or frames <= 0
                or frames > MAX_SECONDS * 16000
                or len(wav.readframes(frames)) != frames * 2
            ):
                raise ValueError
    except (
        ValueError,
        TypeError,
        KeyError,
        UnicodeError,
        binascii.Error,
        wave.Error,
        EOFError,
    ):
        return reply(
            400, error="Expected base64 mono 16-bit 16 kHz PCM WAV, at most 30 seconds"
        )
    try:
        with tempfile.TemporaryDirectory(prefix="phowhisper-") as directory:
            path = Path(directory) / "audio.wav"
            path.write_bytes(audio)
            text = _transcribe(str(path))
        return reply(200, text=text)
    except FileNotFoundError:
        return reply(503, error="Model unavailable")
    except Exception:
        return reply(500, error="Transcription failed")
