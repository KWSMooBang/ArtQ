# ArtQ infrastructure (ap-northeast-2)

Terraform for the backend's AWS stack. Nothing here has been applied yet — see
[Bootstrap](#bootstrap) for the ordering that first `apply` requires.

Design decisions and the target architecture live in
[`backend/docs/DEPLOYMENT.md`](../../backend/docs/DEPLOYMENT.md).

## What this costs

Priced from the AWS Price List API for `ap-northeast-2`, at 730 hours/month:

| Resource | Rate | Monthly |
|---|---|---:|
| ALB | $0.0225/hr + $0.008/LCU-hr | $22.27 |
| Fargate, 1 task, ARM 0.25 vCPU / 0.5 GB | $0.03725/vCPU-hr, $0.00409/GB-hr | $8.29 |
| Public IPv4 (task egress) | $0.005/hr | $3.65 |
| RDS `db.t4g.micro`, Single-AZ | $0.025/hr | $18.25 |
| RDS storage, 20 GiB gp3 | $0.131/GB-mo | $2.62 |
| ElastiCache `cache.t4g.micro` | $0.019/hr | $13.87 |
| ECR, S3, CloudWatch, Secrets Manager | — | ~$6 |
| **Total** | | **~$75/mo** |

A $900 credit balance covers roughly **12 months** of that. Check the expiry date
under Billing → Credits before planning against it; credits granted with the
post-2025-07-15 free plan expire 12 months after signup, and Route 53 domain
registration is not payable with credits.

Two costs were designed out rather than accepted. A NAT Gateway bills $0.059/hr
per gateway ($43/mo) at zero traffic, so the tasks run in public subnets with a
public IP and an ALB-only ingress rule instead. VPC interface endpoints are not
the cheaper alternative they usually are — at $0.013/hr each they land near NAT
parity, and the app needs open egress for KOPIS and the Culture Portal regardless.

### Parking the stack

`desired_count = 0` stops the Fargate charge, and stopping the RDS instance stops
its instance-hours (AWS restarts it automatically after 7 days). The ALB, the
Redis node, and the EBS volume keep billing, so a parked stack still runs about
$39/mo. Between longer gaps, `terraform destroy` is the honest option — every
resource here is built to be destroyable (`force_destroy` on S3 and ECR,
`recovery_window_in_days = 0` on secrets, `skip_final_snapshot` on RDS).

```sh
aws ecs update-service --cluster artq-prod --service artq-prod-backend --desired-count 0
aws rds stop-db-instance --db-instance-identifier artq-prod
```

`desired_count` is in the service's `ignore_changes`, so scale it with the CLI —
Terraform sets it at create time and never touches it again.

## Bootstrap

The ECS service and the container image are a chicken-and-egg pair: the task
definition points at `:latest` in a repository that does not exist yet. Create
everything with zero tasks, push an image, migrate, then scale up.

```sh
cd infra/terraform
tofu init                       # or: terraform init
tofu apply -var 'desired_count=0'
```

RDS takes about ten minutes. Then push the first image (from the repo root):

```sh
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGISTRY="$ACCOUNT.dkr.ecr.ap-northeast-2.amazonaws.com"
aws ecr get-login-password --region ap-northeast-2 | docker login --username AWS --password-stdin "$REGISTRY"

# ARM64 to match runtime_platform in ecs.tf. On Apple Silicon this is a native build.
docker buildx build --platform linux/arm64 \
  -t "$REGISTRY/artq-prod-backend:latest" --push backend/
```

Run the first migration, then bring the service up:

```sh
CLUSTER=artq-prod
SUBNETS=$(aws ec2 describe-subnets --filters "Name=tag:Name,Values=${CLUSTER}-public-*" \
  --query 'Subnets[].SubnetId' --output text | tr '\t' ',')
SG=$(aws ec2 describe-security-groups --filters "Name=group-name,Values=${CLUSTER}-ecs" \
  --query 'SecurityGroups[0].GroupId' --output text)

aws ecs run-task --cluster "$CLUSTER" --task-definition artq-prod-backend --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$SG],assignPublicIp=ENABLED}" \
  --overrides '{"containerOverrides":[{"name":"app","command":["uv","run","alembic","upgrade","head"]}]}'

aws ecs update-service --cluster "$CLUSTER" --service artq-prod-backend --desired-count 1
curl "$(tofu output -raw api_base_url)/health"
```

> The first migration must `CREATE EXTENSION postgis` itself. `docker-compose`
> enables it locally through an init script; RDS has no equivalent hook.

## Wiring up CI

`terraform apply` emits `github_deploy_role_arn`. Set it as a GitHub **repository
variable** named `AWS_DEPLOY_ROLE_ARN`, and
[`.github/workflows/backend-deploy.yml`](../../.github/workflows/backend-deploy.yml)
takes over from there on every push to `main`: build → push → migrate → roll the
service. The role's trust policy accepts only `refs/heads/main`.

Terraform itself is applied from a workstation. A CI role permitted to apply this
stack would need close to administrator rights, and minting it from inside the
stack it administers is a bootstrap knot worth leaving alone until there is a
second person deploying.

## Remote state

Local state contains the generated RDS password in plaintext and is gitignored.
Before anyone else touches this stack, move it to S3: create a versioned,
encrypted bucket, fill in the `backend "s3"` block in `versions.tf`, and run
`tofu init -migrate-state`. `use_lockfile = true` gives S3-native locking, so
there is no DynamoDB table to maintain.

## Filling in secrets

Terraform creates `artq-prod/kopis_api_key`, `artq-prod/culture_portal_api_key`,
and `artq-prod/ai_provider_api_key` holding the string `placeholder`, and then
ignores their contents forever. Populate them when the keys are issued:

```sh
aws secretsmanager put-secret-value --secret-id artq-prod/kopis_api_key --secret-string 'REAL_KEY'
aws ecs update-service --cluster artq-prod --service artq-prod-backend --force-new-deployment
```

## Layout

One flat root module for a single environment, which is what
`backend/docs/DEPLOYMENT.md` recommends starting with. Every resource is named
`${var.project}-${var.env}-*`, so a second environment is a copied `.tfvars` and
a separate state key rather than a refactor.

| File | Contents |
|---|---|
| `network.tf` | VPC, subnets, IGW, route tables (no NAT — see the comment at the top) |
| `security_groups.tf` | ALB → ECS → RDS/Redis chain |
| `ecr.tf` | Image repository and its lifecycle policy |
| `rds.tf` | PostgreSQL 16, private, encrypted |
| `elasticache.tf` | Single-node Redis |
| `s3.tf` | `/ai/vision` upload bucket |
| `secrets.tf` | `DATABASE_URL` plus three placeholder API keys |
| `iam.tf` | Task execution role, task role |
| `alb.tf` | Load balancer, target group, listeners |
| `ecs.tf` | Cluster, log group, task definition, service |
| `github_oidc.tf` | Keyless deploy role for GitHub Actions |

## Not done yet

- HTTPS. `acm_certificate_arn` is empty, so the ALB serves plain HTTP on its own
  DNS name. Set the variable once a domain exists and the listener appears.
- Batch job scheduling. `docs/DEPLOYMENT.md` calls for EventBridge Scheduler
  invoking a one-off ECS task; nothing here schedules `sync_events` or
  `pick_daily` yet, and neither job exists (feat-101).
- CloudWatch alarms on ALB 5xx and ECS CPU/memory.
- A `terraform plan` workflow gated on `infra/**`.
