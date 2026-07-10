# recovery_window_in_days = 0 so a `terraform destroy` really deletes the secrets.
# The default 30-day soft delete would make the next `apply` fail on a name clash,
# which matters because this stack is meant to be torn down between work sessions.

resource "aws_secretsmanager_secret" "database_url" {
  name                    = "${local.name}/database_url"
  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "database_url" {
  secret_id = aws_secretsmanager_secret.database_url.id
  secret_string = format(
    "postgresql+asyncpg://%s:%s@%s:%d/%s",
    aws_db_instance.main.username,
    random_password.db.result,
    aws_db_instance.main.address,
    aws_db_instance.main.port,
    aws_db_instance.main.db_name,
  )
}

# Terraform creates these empty and then never looks at them again. Fill them in
# with `aws secretsmanager put-secret-value` once the API keys are issued;
# ignore_changes keeps the next `apply` from wiping the value back to a placeholder.
locals {
  app_secrets = toset([
    "kopis_api_key",
    "culture_portal_api_key",
    "ai_provider_api_key",
  ])
}

resource "aws_secretsmanager_secret" "app" {
  for_each = local.app_secrets

  name                    = "${local.name}/${each.key}"
  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "app" {
  for_each = local.app_secrets

  secret_id     = aws_secretsmanager_secret.app[each.key].id
  secret_string = "placeholder"

  lifecycle {
    ignore_changes = [secret_string]
  }
}
