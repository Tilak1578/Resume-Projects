resource "aws_glue_catalog_database" "equity_db" {
  name = "nifty500_equity_db"
}

resource "aws_iam_role_policy_attachment" "glue_service" {
  role       = aws_iam_role.glue_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

resource "aws_glue_job" "validate_merge" {
  name              = "nifty500-validate-merge"
  role_arn          = aws_iam_role.glue_role.arn
  glue_version      = "4.0"
  worker_type       = "G.1X"
  number_of_workers = 2
  timeout           = 30

  command {
    name            = "glueetl"
    python_version  = "3"
    script_location = "s3://${aws_s3_bucket.data_lake.bucket}/scripts/validate_merge_job.py"
  }

  default_arguments = {
    "--datalake-formats" = "iceberg"
    "--trade_date"       = "2024-01-02"
    "--bucket"           = aws_s3_bucket.data_lake.bucket
  }
}