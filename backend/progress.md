# Session Progress Log

## Current State

**Last Updated:** 2026-07-10
**Active Feature:** feat-107 - AWS Infrastructure & CI/CD (IN PROGRESS — written, never applied)

## Status

### What's Done

- [x] feat-001 Project Setup — see "Previously" below
- [x] `infra/terraform/`: VPC (no NAT), ALB, ECS Fargate ARM64 service, RDS PostgreSQL 16 (Single-AZ), ElastiCache Redis, ECR, S3 upload bucket, Secrets Manager, GitHub OIDC deploy role
- [x] `infra/terraform/README.md`: cost breakdown, bootstrap ordering, how to park/destroy the stack, secret population
- [x] `.github/workflows/backend-ci.yml`: ruff + pytest on PR
- [x] `.github/workflows/backend-deploy.yml`: build `linux/arm64` → push ECR → re-register task def → `alembic upgrade head` as a one-off ECS task → update service
- [x] `docs/DEPLOYMENT.md` rewritten to match what was actually built (cost, no-NAT rationale, Graviton, status section)

### What's In Progress

- **Nothing has been applied.** No AWS resources exist. `terraform apply` is deliberately deferred until feat-102 gives the API something to serve — idling the full stack while waiting on KOPIS/Culture Portal keys would burn ~$75/mo of the $900 credit for a `/health` endpoint.

### What's Next

1. **feat-101** External Data Sync Pipeline — blocked on KOPIS/Culture Portal API keys
2. `terraform apply` per `infra/terraform/README.md` once there is an API worth hosting

## Blockers / Risks

- [ ] KOPIS / Culture Portal API keys not issued. feat-101 blocks feat-102–feat-106.
- [ ] AWS credit expiry unverified. Check Billing → Credits; post-2025-07-15 free-plan credits expire 12 months after signup, which would cap the ~12-month runway.
- [ ] `postgis/postgis:16-3.4` is amd64-only; on Apple Silicon it runs under emulation (works, slower first boot). Harmless compose warning.
- [ ] Terraform state holds the generated RDS password in plaintext. Gitignored, but move to an encrypted S3 backend before anyone else applies.

## Decisions Made

- **No NAT Gateway.** $0.059/hr per gateway in `ap-northeast-2` ($43/mo at zero traffic) against $0.005/hr for a public IP. Tasks run in public subnets; inbound is still ALB-only via security group. VPC interface endpoints ($0.013/hr each) approach NAT parity and cannot carry the KOPIS/Culture Portal egress anyway.
- **Graviton (ARM64) Fargate.** $0.03725/vCPU-hr vs $0.04656 on x86. CI builds `linux/arm64`.
- **Single-AZ RDS, one Fargate task, one Redis node** for now — $75/mo, ~12 months on $900. `db_multi_az` and `desired_count` are the variables to flip before launch.
- **Flat root Terraform module, not `modules/` + `envs/`.** One environment; `${project}-${env}-*` naming means a second environment is a copied tfvars and a separate state key.
- **Terraform is applied from a workstation, not CI.** A CI role able to apply this stack needs near-admin rights, and minting it from inside the stack it administers is a bootstrap knot. CI only deploys the app.
- **Container health check probes with stdlib `urllib`, not `curl`** — the image has no curl. `urlopen` raises on the 503 `/health` returns when a dependency is down, which is exactly the signal ECS needs.
- **Secrets: `DATABASE_URL` is Terraform-managed; the three API keys are created as `placeholder` and then `ignore_changes`d** so hand-populating them survives the next apply. `recovery_window_in_days = 0` so `destroy` really destroys.

## Files Modified This Session

- `infra/terraform/{versions,providers,variables,network,security_groups,ecr,rds,elasticache,s3,secrets,iam,alb,ecs,github_oidc,outputs}.tf` — new
- `infra/terraform/{README.md,.gitignore,terraform.tfvars.example}` — new
- `.github/workflows/{backend-ci,backend-deploy}.yml` — new
- `backend/docs/DEPLOYMENT.md` — rewritten to match the implementation
- `backend/feature_list.json` — feat-107 → in-progress + evidence

## Evidence of Completion

Everything verifiable without an AWS account was verified; everything else is explicitly untested.

- [x] `tofu validate` → "Success! The configuration is valid."; `tofu fmt -check -recursive` clean
- [x] Deploy workflow's `jq` task-definition rewrite tested against a realistic `describe-task-definition` payload: image swapped, read-only fields (`taskDefinitionArn`, `revision`, `status`, `requiresAttributes`, `compatibilities`, `registeredAt`, `registeredBy`) stripped, `runtimePlatform`/`cpu`/`memory`/roles preserved
- [x] `docker compose up --build` → image inspects as `linux/arm64` (matches the task definition's `runtime_platform`)
- [x] Exact ECS container healthCheck command → exit 0 against `/health` 200; exit 1 against `/health` 503 with Redis stopped
- [x] IAM: `ecs:cluster` condition removed from `DescribeServices`/`UpdateService` (AWS denies the call outright — that key is unsupported there) and replaced with service-ARN scoping
- [ ] **Not verified:** `terraform plan`/`apply`, ALB health checks against a live target, the OIDC trust policy, the migration `run-task`, ECR push

## Notes for Next Session

- First apply is order-dependent: `tofu apply -var 'desired_count=0'` → push an image → run the migration task → scale to 1. The task definition points at `:latest` in an empty repository, so a service created with `desired_count = 1` will flap. Full runbook in `infra/terraform/README.md`.
- The first migration must `CREATE EXTENSION postgis` itself. Compose does it via an init script locally; RDS has no equivalent hook.
- `desired_count` is in the service's `ignore_changes`, so scale it with `aws ecs update-service`, not Terraform.
- Set the `AWS_DEPLOY_ROLE_ARN` repository variable in GitHub from the `github_deploy_role_arn` output before the deploy workflow can run.

## Previously

### feat-001 Project Setup (done, 2026-07-08)

- `pyproject.toml` (uv, Python 3.12), ruff + pytest config, dev deps
- `app/core/`: `config.py` (pydantic-settings ← env), `database.py` (async SQLAlchemy engine/session + `Base`), `cache.py` (async Redis client), `errors.py` (standardized `{error:{code,message}}` envelope)
- `app/main.py`: FastAPI app, lifespan (disposes engine + Redis), CORS, exception handlers, unprefixed health router mounted
- `GET /health`: DB + Redis liveness → 200 healthy / 503 degraded (unprefixed, ALB target-group path)
- Directory skeleton per ARCHITECTURE.md: `domain/{events,curations,ai/provider,daily_pick,geo}`, `integrations/{kopis,culture_portal}`, `jobs`
- Async Alembic setup (`alembic.ini`, `alembic/env.py` reading `settings.database_url`, `script.py.mako`, empty `versions/`)
- `docker-compose.yml` (postgis/postgis:16-3.4 + PostGIS init script, redis:7, app), `Dockerfile` (uv), `.dockerignore`
- Tests: `app/tests/test_health.py`, `conftest.py` with fake DB/Redis dependency overrides
- Decisions: health returns 503 when a dependency is down (ALB target group check); GeoAlchemy2 added early for F3; ruff B008 ignored for FastAPI `Depends()`; `Settings` has working local defaults so tests run without `.env`
- Verified: `uv run pytest` → 2 passed; `uv run ruff check .` clean; `./init.sh` green; live `docker compose up` → `GET /health` 200 against real Postgres+PostGIS and Redis
- No migrations exist yet — the first lands with feat-102 (Event/Venue models)
