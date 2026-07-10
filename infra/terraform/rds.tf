resource "aws_db_subnet_group" "main" {
  name       = local.name
  subnet_ids = aws_subnet.private[*].id
}

# Alphanumeric only: the password is interpolated into a DATABASE_URL, and
# percent-encoding it there is a footgun waiting for the first '@' or '/'.
resource "random_password" "db" {
  length  = 40
  special = false
}

resource "aws_db_instance" "main" {
  identifier     = local.name
  engine         = "postgres"
  engine_version = "16" # RDS resolves this to the latest supported 16.x
  instance_class = var.db_instance_class

  db_name  = var.project
  username = var.project
  password = random_password.db.result
  port     = 5432

  allocated_storage     = var.db_allocated_storage
  max_allocated_storage = var.db_allocated_storage * 5 # storage autoscaling ceiling
  storage_type          = "gp3"
  storage_encrypted     = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible    = false
  multi_az               = var.db_multi_az

  backup_retention_period    = 7
  auto_minor_version_upgrade = true
  deletion_protection        = var.db_deletion_protection
  skip_final_snapshot        = var.db_skip_final_snapshot
  final_snapshot_identifier  = var.db_skip_final_snapshot ? null : "${local.name}-final"

  # PostGIS is enabled by the first Alembic migration (CREATE EXTENSION postgis),
  # not here — docker-compose does it via an init script locally, RDS cannot.

  lifecycle {
    ignore_changes = [engine_version] # let AWS apply minor upgrades in the maintenance window
  }
}
