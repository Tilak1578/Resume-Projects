# Failure recovery notes

Dashboard: CloudWatch `nifty500-equity-ops` (ap-southeast-2). Alarms email via SNS topic `nifty500-equity-alerts`.

## Alarms

| Alarm | Fires when | First look |
|---|---|---|
| `nifty500-equity-pipeline-failure` | a batch step failed (one count per failed attempt) | Airflow UI, failed task log |
| `nifty500-equity-mcp-tool-errors` | an MCP tool raised an unhandled exception | `aws logs tail /aws/lambda/nifty500-equity-mcp --since 1h` |
| `nifty500-equity-gemini-errors` | 3+ Gemini API errors in an hour (quota or outage) | dashboard Gemini panel, error text in the agent output |

## Batch pipeline fails
1. Open the DAG run in Airflow; the first red task is the cause (later ones show `upstream_failed`).
2. `detect` failing with "No manifest yet" means the data for that day never landed: re-run the producer/consumer for that date.
3. `verify` failing means silver rows do not match the validation rules: read the printed counts, fix the cause, re-run.
4. Steps are idempotent (`MERGE`, one marker per day), so it is always safe to clear the failed task and re-run it, or run a single step by hand: `python src\cloud\batch_lifecycle.py <step> --date YYYY-MM-DD`.

## MCP endpoint errors or bad answers
1. Find the failing calls in the audit table: scan `nifty500-equity-mcp-audit` for `status = exception` (`rejected` is normal, it means a guardrail blocked bad input).
2. Roll back the code by pushing the previous image to ECR and running `aws lambda update-function-code --function-name nifty500-equity-mcp --image-uri <ecr-uri>:latest`. Terraform does not redeploy an image when the tag is unchanged, so always run this command after a push.
3. Data issue: re-upload the three files to `s3://<bucket>/mcp_data/`. The Lambda reads them at cold start; a new deploy forces a reload.
4. Auth problems: tokens last about an hour; get a fresh one with `initiate-auth`.

## Gemini errors
503 and 429 are provider-side. Wait and retry; the eval suite already retries and marks the case skipped. If it persists, change `MODEL_NAME` in `src/llm/agent_loop.py`. Quota use is `GeminiCalls` on the dashboard.

## Athena tables disappeared (the Glue database was deleted once by mistake)
1. `terraform apply` recreates the database (it now has `prevent_destroy`, so a plan that tries to remove it will refuse).
2. Re-run `sql/01_bronze_table.sql` and `sql/04_staging_table.sql`.
3. Delete `s3://<bucket>/silver/daily_prices/` and `silver/rejected_daily_prices/`, then run `sql/02_...` and `sql/03_...`.
4. Verify with `python src\cloud\compare_athena_local.py` (must print ALL MATCH). The S3 data is never touched, so nothing is lost.

## Known risks
- Terraform state is a local file on one laptop. Back up `terraform/terraform.tfstate` regularly; moving it to an S3 backend is the planned fix.
- Glue ETL jobs are blocked on this AWS account, so transforms run as Athena SQL.
- Alarm test: one deliberate `PipelineFailure` point was sent on 2026-12-15 to prove the alarm path; it is expected on the dashboard.