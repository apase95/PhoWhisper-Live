# Job and session lifecycle

**English** · [Tiếng Việt](job-state.vi.md)

## Batch upload job

![The job moves from pending to processing, then done or failed, and later expires.](../../assets/job-state/upload.svg)

| State | Meaning |
| --- | --- |
| `pending` | Quota reserved; waiting for file or queue delivery. |
| `processing` | Worker holds a lease and pins the object version. An old lease cannot overwrite a new result. |
| `done` / `failed` | Transcript or error saved. A DLQ handler can fail a pending job that never got a lease. |
| `expired` | API stops returning the job as soon as its deadline passes. TTL cleans up later. Upload, processing, and result retention deadlines are separate. |

## Live session

![The WebSocket session can end cleanly, fail, or lose its connection.](../../assets/job-state/live.svg)

[Open the standalone English HTML](../../assets/job-state/websocket-session.html).

- `completed` means the server sent the end event. It does not mean that any transcript was stored.
- Audio and state live in task RAM. There is no DynamoDB, SQS retry, or resume for a lost socket. Start a new session; the UI may keep finals it received.
- Segments move from `open` to `flushing` to `finalized` inside `streaming`. `partial` updates a draft. `final` locks the segment, not the whole session. Release the slot on close and ignore late worker results.
- See the [Vietnamese page](job-state.vi.md) for the original Mermaid source.
