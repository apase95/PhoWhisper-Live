# PhoWhisper AWS design diagrams

**English** · [Tiếng Việt](README.vi.md)

These are proposed designs. The [current synchronous Lambda](../deployment.md) accepts WAV up to 30 seconds. See the [asset review](audit.md) for sources and checks.

## PhoWhisperLive

![Proposed Live design on AWS](../../assets/deployment/aws-deployment-beta.svg)

| Diagram | What it shows |
| --- | --- |
| [Topology](topology.md#live-nextjs-and-typescript) | Next.js, AudioWorklet, WebSocket, FastAPI, and CT2 |
| [Sequence](sequence.md#live-open-transcribe-and-stop) | Sign-in, PCM input, `partial`/`final`, `stop`/`completed` |
| [Activity](activity.md#live-handle-a-session) | VAD, decode schedule, drain, and overload |
| [Job state](job-state.md#live-session) | Close, failure, and disconnect |

### Pilot setup

- Invite-only, no SSR, no server storage of audio or transcript, and no resume. CloudFront reads a private S3 [Next.js export](https://nextjs.org/docs/app/guides/static-exports) through OAC. Map folder paths to `index.html` and register the right Cognito callback URLs. If SSR is needed later, change the web origin, not the WSS path.
- WSS goes straight from the browser to [ALB](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-listeners.html) and ECS. Next.js, Lambda, and SQS do not carry live audio.
- Use Cognito Authorization Code + PKCE. Check Origin before upgrade; validate the signature, JWKS, `iss`, `exp`, `token_use=access`, and `client_id` in the first `start`. Do not put tokens in URLs or logs. Limit unauthenticated connections and stop accepting audio after token expiry.
- Use ACM in `us-east-1` for CloudFront and in the ALB Region for ALB. Place ALB in two public subnets across AZs and ECS in private subnets. Use `ip` targets and allow backend traffic only from ALB. NAT covers JWKS, ECR, and CloudWatch; plan cost and availability.
- Warm up before `/readyz`. Test CT2 CPU INT8 first; consider ECS on EC2 GPU only if p95 misses the agreed target. A running socket cannot move to another task.
- Set heartbeat, idle timeout, and bounded drain. Track sessions, queue depth, and p95. AWS Budgets alerts are not spending caps; idle ALB, NAT, and tasks still cost money.

## Batch upload design

**On hold; not part of Live MVP.** The [archived AWS view](../../assets/deployment/aws-deployment-upload-beta.svg) covers invite-only async upload, at most five minutes.

- CloudFront + OAC serve the web; use signed S3 POSTs with exact keys, short expiry and a size cap such as 20 MiB. Validate decoded duration (maximum 300 seconds).
- Start tests with CPU INT8 and review RAM, p95, and cost before increasing concurrency. Use bounded SQS retry, DLQ, and quota checks before signing uploads.
- Store owner/state/text in DynamoDB. Use S3 lifecycle for all object versions and TTL for job records; stop serving records at expiry, before TTL cleanup. Do not log audio, signed URLs, or text.
- To stop processing, stop issuing POSTs and disable the SQS event mapping. Already signed forms may still work until expiry.

See the [Live application design](../../architecture/phowhisper-live.md).
