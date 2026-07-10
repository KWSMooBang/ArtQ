variable "project" {
  description = "Project name, used as a prefix for every resource name."
  type        = string
  default     = "artq"
}

variable "env" {
  description = "Environment name. A second environment is a separate state file with a different value here."
  type        = string
  default     = "prod"
}

variable "aws_region" {
  type    = string
  default = "ap-northeast-2"
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

variable "az_count" {
  description = "ALB, the RDS subnet group, and the ElastiCache subnet group each require at least two AZs."
  type        = number
  default     = 2

  validation {
    condition     = var.az_count >= 2
    error_message = "az_count must be at least 2."
  }
}

# --- Compute -----------------------------------------------------------------

variable "task_cpu" {
  description = "Fargate CPU units. 256 = 0.25 vCPU."
  type        = number
  default     = 256
}

variable "task_memory" {
  description = "Fargate memory (MiB). Valid pairings with cpu=256 are 512, 1024, 2048."
  type        = number
  default     = 512
}

variable "desired_count" {
  description = "Running tasks. Set to 0 to stop paying for compute without destroying the stack."
  type        = number
  default     = 1
}

variable "image_tag" {
  description = "ECR image tag the service runs. CI overrides this per deploy; Terraform ignores drift on it."
  type        = string
  default     = "latest"
}

# --- Data stores -------------------------------------------------------------

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_allocated_storage" {
  description = "GiB of gp3 storage. Below 400 GiB, gp3 gets baseline 3000 IOPS at no extra charge."
  type        = number
  default     = 20
}

variable "db_multi_az" {
  description = "Single-AZ halves the instance cost but means an AZ failure is downtime. Flip to true before real traffic."
  type        = bool
  default     = false
}

variable "db_deletion_protection" {
  description = "Keep false while the stack is torn down between work sessions; true once there is data worth losing."
  type        = bool
  default     = false
}

variable "db_skip_final_snapshot" {
  type    = bool
  default = true
}

variable "redis_node_type" {
  type    = string
  default = "cache.t4g.micro"
}

# --- Ingress -----------------------------------------------------------------

variable "acm_certificate_arn" {
  description = "Leave empty to serve plain HTTP on the ALB's own DNS name. Set it to add an HTTPS listener and redirect :80 to :443."
  type        = string
  default     = ""
}

variable "alb_ingress_cidrs" {
  description = "Who may reach the ALB. Narrow this to your own IP while the API is not public yet."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

# --- CI ----------------------------------------------------------------------

variable "github_repository" {
  description = "owner/repo allowed to assume the deploy role via OIDC."
  type        = string
  default     = "KWSMooBang/ArtQ"
}

variable "ai_uploads_retention_days" {
  description = "Lifecycle expiry for user-uploaded images behind POST /ai/vision."
  type        = number
  default     = 30
}
