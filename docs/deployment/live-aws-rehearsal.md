# Live on AWS: foundation and deployment rehearsal

**Region:** Singapore (`ap-southeast-1`). **Scope approved:** local and configuration rehearsal only. No AWS provider calls, real plan, resource creation, invitations, or rollout were performed by this change.

## What Terraform covers

`infra/live/` defines a two-AZ VPC and subnets, immutable ECR, a private/versioned S3 web bucket, CloudFront with OAC, and an admin-invite Cognito user pool with a public Authorization Code client. There is no stage upload to S3; the local UI is not an authenticated pilot client. The foundation does not include a NAT, ALB, Route 53 records, ACM for WSS, ECS runtime, or a cloud model volume. The CLI's local process binds to loopback and is **not** an ECS task entry point. An ALB target does not connect over that task's loopback; simply relaying requests or disabling the Origin ACL would not implement pilot auth.

Run from the project root:

```sh
terraform -chdir=infra/live fmt -check -recursive
terraform -chdir=infra/live init -backend=false -input=false -lockfile=readonly
terraform -chdir=infra/live validate
terraform -chdir=infra/live test
```

The mock-provider plan asserts HTTPS, bucket privacy, immutable images, invite-only sign-in and subnet constraints without AWS credentials. It cannot prove that AWS will accept the real plan or that auth works.

## CI/CD rehearsal and account setup (not executed)

- `Live CI` checks the pinned Python and Node builds and the no-credentials Terraform path on PRs. `Live AWS gated rehearsal` is a separate `workflow_dispatch` workflow restricted to the default branch. No workflow runs Terraform apply, uploads the site to AWS or changes an ECS service.
- Before using a real AWS account, have its owner create/verify the GitHub OIDC provider and two IAM roles. Bind trust to `aud = sts.amazonaws.com` and the **exact** `repo:apase95/PhoWhisper-Live:environment:live-aws-plan` or `…:environment:live-aws-artifacts` subject. Restrict both GitHub environments to the protected default branch and require a separate reviewer. If reviewers are not supported by the repo plan, do not enable publishing as a substitute. Never use long-lived access keys.
- The plan role needs resource discovery/read access and S3 backend read plus create/delete on **only** the state lock object. Bootstrap the private, encrypted, versioned state bucket separately; use `LIVE_TF_STATE_BUCKET` and `LIVE_PLAN_ROLE_ARN`. Do not commit state, save a plan as a PR artifact, or give the plan role resource write access.
- Optional staging uses `LIVE_ARTIFACT_ROLE_ARN` and `LIVE_ECR_REPOSITORY`. Scope ECR authorization token and upload operations to the required actions and target repository (ECR token action itself uses `*`). It pushes `local-<git SHA>` only; it does not stage credentials, audio or weights. It requires a pre-existing ECR repository and makes an AWS write with storage cost, so leave it disabled pending approval.

## Target pilot after separate approval

Browser → CloudFront/private S3 for static assets → Cognito Authorization Code + PKCE → direct TLS WSS through ACM + public ALB → CPU INT8 ECS/Fargate in private subnets. Use a security group restricted to ALB-to-task and a pinned read-only artifact verified at startup. Add WSS hostname/certificate, artifact delivery and outbound access for Cognito JWKS, ECR and CloudWatch. Browser and server still need the authenticated production entry points: validate signature, issuer, expiry, client ID and token use on `start`; enforce allowlisted Origin, quotas, expiry and drain. Keep audio/text out of storage and logs. Validate auth and load in staging before opening invitations. Do not route microphone frames through CloudFront or Next.js.

For the first load test use one 2-vCPU/4-GiB task, two admitted sessions, with CPU/RSS, queue, WebSocket completion and missing draft metrics. One task and one NAT are not highly available. Use two AZs for the future ALB; test a second worker/task only after measuring queue starvation and validating the cost and session caps. Rollback and teardown need the owner, window, and budget approval before the first write. See [cost model](live-aws-cost.md).
