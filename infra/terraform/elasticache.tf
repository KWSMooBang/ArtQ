resource "aws_elasticache_subnet_group" "main" {
  name       = local.name
  subnet_ids = aws_subnet.private[*].id
}

# Single node, no replica. Redis here holds the AI rate-limit counters
# (docs/API_SPEC.md#rate-limiting) and nothing that cannot be rebuilt, so a node
# failure costs a window of rate-limit state, not data.
#
# Encryption in transit is off: the node is unreachable outside the VPC, and
# turning it on means the app's redis client needs TLS + an auth token.
resource "aws_elasticache_cluster" "main" {
  cluster_id           = local.name
  engine               = "redis"
  engine_version       = "7.1"
  node_type            = var.redis_node_type
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  port                 = 6379

  subnet_group_name  = aws_elasticache_subnet_group.main.name
  security_group_ids = [aws_security_group.redis.id]

  snapshot_retention_limit = 0
}
