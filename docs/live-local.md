# Local Live development

From the repository root, install `pip install -e '.[live,dev]'`, then run `python -m phowhisper.streaming_server --local`. The service binds to `127.0.0.1:8765`; `GET /ready` becomes available after warm-up. It uses the existing local CT2 artifact; override its directory with `PHOWHISPER_CT2_MODEL_PATH` if needed. Defaults: CPU INT8, Vietnamese transcription, beam 1. Do not proxy or expose this local-mode service to a network. This is not Cognito or pilot authentication.

The local server admits two sockets, queues up to four final jobs plus one pending partial per admitted connection, and serializes CT2 calls off the event loop. On socket end it drops queued work. A native decode already running cannot be interrupted; if it stalls, drain times out and the worker must be restarted locally. Segment maximum is 20 seconds (hard split with no overlap), pre-roll 256 ms, silence 640 ms, draft cadence 768 ms of voiced frames. These are engineering defaults, not pilot measurements. See the [wire contract](../protocol/README.md).

## Microphone UI

With Node.js ≥20.9, run `npm --prefix protocol ci`, `npm --prefix web ci`, then `npm --prefix web run dev`. Open `http://localhost:3000` in desktop Chrome and grant microphone access. Click **Start**, speak Vietnamese, pause for a final, then click **Stop** and wait for **Completed**. Controls and messages are English; transcript content stays Vietnamese. `npm --prefix web run build` writes the static export to `web/out/`; serve it on port 3000 for the default Origin. This app does not proxy the WebSocket. `NEXT_PUBLIC_LIVE_WS` is a build-time endpoint override, not a credential.

For automated desktop Chrome E2E with an approved local WAV, start the server and static app, then run from the repo root:

```sh
npm --prefix web run test:e2e -- /private/chrome-mic.wav 87.5 /private/live-e2e
```

Use PCM WAV with enough leading and trailing silence and set the second argument to the number of PCM seconds to send before pressing Stop (less than the fake microphone file length). Set `CHROME_BIN` if needed. The script saves four screenshots and browser-clock timings. The first-partial timer starts at the first outbound PCM, **not** annotated speech onset. Screenshots can contain private text; never commit or attach unredacted images to a public PR.
