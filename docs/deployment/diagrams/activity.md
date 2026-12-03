# Processing flow (activity)

**English** · [Tiếng Việt](activity.vi.md)

## Batch upload: handle a job

![Batch job validation, decode, ACK, and retry branches.](../../assets/activity/upload.svg)

- The worker reads the pinned object version and checks real format and size. It decodes to mono at 16 kHz, up to 300 seconds.
- ACK only after saving a terminal state or when the job no longer needs work. Only the current lease holder can write results.
- On a temporary error, do not ACK. Wait for SQS visibility timeout and an expired lease before taking over. See [Lambda–SQS configuration](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html).
- After retries run out, the DLQ handler can mark the matching job/version failed only if it is not already terminal and no valid lease remains.

## Live: handle a session

![Live PCM input, VAD, partial output, and final flush.](../../assets/activity/live.svg)

- Decode work does not block audio input. During a segment flush, keep audio for the next segment in a bounded buffer.
- If the queue or buffer fills, fail clearly instead of silently dropping audio.
- Silence or a window limit closes a segment, not the socket. `stop` or session expiry drains the whole session. Bound drain time and release resources on disconnect.
