import base64
import io
import json
import wave

from phowhisper import lambda_handler as api


def event():
    stream = io.BytesIO()
    with wave.open(stream, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\0\0" * 160)
    return {"body": json.dumps({"audio": base64.b64encode(stream.getvalue()).decode()})}


def test_success_and_cleanup(monkeypatch):
    seen = []

    def transcribe(path):
        from pathlib import Path

        assert Path(path).is_file()
        seen.append(Path(path))
        return "hello"

    monkeypatch.setattr(api, "_transcribe", transcribe)
    result = api.handler(event(), None)
    assert result["statusCode"] == 200
    assert json.loads(result["body"])["text"] == "hello"
    assert not seen[0].exists()


def test_invalid_audio_and_private_failure(monkeypatch):
    request = {"body": json.dumps({"audio": "not base64"})}
    assert api.handler(request, None)["statusCode"] == 400

    def fail(path):
        raise RuntimeError("private checkpoint path")

    monkeypatch.setattr(api, "_transcribe", fail)
    result = api.handler(event(), None)
    assert result["statusCode"] == 500
    assert "private" not in result["body"]


def test_cors_limits_and_methods(monkeypatch):
    monkeypatch.setenv("PHOWHISPER_CORS_ORIGINS", "https://example.com")
    request = event()
    request["headers"] = {"Origin": "https://other.example"}
    assert api.handler(request, None)["statusCode"] == 403
    request["headers"]["Origin"] = "https://example.com"
    result = api.handler(
        {**request, "requestContext": {"http": {"method": "OPTIONS"}}}, None
    )
    assert result["statusCode"] == 204
    assert result["headers"]["Access-Control-Allow-Origin"] == "https://example.com"
    request["body"] = "x" * (api.MAX_BODY + 1)
    assert api.handler(request, None)["statusCode"] == 413


def test_duration_and_truncation(monkeypatch):
    request = event()
    monkeypatch.setattr(api, "MAX_SECONDS", 0)
    assert api.handler(request, None)["statusCode"] == 400

    monkeypatch.setattr(api, "MAX_SECONDS", 30)
    encoded = json.loads(request["body"])["audio"]
    audio = base64.b64decode(encoded)[:-2]
    request["body"] = json.dumps({"audio": base64.b64encode(audio).decode()})
    assert api.handler(request, None)["statusCode"] == 400


def test_body_byte_limit_and_null_headers(monkeypatch):
    monkeypatch.setattr(api, "MAX_BODY", 10)
    assert api.handler({"body": "é" * 6, "headers": None}, None)["statusCode"] == 413
