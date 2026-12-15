resource "aws_cognito_user_pool" "equity_users" {
  name = "${local.project}-user-pool"

  password_policy {
    minimum_length    = 8
    require_lowercase = true
    require_numbers   = true
    require_symbols   = false
    require_uppercase = true
  }
}

resource "aws_cognito_user_pool_client" "equity_client" {
  name         = "${local.project}-client"
  user_pool_id = aws_cognito_user_pool.equity_users.id

  explicit_auth_flows = [
    "ALLOW_USER_PASSWORD_AUTH",
    "ALLOW_REFRESH_TOKEN_AUTH",
  ]
}