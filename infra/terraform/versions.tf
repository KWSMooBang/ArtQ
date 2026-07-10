terraform {
  required_version = ">= 1.9"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.60"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  # State starts local. Once the S3 bucket exists (see README.md "Remote state"),
  # uncomment and run `terraform init -migrate-state`.
  #
  # backend "s3" {
  #   bucket       = "artq-tfstate-<suffix>"
  #   key          = "prod/terraform.tfstate"
  #   region       = "ap-northeast-2"
  #   encrypt      = true
  #   use_lockfile = true
  # }
}
