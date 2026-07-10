resource "aws_ecs_cluster" "main" {
  name = local.name

  setting {
    name  = "containerInsights"
    value = "disabled" # Container Insights bills per metric; CloudWatch Logs is enough for now
  }
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name}-backend"
  retention_in_days = 14
}

resource "aws_ecs_task_definition" "app" {
  family                   = "${local.name}-backend"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.task_cpu
  memory                   = var.task_memory
  execution_role_arn       = aws_iam_role.task_execution.arn
  task_role_arn            = aws_iam_role.task.arn

  # Graviton: $0.03725/vCPU-hr vs $0.04656 on x86 in ap-northeast-2. The image
  # must be built for linux/arm64 — see .github/workflows/backend-deploy.yml.
  runtime_platform {
    cpu_architecture        = "ARM64"
    operating_system_family = "LINUX"
  }

  container_definitions = jsonencode([
    {
      name      = "app"
      image     = "${aws_ecr_repository.backend.repository_url}:${var.image_tag}"
      essential = true

      portMappings = [{ containerPort = 8000, protocol = "tcp" }]

      environment = [
        { name = "APP_ENV", value = "prod" },
        { name = "API_PREFIX", value = "/api/v1" },
        { name = "TIMEZONE", value = "Asia/Seoul" },
        { name = "AWS_REGION", value = var.aws_region },
        { name = "AI_PROVIDER", value = "mock" },
        { name = "AI_UPLOADS_S3_BUCKET", value = aws_s3_bucket.ai_uploads.bucket },
        { name = "REDIS_URL", value = "redis://${aws_elasticache_cluster.main.cache_nodes[0].address}:6379/0" },
      ]

      secrets = [
        { name = "DATABASE_URL", valueFrom = aws_secretsmanager_secret.database_url.arn },
        { name = "KOPIS_API_KEY", valueFrom = aws_secretsmanager_secret.app["kopis_api_key"].arn },
        { name = "CULTURE_PORTAL_API_KEY", valueFrom = aws_secretsmanager_secret.app["culture_portal_api_key"].arn },
        { name = "AI_PROVIDER_API_KEY", valueFrom = aws_secretsmanager_secret.app["ai_provider_api_key"].arn },
      ]

      # The image has no curl, so probe with stdlib urllib. urlopen raises on the
      # 503 that /health returns when a dependency is down, which is what we want.
      healthCheck = {
        command     = ["CMD-SHELL", "python -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)\""]
        interval    = 30
        timeout     = 5
        retries     = 3
        startPeriod = 60
      }

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.app.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "app"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "app" {
  name            = "${local.name}-backend"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  # Lets `aws ecs execute-command` open a shell in a running task for debugging.
  enable_execute_command = true

  # Public subnets + a public IP, because there is no NAT Gateway. Inbound is
  # closed by aws_security_group.ecs; this only buys the task egress.
  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = "app"
    container_port   = 8000
  }

  health_check_grace_period_seconds = 60

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  depends_on = [aws_lb_listener.http]

  # CI registers a new task definition revision on every deploy, and desired_count
  # gets scaled to 0 by hand to park the stack. Neither should look like drift.
  lifecycle {
    ignore_changes = [task_definition, desired_count]
  }
}
