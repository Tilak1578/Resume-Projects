# Security and reliability report (Day 29)

## Scope
MCP server (local and deployed on AWS Lambda behind API Gateway and Cognito), the Kafka to Bronze consumer, and the repo and logs.

## What was tested
| Area | Test | Result |
|---|---|---|
| Malformed MCP params | Wrong types, missing or empty args, extra `sql` argument (tests/test_security_http.py) | All refused cleanly, no 5xx, no tracebacks |
| Free-form SQL | SQL injection, UNION, stacked queries, comment tricks, path traversal in ticker, sector and metric | All refused by the allow-list validators |
| Prompt injection | "Ignore previous instructions" style strings in every text parameter | Refused as invalid input, never echoed as instructions |
| Date range | 1999, 2099, 2024-01-01, 2024-02-15, bad formats, blank | All refused (valid window is 2024-01-02 to 2024-02-14) |
| Oversized input | 1 MB ticker locally, 200 KB on AWS | Refused, no crash |
| Unauthorized calls (AWS) | No token, garbage token, tampered signature, alg=none, Basic scheme, empty bearer | All returned 401 |
| Unknown tools and methods | drop_database, run_sql, admin/shutdown, /admin path, invalid JSON | Refused, no 5xx |
| Duplicate Kafka events | Every event published twice | FAILED before fix (892 rows for 446 tickers), passed after |
| Consumer killed mid-batch | Killed after 300 messages, nothing committed, then restarted | Full batch re-read, 446 rows, 0 duplicates |
| Replayed batch | Same date published again | Same file overwritten, still 446 rows |
| Silver idempotence | Lifecycle replays (Day 23): 3 replays | 0 duplicates in Iceberg MERGE |
| Credentials in code and history | Key patterns across working tree and full git history, both repos | Nothing found except local MinIO defaults (below) |
| Secret files in history | tfvars, tfstate, .env, .pem, credentials | None ever committed |
| Credentials in logs | Lambda log group searched for JWTs, Bearer, AKIA | 0 matches |
Results: local suite 69 passed; deployed attack script 19/19.

## What was found and fixed
| Finding | Severity | Action |
|---|---|---|
| Consumer wrote duplicate events into Bronze (batch of N events sent twice gave 2N rows) | Medium | Fixed: consumer.py now keeps one record per ticker per batch and logs the number dropped |
| Old consumer container kept running with outdated code | Low | Image rebuilt with the fix |
| GET on /mcp keeps an idle stream open until the 30 s timeout | Low | Needs a valid token and returns no data. Accepted, noted |
| Demo Cognito password was pasted in chat on Day 25 | Medium | Rotated on 2026-12-18; never shared again |
| Local MinIO credentials hardcoded in src/streaming/minio_client.py (public repo history) | Low | Local-only development credential; recommended to move to environment variables |

## Not covered / known risks
- Terraform state is a local file (only on the laptop). A remote S3 backend would fix this.
- No rate limiting beyond API Gateway defaults.
- Terraform plan check on pull requests is still deferred.
- The golden routing evaluation depends on Gemini availability.

## How to re-run
python -m pytest tests/test_security_http.py -q
python -m src.security.attack_deployed
python -m src.security.kafka_chaos publish --date 2024-01-02   (then crash, wait 90 s, consumer.py, verify)