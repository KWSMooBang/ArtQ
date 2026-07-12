# ArtQ Backend Deployment (AWS)

Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · [DATA_MODEL.md](DATA_MODEL.md)

## Confirmed Decisions

| Concern | Decision |
|---|---|
| Compute | ECS Fargate (containerized FastAPI app) |
| Database | RDS for PostgreSQL, with the PostGIS extension enabled |
| Cache | ElastiCache for Redis |
| Container registry | ECR |
| CI/CD | GitHub Actions |
| IaC | Terraform |
| Region | `ap-northeast-2` (Seoul) |
| Task architecture | ARM64 / Graviton |

## Target Architecture

The v1 stack is sized for a pre-launch app funded by a fixed credit balance, so it
trades availability for burn rate in two specific places: a single Fargate task,
and a Single-AZ database. Both are variables (`desired_count`, `db_multi_az`), and
[Scaling up for launch](#scaling-up-for-launch) says when to move them.

```
                     ALB (public subnets, HTTP today / HTTPS once a cert exists)
                         |
              ECS Fargate service (public subnets, public IP, ARM64)
              - task: FastAPI app container, inbound from the ALB SG only
                         |
        -----------------------------------------
        |                                        |
   RDS PostgreSQL+PostGIS                ElastiCache Redis
   (private subnets, Single-AZ)          (private subnets, 1 node)
```

- ECS tasks only accept traffic from the ALB security group; RDS/ElastiCache only accept traffic from the ECS task security group
- Container images are built and pushed to ECR, then referenced by the ECS task definition

### Why the tasks are in public subnets

A NAT Gateway bills $0.059/hr per gateway in `ap-northeast-2` — $43/month each,
at zero traffic — and the tasks need egress for ECR pulls, Secrets Manager, and
the KOPIS / Culture Portal APIs. Running them in public subnets with a public IP
($0.005/hr) and an ALB-only ingress rule costs $39/month less per AZ and leaves
the same inbound attack surface: nothing can reach the task except the ALB.

VPC interface endpoints, the usual way to delete a NAT Gateway, do not help here.
At $0.013/hr each they approach NAT parity once you cover ECR, Secrets Manager,
and CloudWatch Logs, and they cannot carry the external API traffic anyway.

RDS and ElastiCache stay in private subnets whose route table has no internet
route at all.

## Cost

Priced from the AWS Price List API at 730 hours/month. Roughly **$75/month**,
which a $900 credit balance covers for about 12 months.

| | Monthly |
|---|---:|
| ALB | $22.27 |
| Fargate, 1 task, ARM 0.25 vCPU / 0.5 GB | $8.29 |
| Public IPv4 | $3.65 |
| RDS `db.t4g.micro` Single-AZ + 20 GiB gp3 | $20.87 |
| ElastiCache `cache.t4g.micro` | $13.87 |
| ECR, S3, CloudWatch, Secrets Manager | ~$6 |

Graviton is not a rounding error at this size: Fargate ARM is $0.03725/vCPU-hr
against $0.04656 on x86, so the task definition pins
`runtime_platform.cpu_architecture = ARM64` and CI builds `linux/arm64` images.

`infra/terraform/README.md` covers parking the stack (`desired_count = 0` plus
`aws rds stop-db-instance`, ~$39/month) and tearing it down entirely.

### Scaling up for launch

- `db_multi_az = true` (+$19/mo) — Single-AZ means an AZ failure is downtime and data loss back to the last backup
- `desired_count = 2` (+$8/mo) — one task is a single point of failure and makes deploys visible
- Set `acm_certificate_arn` — the ALB serves plain HTTP until a domain and certificate exist

## Batch Jobs in Production (important caveat)

`docs/ARCHITECTURE.md` describes `jobs/sync_events.py` and `jobs/pick_daily.py` running via an in-process APScheduler. That works for a single local process, but once the app runs as multiple ECS Fargate tasks (for availability), an in-process scheduler would trigger the same batch job once per running task — duplicating external API calls and today's-pick writes.

Two options, in order of preference:

1. **Decouple batch execution from the web service.** Use Amazon EventBridge Scheduler to invoke a separate one-off ECS task (same image, different entrypoint/command) on a schedule. The long-running web service tasks never run the scheduler at all.
2. **Leader election inside the app.** Use a Redis-based lock (`SETNX` with TTL) so only one task actually executes the job when the scheduler fires on every task. Simpler to ship first, but less clean than option 1.

Start with option 2 if it's not worth building the separate EventBridge-triggered task yet, but plan to migrate to option 1 before relying on the batch jobs for real traffic.

## Secrets & Configuration

- `DATABASE_URL` and the third-party API keys (KOPIS, Culture Portal, AI provider) live in AWS Secrets Manager as `artq-prod/<name>`
- ECS task definition injects them via `secrets` (not `environment`) so values never appear in the task definition JSON in plaintext
- The Redis endpoint is not a secret and is passed as a plain environment variable
- Terraform creates the three API-key secrets holding `placeholder` and then ignores their contents, so filling them in by hand does not get reverted on the next `apply`
- App config (`app/core/config.py`) reads everything from environment variables (`pydantic-settings`), with no AWS-specific code in the app itself
- The RDS master password is generated by Terraform and lands in state in plaintext — state is gitignored, and must move to an encrypted S3 backend before a second person touches the stack

## Object Storage

- User-uploaded photos for the AI vision feature (F5, `AIQueryLog.input_image_ref`) are stored in S3, not on the container's local disk (Fargate storage is ephemeral)
- The backend task role is granted least-privilege `s3:PutObject`/`s3:GetObject` scoped to that bucket/prefix only

## CI/CD (GitHub Actions)

Authentication is OIDC against `artq-prod-github-deploy`; there are no long-lived
access keys. The role's trust policy accepts only `refs/heads/main`. Terraform
emits its ARN as `github_deploy_role_arn`; set that as the `AWS_DEPLOY_ROLE_ARN`
repository variable.

Test/lint CI (`.github/workflows/backend-ci.yml` — `ruff check` + `pytest` on
PRs touching `backend/**`) lives on `main` independently of this branch, so it
runs on every backend PR without waiting for the infra to land. Only the deploy
half depends on the infra and ships here:

- `.github/workflows/backend-deploy.yml` — on merge to `main`:
  1. Build a `linux/arm64` image, tag with the git SHA, push to ECR
  2. Re-register the live task definition with only the image swapped, so Terraform stays the source of truth for the task's shape
  3. Run `uv run alembic upgrade head` against RDS as a one-off ECS task on that new revision — schema changes land before the new app revision serves traffic, and a non-zero exit dumps the migration's CloudWatch logs and fails the deploy
  4. Update the ECS service and wait for it to stabilise

The service's `lifecycle.ignore_changes` covers `task_definition` and
`desired_count`, so CI's revisions and manual scaling do not read as drift.

Terraform is applied from a workstation, not CI. A CI role able to apply this
stack would need close to administrator rights, and creating that role from
inside the stack it administers is a bootstrap knot not worth tying yet. A
`terraform plan` workflow gated on `infra/**` is the natural next step.

## Health Check

- ALB target group health check path: `GET /health` (see [API_SPEC.md](API_SPEC.md)), expecting `200`
- ECS Fargate task definition also declares a container health check hitting the same path, so unhealthy tasks are cycled out before the ALB even routes to them
- The image has no `curl`, so the container health check probes with stdlib `urllib`, which raises on the `503` that `/health` returns when Postgres or Redis is unreachable

## Terraform Layout

```
infra/terraform/
  network.tf          # VPC, subnets, IGW, route tables (no NAT)
  security_groups.tf  # ALB -> ECS -> RDS/Redis
  ecr.tf  rds.tf  elasticache.tf  s3.tf  secrets.tf  iam.tf
  alb.tf  ecs.tf      # load balancer, cluster, task definition, service
  github_oidc.tf      # keyless deploy role
```

One flat root module for one environment. Every resource is named
`${var.project}-${var.env}-*`, so a second environment is a copied `.tfvars` and
a separate state key, not a refactor into modules. State starts local; the S3
backend block in `versions.tf` is commented out until the bucket exists.

Operational runbook — bootstrap ordering, parking the stack, filling in secrets:
[`infra/terraform/README.md`](../../infra/terraform/README.md).

## Observability

- ECS task logs shipped to CloudWatch Logs (`/ecs/artq-prod-backend`, 14-day retention)
- Container Insights is off; it bills per metric and CloudWatch Logs is enough at this size
- `enable_execute_command` is on, so `aws ecs execute-command` opens a shell in a running task
- Basic CloudWatch Alarms on ALB 5xx rate and ECS service CPU/memory — **not yet written**
- Defer distributed tracing (X-Ray) until there's a concrete need

## Status

**Applied and live** in account `767397691001` (`ap-northeast-2`) on 2026-07-12.
51 resources created; the service runs one Fargate task; `GET /health` returns
200 (DB + Redis reachable) and `GET /api/v1/events` returns 200 through the ALB
at `http://artq-prod-alb-185978446.ap-northeast-2.elb.amazonaws.com`. Alembic
migrations `0001`/`0002` applied (PostGIS extension created by `0001`). The
`AWS_DEPLOY_ROLE_ARN` repo variable is set, so merges to `main` under `backend/**`
auto-deploy.

Settled: single environment (`prod`), no staging for v1; S3 lifecycle expiry of
30 days for AI-uploaded images. Still open:

- **`alb_ingress_cidrs` is still `0.0.0.0/0`** — the API is unauthenticated, so narrow this to your own IP before feat-101's real API keys land (an open endpoint that calls paid external/AI APIs is a cost-abuse surface)
- Domain name and ACM certificate for the ALB — until then it serves plain HTTP on its own DNS name
- Batch job scheduling (see the caveat above) — neither job exists yet (feat-101)
- CloudWatch alarms, and a `terraform plan` workflow gated on `infra/**`
