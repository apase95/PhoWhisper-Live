# Local Live development

From the repository root, install `pip install -e '.[live,dev]'`, then run `python -m phowhisper.streaming_server --local`. The service binds to `127.0.0.1:8765`; `GET /ready` becomes available after warm-up. It uses the existing local CT2 artifact; override its directory with `PHOWHISPER_CT2_MODEL_PATH` if needed. Defaults: CPU INT8, Vietnamese transcription, beam 1. Do not proxy or expose this local-mode service to a network. This is not Cognito or pilot authentication.

The local server admits two sockets, queues up to four final jobs plus one pending partial per admitted connection, and serializes CT2 calls off the event loop. On socket end it drops queued work. A native decode already running cannot be interrupted; if it stalls, drain times out and the worker must be restarted locally. Segment maximum is 20 seconds (hard split with no overlap), pre-roll 256 ms, silence 640 ms, draft cadence 768 ms of voiced frames. These are engineering defaults, not pilot measurements. See the [wire contract](../protocol/README.md).

## Microphone UI

With Node.js ≥20.9, run `npm --prefix protocol ci`, `npm --prefix web ci`, then `npm --prefix web run dev`. Open `http://localhost:3000` in desktop Chrome and grant microphone access. Click **Start**, speak Vietnamese, pause for a final, then click **Stop** and wait for **Completed**. Controls and messages are English; transcript content stays Vietnamese. `npm --prefix web run build` writes the static export to `web/out/`; serve it on port 3000 for the default Origin. This app does not proxy the WebSocket. `NEXT_PUBLIC_LIVE_WS` is a build-time endpoint override, not a credential.

## Replay

Use the same CT2 directory, decode flags and `PHOWHISPER_DEVICE`/`PHOWHISPER_COMPUTE_TYPE` as the server. From the repository root:

```sh
export PYTHONPATH=src:.
DIGEST=$(python benchmarks/live_replay.py --digest)
python benchmarks/live_replay.py --artifact-sha256 "$DIGEST" \
  --manifest /local/approved.json --output /local/replay.json --concurrency 2
```

The manifest is `{"samples":[{"id":"opaque-1","audio":"clip.wav","reference":"…","speech_onset_s":0.3,"speech_end_s":2.8}]}`. Offsets are optional labels. The replay JSON distinguishes missing events from missing annotations, retains server error codes, and reports Stop-to-completed separately. No speech-onset or speech-end latency is estimated when offsets are absent. This is replay-client receive latency, **not** Chrome display latency. Boundary counts flag insertions/deletions near joins, not proven segmentation errors. Use `--server-pid` on Linux for sampled peak RSS; queue peak is since service start, so restart the local server for a clean benchmark. Keep the manifest, reference text, audio and detailed reports private. See [beta gates](https://github.com/apase95/PhoWhisper-Live/issues/9) and issue #10 for approval before reporting quality.

## Local container (Linux)

This image is separate from Lambda. It does not contain model weights or configure any AWS resources. Mount the approved local model read-only, verify the digest, and use Linux host networking so the service can still enforce loopback. Stop the native service first if port 8765 is busy.

```sh
docker build -f deploy/Dockerfile.live -t phowhisper-live:local .
MODEL_DIR=$(realpath models/official/ct2-preparation-20261116/ct2-small-fp32)
export PHOWHISPER_CT2_MODEL_PATH="$MODEL_DIR"
DIGEST=$(PYTHONPATH=src:. python benchmarks/live_replay.py --digest)
docker run --rm --init --name phowhisper-live-local --network host \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,src=$MODEL_DIR,dst=/model,readonly" \
  -e PHOWHISPER_LIVE_ARTIFACT_SHA256="$DIGEST" phowhisper-live:local
```

Verify `/ready` with `curl --fail http://127.0.0.1:8765/ready`, then run replay or the browser smoke. Stop with `docker stop phowhisper-live-local`; restart by rerunning the command. Do not publish ports or place a public reverse proxy in front of this local image. Cloud authentication, deployment, production drain, load and cost evidence remain out of scope for the local checkpoint; [ticket #7](https://github.com/apase95/PhoWhisper-Live/issues/7) stays open.
For automated desktop Chrome E2E with an approved local WAV, start the server and static app, then run from the repo root:

```sh
npm --prefix web run test:e2e -- /private/chrome-mic.wav 87.5 /private/live-e2e
```

Use PCM WAV with enough leading and trailing silence and set the second argument to the number of PCM seconds to send before pressing Stop (less than the fake microphone file length). Set `CHROME_BIN` if needed. The script saves four screenshots and browser-clock timings. The first-partial timer starts at the first outbound PCM, **not** annotated speech onset. Screenshots can contain private text; never commit or attach unredacted images to a public PR.

For the automated container integrity, readiness, Origin rejection, WebSocket completion before and after restart, and clean-stop smoke (port 8765 must be free), run `sh deploy/smoke-live-container.sh "$MODEL_DIR" "$DIGEST"` from the repository root after building the image.

## GitHub checks

`Live CI` runs the pinned Linux Python 3.12 dependencies from `requirements/live-ci.lock` and Node 24 with `npm ci` in both JavaScript packages. It checks shared protocol fixtures, mocked socket/worker/replay behavior, frontend tests and the typed static export. It uses neither model artifacts nor AWS credentials. Run the same commands from the repository root; see `.github/workflows/live-ci.yml`. An actual Chrome/CT2 or AWS pilot result must be recorded separately.
