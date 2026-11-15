# CPU Lambda Function URL deployment

No AWS resources are created by this repository. Use Linux amd64 Python 3.12.
The Lambda Python 3.12 image uses Amazon Linux 2023, avoiding the older
Amazon Linux 2 glibc baseline for current binary wheels.
The image uses direct pinned dependencies, not a fully hashed transitive lock;
resolve, audit and retain a platform-specific lock/SBOM and pin the base-image
digest in your release process. CPU capacity and cold start have not been measured.

## Trusted artifacts and image

Convert an operator-approved pinned local HF small snapshot with the converter
(`python scripts/convert/convert_phowhisper.py --help`). Official source revision:
`vinai/PhoWhisper-small@a86b604c346caf7148c37512eafe783a16420adb`.
Preparation/download, if needed, is a separate trusted build-machine operation;
never allow request-time downloads. Retain conversion provenance and review model
licenses. Native checkpoints must be trusted even with weights-only prevalidation.

```sh
mkdir -p deploy/artifacts
cp /trusted/phowhisper-small.pt deploy/artifacts/phowhisper-small.pt
(cd deploy/artifacts && sha256sum phowhisper-small.pt > phowhisper-small.pt.sha256)
docker build --platform linux/amd64 -f deploy/Dockerfile -t phowhisper:release .
```

Compare the checksum with independently approved provenance, not merely a checksum
generated from an unknown file. Build fails if missing, checksum mismatched or not
small architecture. `.dockerignore` explicitly allowlists runtime files and exactly
two model artifacts; no recursive datasets/source copy. The default image omits
GPT-2: leave `PHOWHISPER_RESCORE=0`. Optional GPT-2 requires a reviewed derivative
image adding rescorer/text modules, pinned rescore dependencies and a complete local
snapshot, `PHOWHISPER_GPT2_PATH`, and offline flags; it is not included in this image.

Push to your private ECR repository after AWS authentication, using your account,
region and immutable release tag. Create a Lambda container-image function from
that image digest, architecture x86_64, execution role with only required logging
permissions (no S3 needed here). Set timeout/memory deliberately after private
capacity validation, reserved concurrency to bound cost, and log retention.
Lambda image limit is 10 GB uncompressed; synchronous request/response limit is
6 MB. This handler caps JSON at 5,000,000 UTF-8 bytes, decoded audio at 3,500,000
bytes and duration at 30 seconds. Base64 overhead counts toward limits.

## Access/security

Prefer `AWS_IAM` Function URL auth and SigV4 callers. The static page does not sign
AWS requests: put a real authenticated gateway/backend in front for private browser
use. `NONE` is public and requires explicit resource policy; never treat CORS as
auth. Apply throttling, abuse/cost controls, TLS, privacy notice, retention policy
and access controls before public exposure. Restrict runtime outbound networking
where appropriate. Do not log audio/transcripts/request bodies or embed credentials
in the frontend. No fake password or secret URL protection is supplied.

Set `PHOWHISPER_CORS_ORIGINS=https://your-static-host.example` (comma-separated,
exact origins, no wildcard). Let the handler own CORS; avoid conflicting Function
URL CORS settings. Allowed POST body: `{"audio":"BASE64_PCM_WAV"}`. WAV must be
mono 16-bit PCM at 16 kHz, nonempty, at most 30 seconds. OPTIONS handles preflight.
400 invalid input, 403 origin, 405 method, 413 size, 503 missing model, 500 inference
failure. Generic errors contain no internal exception details. No transcript is
persisted; temporary request files are removed even on inference failure.

Long audio/S3 upload is **not implemented**. A future extension needs authenticated
short-lived presigned uploads, object size/type checks, private buckets, lifecycle
deletion, asynchronous jobs, per-user authorization and bounded segmentation.
Do not increase synchronous limits to simulate that design.
