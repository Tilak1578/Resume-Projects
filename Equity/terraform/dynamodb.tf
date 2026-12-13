resource "aws_dynamodb_table" "metrics_cache" {
  name         = "${local.project}-metrics-cache"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"

  attribute {
    name = "pk"
    type = "S"
  }
}