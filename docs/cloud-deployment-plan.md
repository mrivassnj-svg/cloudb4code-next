# CloudB4Code Next — Cloud Deployment Plan

**Status: plan, not built.** Written Dec 10, 2026, after the grading rubric arrived:
host in the cloud, security VPC, containerize, Kubernetes cluster — serverless OK.

## Recommendation

**AWS, ECS Fargate.** It is the only option that satisfies all four rubric lines
with the app as it stands today, and it is the cheapest to run.

| Rubric line | How ECS Fargate satisfies it |
|---|---|
| Containerize | Done — `Dockerfile` in the repo root (Python 3.12-slim, stdlib-only app). The app takes a `--host` flag; the image binds `0.0.0.0`, because `127.0.0.1` inside a container accepts no outside traffic. |
| Host in cloud | Image goes to ECR, runs as a Fargate service. No servers to manage. |
| Security VPC | Own VPC: public subnets hold only the load balancer; the app runs in private subnets with no public IP. Only the front door is reachable from the internet. |
| Kubernetes / serverless | Fargate *is* the serverless way to run a container — no cluster to feed. That is the "serverless OK" branch of the rubric. Real Kubernetes (EKS) is the alternative, below. |

## Why not EKS or Lambda

- **EKS (Kubernetes):** same container, same Fargate compute underneath, plus a
  **$0.10/hour ($73/month)** control-plane fee, plus Kubernetes manifests,
  upgrades, and add-ons to own. It teaches Kubernetes, but for a one-service
  class demo it buys nothing the rubric does not already get from Fargate.
  Pick EKS only if the grade specifically needs a Kubernetes cluster running.
- **Lambda / fully serverless:** needs the app's state moved off disk first.
  Today all student state lives in `lunchrush_state/` — JSON files, a SQLite
  `orders.db`, and a `bucket/` folder on local disk. Lambda has no shared disk,
  so that state would have to move to S3 or a database first. That is a real
  rewrite, not a deployment step. Fargate keeps the disk: state lives on an
  EFS file system mounted into the task, and the code does not change.

## Architecture (one region, `us-east-1`)

```
Internet
   |
   v
Application Load Balancer  (public subnets, 2 availability zones)
   |
   v
ECS Fargate task — cloudb4code-next container  (private subnets, no public IP)
   |  mounts EFS
   v
EFS file system — lunchrush_state/ (business, story, labs, bounties, ledger)
```

- **VPC:** 2 availability zones. Public subnets for the load balancer and the
  NAT gateway. Private subnets for the Fargate tasks.
- **Security groups:** load balancer accepts HTTPS/HTTP from anywhere; the app
  accepts traffic only from the load balancer; tasks accept no inbound traffic
  from the internet at all. Outbound from tasks goes through the NAT gateway
  (needed so tasks can pull the image from ECR and write logs).
- **Cheaper alternative for a demo:** skip the NAT gateway and use VPC
  endpoints for ECR and CloudWatch Logs instead. Less to explain, though —
  the NAT gateway is the textbook VPC answer, and the rubric says "try to do
  security VPC", so keep the NAT gateway in the graded version.
- **One honest limit:** the container has no Blender in it. Pre-rendered scene
  images ship in the image and work fine. Rendering *new* scenes on demand
  (Scene Studio) still needs Blender, so that stays a local step.

## Cost — always-on, list prices, us-east-1

Prices are AWS list prices, checked Dec 10, 2026. A month is 730 hours.
Verify on the AWS pricing pages before committing to a budget.

| Item | Price | Monthly |
|---|---|---|
| Fargate, 0.25 vCPU / 0.5 GB, one task | $0.04048/vCPU-hr + $0.004445/GB-hr | ~$9 |
| Application Load Balancer | $0.0225/hr + $0.008/LCU-hr | ~$16–22 |
| NAT gateway | $0.045/hr + $0.045/GB processed | ~$33 + data |
| ECR image storage | $0.10/GB-month | pennies (image is small) |
| EFS for `lunchrush_state/` | ~$0.30/GB-month | pennies (state is kilobytes) |
| **Total, always-on** | | **~$60–70/month** |

- **EKS instead:** add **$73/month** for the control plane, same compute
  underneath. A small EKS cluster lands around $200/month.
- **For the demo only:** run it for grading, then stop the service. A few
  days of running costs a few dollars. A brand-new AWS account's free tier
  also covers the load balancer hours for the first year — check at signup.
- **Billing guard:** set an AWS Budgets alert at $10 and $25 so a forgotten
  running service cannot surprise you. This is the one step to do before
  anything else once the account exists.

## Build order

1. **AWS account** (Michael — only he can create it and put a payment method
   on it). Turn on MFA on the root user, create an IAM admin user, set the
   $10 / $25 budget alerts.
2. **Push the image.** `docker build -t cloudb4code-next .` then push to ECR.
   The build has **not** been run yet — there is no Docker on the machine
   that wrote the Dockerfile, so the first build must happen on a machine
   with Docker, and the result reported before demoing it.
3. **VPC** — public/private subnets across 2 AZs, NAT gateway, security
   groups as above.
4. **EFS** file system in the private subnets; mount it at
   `/app/lunchrush_state` in the task definition.
5. **ECS cluster + service** — Fargate, 0.25 vCPU / 0.5 GB, one task,
   behind the ALB. Health check on `/`.
6. **Smoke test from the public URL** — home page loads, start a business,
   open a lab, confirm state survives a task restart (that proves EFS works).
7. **Turn it off after grading** — set the service desired count to 0, or
   delete the stack, so the meter stops.

## What is already done

- `Dockerfile` written Dec 10, 2026 (in the working copy — **not yet pushed
  to GitHub**; include it in the next push).
- `--host` flag added to `python3 -m lunchrush web` (`lunchrush/cli.py`,
  `web.serve(host=...)`); local default stays `127.0.0.1`.
- `README.md` gained a "Run it in a container" section with the honest gap
  (no Docker here, build unrun).
- Test suite: **170 passed** after the `--host` change.

## Decisions still Michael's

1. **AWS account** — does he have one, or create a new one for this?
2. **ECS Fargate (recommended) vs EKS vs Lambda** — see table above.
3. **Keep it running after grading, or shut it down** — decides the real bill.
