# Message order (sequence)

**English** · [Tiếng Việt](sequence.vi.md)

## Batch upload: create and send a file

![Check access and quota before returning a signed S3 POST.](../../assets/sequence/upload-create.svg)

The browser loads the site and signs in through Cognito. The API checks quota and creates a `pending` job in one DynamoDB transaction. The signed POST expires quickly.

## Batch upload: worker

![The worker acquires a lease, reads the pinned S3 version, saves the result, and then ACKs.](../../assets/sequence/upload-worker.svg)

S3 sends `ObjectCreated`; SQS delivers the job. Use the first accepted object version, not the current object at that key. See [error handling](activity.md).

## Batch upload: get the result

![The browser polls the API, which checks job ownership.](../../assets/sequence/upload-status.svg)

## Live: open, transcribe, and stop

![Start through ALB, then exchange PCM and transcript updates until completed.](../../assets/sequence/live.svg)

- FastAPI rejects a bad Origin before upgrade. Send `start` once and wait for `ready` before sending audio.
- New `flush` work goes ahead of pending `update` work. Do not assume an active CT2 decode can be stopped. Ignore late results when the segment is closed.
- `final` locks one segment. After sending the last PCM frame and `stop`, wait for `completed` before closing the socket. A lost connection can stop delivery; the session does not resume.
