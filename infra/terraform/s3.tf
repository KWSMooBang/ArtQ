resource "random_id" "bucket_suffix" {
  byte_length = 4
}

# Images users upload to POST /ai/vision. Event images are not re-hosted here —
# those reference their source URLs directly (docs/DATA_MODEL.md).
resource "aws_s3_bucket" "ai_uploads" {
  bucket        = "${local.name}-ai-uploads-${random_id.bucket_suffix.hex}"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "ai_uploads" {
  bucket = aws_s3_bucket.ai_uploads.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "ai_uploads" {
  bucket = aws_s3_bucket.ai_uploads.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "ai_uploads" {
  bucket = aws_s3_bucket.ai_uploads.id

  rule {
    id     = "expire-uploads"
    status = "Enabled"

    filter {
      prefix = "uploads/"
    }

    expiration {
      days = var.ai_uploads_retention_days
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}
