# Deploy the CPU Lambda Function URL

**English** · [Tiếng Việt](deployment.vi.md)

## Scope

This is the current **synchronous** WAV prototype. The repo does not create AWS resources. No CPU load or cold-start results are available. [Live and async upload](diagrams/README.md) are separate designs, not deployed features.

## Build the image

Use Linux `amd64`, Python 3.12, and Amazon Linux 2023. Use an approved local CT2 artifact from `vinai/PhoWhisper-small@a86b604c346caf7148c37512eafe783a16420adb`. Verify hashes independently, keep conversion records, and check the license. Pin the base image digest and transitive dependencies for a release.

```sh
mkdir -p deploy/artifacts
cp -r /trusted/ct2-small deploy/artifacts/ct2-small
(cd deploy/artifacts/ct2-small && sha256sum model.bin config.json tokenizer.json \
  preprocessor_config.json vocabulary.json conversion.json > ../ct2-small.sha256)
docker build --platform linux/amd64 -f deploy/Dockerfile -t phowhisper:release .
```

The build checks that artifacts exist and match the hashes. The CPU image uses INT8 and has no GPT-2 or native Whisper. Before deploying, test wheel support, memory, quality, and cold starts. Push to private ECR; choose an image digest and Lambda `x86_64`. Give the role the log permissions it needs, not S3 access.

## Request and limits

| Item | Limit |
| --- | --- |
| Input | `{"audio":"BASE64_PCM_WAV"}`; nonempty PCM16 mono WAV at 16 kHz |
| Handler | 5,000,000 UTF-8 bytes of JSON, 3,500,000 audio bytes, at most 30 seconds |
| Lambda | 10 GB uncompressed image; 6 MB synchronous request/response. Base64 adds size. |
| Status | `400` invalid input, `403` Origin, `405` method, `413` too large, `503` model missing, `500` inference error |
| Data | No transcript storage. Temporary files are removed even on error. |

## Protect access

- Prefer `AWS_IAM` with SigV4 clients. The static page cannot sign AWS requests; use an authenticated service in front for private browser access. `NONE` is public and needs a clear resource policy.
- Set `PHOWHISPER_CORS_ORIGINS` to exact origins, separated by commas. Do not use `*`. Let the handler manage `OPTIONS` and CORS. **CORS is not authentication.**
- Set quotas, reserved concurrency, timeout, memory, TLS, and log retention after a test. Do not log audio, text, requests, or credentials.
- Do not raise synchronous limits to copy the long-upload design. It needs private S3, short-lived signatures, validation, ownership checks, and async jobs.
