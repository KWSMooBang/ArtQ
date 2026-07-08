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

## Target Architecture

```
                    Route 53 (domain)
                         |
                        ALB (HTTPS, public subnet)
                         |
              ECS Fargate service (private subnet)
              - task: FastAPI app container
              - desired count >= 2 for availability
                         |
        -----------------------------------------
        |                                        |
   RDS PostgreSQL+PostGIS                ElastiCache Redis
   (private subnet)                       (private subnet)
```

- VPC with public subnets (ALB, NAT Gateway) and private subnets (ECS tasks, RDS, ElastiCache)
- ECS tasks only accept traffic from the ALB security group; RDS/ElastiCache only accept traffic from the ECS task security group
- TLS terminated at the ALB (ACM certificate)
- Container images are built and pushed to ECR, then referenced by the ECS task definition

## Batch Jobs in Production (important caveat)

`docs/ARCHITECTURE.md` describes `jobs/sync_events.py` and `jobs/pick_daily.py` running via an in-process APScheduler. That works for a single local process, but once the app runs as multiple ECS Fargate tasks (for availability), an in-process scheduler would trigger the same batch job once per running task — duplicating external API calls and today's-pick writes.

Two options, in order of preference:

1. **Decouple batch execution from the web service.** Use Amazon EventBridge Scheduler to invoke a separate one-off ECS task (same image, different entrypoint/command) on a schedule. The long-running web service tasks never run the scheduler at all.
2. **Leader election inside the app.** Use a Redis-based lock (`SETNX` with TTL) so only one task actually executes the job when the scheduler fires on every task. Simpler to ship first, but less clean than option 1.

Start with option 2 if it's not worth building the separate EventBridge-triggered task yet, but plan to migrate to option 1 before relying on the batch jobs for real traffic.

## Secrets & Configuration

- Store DB credentials, Redis endpoint, and third-party API keys (KOPIS, Culture Portal, and later the AI provider) in AWS Secrets Manager
- ECS task definition injects secrets as environment variables via `secrets` (not `environment`) so values never appear in the task definition JSON in plaintext
- App config (`app/core/config.py`) reads everything from environment variables (`pydantic-settings`), with no AWS-specific code in the app itself

## Object Storage

- User-uploaded photos for the AI vision feature (F5, `AIQueryLog.input_image_ref`) are stored in S3, not on the container's local disk (Fargate storage is ephemeral)
- The backend task role is granted least-privilege `s3:PutObject`/`s3:GetObject` scoped to that bucket/prefix only

## CI/CD (GitHub Actions)

- On pull request: `uv run ruff check .` and `uv run pytest`
- On merge to `main`:
  1. Build the Docker image, tag with the git SHA
  2. Push to ECR
  3. Run `uv run alembic upgrade head` against RDS as a one-off ECS task (same image, migration entrypoint) — schema changes land before the new app revision starts serving traffic
  4. Update the ECS service to the new task definition revision (force new deployment)
- Infra changes (Terraform) run as a separate workflow triggered by changes under `infra/`, with `terraform plan` posted for review and `terraform apply` gated behind manual approval

## Health Check

- ALB target group health check path: `GET /health` (see [API_SPEC.md](API_SPEC.md)), expecting `200`
- ECS Fargate task definition also declares a container health check hitting the same path, so unhealthy tasks are cycled out before the ALB even routes to them

## Terraform Layout (proposed)

```
infra/
  terraform/
    modules/
      network/        # VPC, subnets, security groups, NAT
      ecs/             # cluster, service, task definition, ALB
      rds/              # PostgreSQL + PostGIS
      elasticache/       # Redis
      ecr/
    envs/
      staging/
      prod/
```

- Each environment (`staging`, `prod`) has its own Terraform state and variable values, reusing the shared modules
- Start with a single environment (`prod`) if a staging environment isn't justified yet; the module layout supports adding one later without rework

## Observability

- ECS task logs shipped to CloudWatch Logs
- Basic CloudWatch Alarms on ALB 5xx rate and ECS service CPU/memory
- Defer distributed tracing (X-Ray) until there's a concrete need

## Open Items to Confirm Before Implementation

- Domain name and ACM certificate for the ALB
- Whether a staging environment is needed for v1, or launch straight to prod
- S3 bucket lifecycle policy for AI-uploaded images (retention period)
