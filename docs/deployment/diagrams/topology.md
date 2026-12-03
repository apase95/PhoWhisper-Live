# System components (topology)

**English** · [Tiếng Việt](topology.vi.md)

## Batch upload: main path

![CloudFront and Cognito serve the browser; uploaded audio goes through S3, SQS, and CT2.](../../assets/topology/upload.svg)

CloudFront reads private S3 through OAC. Cognito provides sign-in; HTTP API checks JWTs. S3 audio is private with versioning and lifecycle rules. Lambda reads the pinned object version. DynamoDB stores quota, job state, and text.

## Batch upload: operations

![Deployment, error handling, and monitoring for batch upload.](../../assets/topology/upload-operations.svg)

S3 sends events from the upload prefix to a queue in the same Region. Limit the queue policy to the source bucket. Pin images by digest and give each Lambda the minimum IAM rights. CloudWatch watches errors and queue age; AWS Budgets sends cost alerts.

## Live: Next.js and TypeScript

![Direct WebSocket path from the browser to FastAPI and PhoWhisper CT2.](../../assets/topology/live.svg)

- Next.js serves the UI and builds the AudioWorklet. It does not proxy or decode audio.
- The browser connects directly to ALB at `live.example.com/ws/live`. FastAPI checks Origin before upgrade and validates the access token in `start`, never in the URL.
- The shared JSON Schema covers control/results. Audio is binary PCM16 LE mono at 16 kHz, not Base64. See [AWS Live](../../assets/deployment/aws-deployment-beta.svg).
