# Singapore AWS pilot estimate (USD)

**2026-12-04 rate snapshot**, on demand, 730 hours/month. Target is five invitees and two simultaneous sessions, one x86 Fargate task at 2 vCPU/4 GiB, one public ALB spanning two AZs, and one zonal NAT for an engineering trial, not high availability. Assume one billed LCU in active hours, two ALB public IPv4 addresses and one NAT public IPv4 address. These are assumptions, not measured capacity or a spending cap.

| Service | Singapore unit rate | Source |
|---|---:|---|
| ECS Fargate x86 | $0.05056/vCPU-hour + $0.00553/GB-hour → **$0.12324/task-hour** | [AWS ECS regional price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECS/current/ap-southeast-1/index.json) |
| Application Load Balancer | $0.0252/hour + $0.008/LCU-hour | [AWS ELB regional price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSELB/current/ap-southeast-1/index.json) |
| Zonal NAT Gateway | $0.059/hour + $0.059/GB processed | [AWS EC2 regional price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-southeast-1/index.json) |
| In-use public IPv4 | $0.005/address-hour | [AWS VPC regional price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonVPC/current/ap-southeast-1/index.json) |
| CloudWatch Logs Standard | $0.70/GB ingest + $0.03/GB-month archived | [AWS CloudWatch regional price list](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonCloudWatch/current/ap-southeast-1/index.json) |
| S3 Standard and private ECR | S3 $0.025/GB-month (first tier); ECR $0.10/GB-month storage | [AWS S3](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/ap-southeast-1/index.json), [AWS ECR](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECR/current/ap-southeast-1/index.json) |

| Scenario | Task | ALB + NAT + IPv4 | LCU | Base subtotal |
|---|---:|---:|---:|---:|
| 40 h/month, **remove** ALB and NAT outside test windows | $4.93 | $3.97 | $0.32 | **$9.22** |
| Task runs 40 h, ALB and NAT stay provisioned for 730 h | $4.93 | $72.42 | $0.32 | **$77.67** |
| 24/7, one task | $89.97 | $72.42 | $5.84 | **$168.22** |

Stopping only the task does not stop ALB/NAT billing; the $9.22 option requires an approved teardown/recreate runbook and is not an implemented automation. Rounding can differ by a cent. Example variable usage: 2 GB NAT processed + 1 GB log ingestion + 1 GB-month archived logs + 1 GB S3 + 1 GB ECR adds about **$0.97**. Budget separately for CloudFront requests/egress, Cognito MAUs/SMS, Route 53 and domain, S3 requests/versions, cross-AZ transfer, model artifact distribution, metrics/alarms, taxes and support; no credits or free tiers assumed. See [CloudFront pricing](https://aws.amazon.com/cloudfront/pricing/) and [Cognito pricing](https://aws.amazon.com/cognito/pricing/). A second 24/7 task and zonal NAT plus its IPv4 would add roughly **$136.69/month**, before traffic changes. Confirm actual rates and a teardown owner before approval. AWS Budgets alerts do not stop charges.
