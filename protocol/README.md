# Live WebSocket v1

[`live-v1.schema.json`](live-v1.schema.json) defines control messages; [`live-v1.settings.json`](live-v1.settings.json) defines directions, states, and default limits. Both peers require `v: 1`; incompatible changes need a new version. Unknown fields are rejected. Audio is little-endian signed PCM16, mono, 16 kHz, in nonempty even-length binary messages up to 6,400 bytes. Client control messages are capped at 16 KiB.

Example: connect to `/ws/live` → send `start` with `audio_format` → receive `ready` → send PCM → receive `partial` for segment 1 revision 1 → send remaining PCM followed by `stop` → receive `final` for segment 1 revision 2 → receive `completed` → close 1000. A silence-only session can complete without results. During drain no new client messages are allowed: repeated Stop is a protocol error, not a second flush. A client should disable Stop once pressed.

Replace a draft only with a higher revision for the same segment. A final locks that segment; `completed` ends the session. Sample offsets are zero-based, with exclusive end. Server text uses NFC and collapsed whitespace for each entire update; it preserves case, accents, punctuation, and numbers. No resume or per-word timing.

Capacity exhausted: send `error` with `code: overloaded` and close 4429; clients must not assume buffered audio was accepted. Disconnect discards unfinished work; already received finals remain valid. Start deadline is 5 s, active idle deadline 15 s, drain deadline 10 s, maximum session age 10 min. Idle/age ends intake and drains; start/drain/send timeout closes with an error when possible. Local access requires explicit loopback mode and an allowed Origin; pilot access tokens belong only in `start`, never URLs. Token expiry is an authentication failure, not ordinary session age expiry.

Run `pytest tests/unit/test_live_protocol.py` with `.[dev,live]` and `npm --prefix protocol ci && npm --prefix protocol test` for the same fixtures.
