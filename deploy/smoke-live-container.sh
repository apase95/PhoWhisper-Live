#!/bin/sh
# Use an unused local port 8765; this script never calls AWS.
set -eu
: "${1:?Usage: sh deploy/smoke-live-container.sh MODEL_DIRECTORY ARTIFACT_SHA256 [IMAGE]}"
: "${2:?Set the pinned artifact SHA-256 digest}"
model=$(realpath "$1")
digest=$2
image=${3:-phowhisper-live:local}
name=phowhisper-live-smoke-$$
trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
mount="type=bind,src=$model,dst=/model,readonly"
if error=$(docker run --rm --network host --mount "$mount" -e PHOWHISPER_LIVE_ARTIFACT_SHA256=wrong "$image" 2>&1); then
    echo 'Wrong digest was unexpectedly accepted' >&2
    exit 1
fi
printf '%s\n' "$error" | grep -F 'CT2 artifact digest mismatch'
docker run -d --init --network host --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
    --cap-drop ALL --security-opt no-new-privileges --name "$name" --mount "$mount" -e PHOWHISPER_LIVE_ARTIFACT_SHA256="$digest" "$image" >/dev/null
ready() {
    for _ in $(seq 1 45); do
        response=$(curl -fsS http://127.0.0.1:8765/ready 2>/dev/null || true)
        if [ "$(docker inspect -f '{{.State.Health.Status}}' "$name")" = healthy ] && printf '%s' "$response" | grep -qF "$digest"; then
            return 0
        fi
        sleep 1
    done
    docker logs "$name" >&2
    return 1
}
socket_smoke() {
    docker exec -i "$name" python - <<'PYTHON'
import asyncio
import json
import os

from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

assert os.geteuid() != 0, "Service must not run as root"

async def main():
    url = "ws://127.0.0.1:8765/ws/live"
    try:
        async with connect(url, origin="http://example.invalid"):
            raise AssertionError("unexpected acceptance of disallowed Origin")
    except InvalidStatus as exc:
        assert exc.response.status_code == 403
    async with connect(url, origin="http://127.0.0.1:3000") as ws:
        await ws.send(json.dumps({"v": 1, "type": "start", "audio_format": {"encoding": "pcm_s16le", "sample_rate": 16000, "channels": 1}}))
        ready = json.loads(await ws.recv())
        assert ready["type"] == "ready"
        await ws.send('{"v":1,"type":"stop"}')
        completed = json.loads(await ws.recv())
        assert completed == {"v": 1, "type": "completed", "session_id": ready["session_id"]}

asyncio.run(asyncio.wait_for(main(), 6))
PYTHON
}
[ "$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/model"}}{{.RW}}{{end}}{{end}}' "$name")" = false ]
ready
socket_smoke
printf '%s\n' 'Container ready with pinned artifact'
docker restart -t 12 "$name" >/dev/null
ready
socket_smoke
printf '%s\n' 'Container healthy after local restart'
docker stop -t 12 "$name" >/dev/null
[ "$(docker inspect -f '{{.State.Running}}' "$name")" = false ]
printf '%s\n' 'Container stopped successfully'
