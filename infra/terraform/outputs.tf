output "api_base_url" {
  description = "Point the Flutter app's API_BASE_URL at this until a domain exists."
  value       = var.acm_certificate_arn == "" ? "http://${aws_lb.main.dns_name}" : "https://${aws_lb.main.dns_name}"
}

output "ecr_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "ecs_service_name" {
  value = aws_ecs_service.app.name
}

output "task_definition_family" {
  value = aws_ecs_task_definition.app.family
}

output "github_deploy_role_arn" {
  description = "Set as the AWS_DEPLOY_ROLE_ARN repository variable in GitHub."
  value       = aws_iam_role.github_deploy.arn
}

output "rds_endpoint" {
  value = aws_db_instance.main.address
}

output "redis_endpoint" {
  value = aws_elasticache_cluster.main.cache_nodes[0].address
}

output "ai_uploads_bucket" {
  value = aws_s3_bucket.ai_uploads.bucket
}

output "app_secret_names" {
  description = "Fill these in with `aws secretsmanager put-secret-value` once the API keys are issued."
  value       = [for s in aws_secretsmanager_secret.app : s.name]
}
