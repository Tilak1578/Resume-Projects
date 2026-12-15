resource "aws_ecr_repository" "mcp" {
  name                 = "${local.project}-mcp-lambda"
  image_tag_mutability = "MUTABLE"
  force_delete         = true
}

# keep only the 3 newest images so storage never grows
resource "aws_ecr_lifecycle_policy" "mcp" {
  repository = aws_ecr_repository.mcp.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "keep last 3 images"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 3
      }
      action = { type = "expire" }
    }]
  })
}