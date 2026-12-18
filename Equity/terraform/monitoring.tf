variable "alert_email" {
  type        = string
  description = "Where alarm emails go (set in terraform.tfvars, which is git-ignored)"
}

resource "aws_sns_topic" "alerts" {
  name = "${local.project}-alerts"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_cloudwatch_metric_alarm" "mcp_tool_errors" {
  alarm_name          = "${local.project}-mcp-tool-errors"
  alarm_description   = "An MCP tool raised an unhandled exception"
  namespace           = "Nifty500/MCP"
  metric_name         = "ToolErrors"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "pipeline_failure" {
  alarm_name          = "${local.project}-pipeline-failure"
  alarm_description   = "A batch pipeline step failed"
  namespace           = "Nifty500/Pipeline"
  metric_name         = "PipelineFailure"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}

resource "aws_cloudwatch_metric_alarm" "gemini_errors" {
  alarm_name          = "${local.project}-gemini-errors"
  alarm_description   = "Gemini API errors or quota exhaustion (3+ in an hour)"
  namespace           = "Nifty500/Gemini"
  metric_name         = "GeminiErrors"
  statistic           = "Sum"
  period              = 3600
  evaluation_periods  = 1
  threshold           = 3
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}


locals {
  region = "ap-southeast-2"
}

resource "aws_cloudwatch_dashboard" "ops" {
  dashboard_name = "${local.project}-ops"
  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric", x = 0, y = 0, width = 12, height = 6
        properties = {
          title                = "Pipeline runs (success / failure)"
          region               = local.region
          view                 = "singleValue"
          stat                 = "Sum"
          setPeriodToTimeRange = true
          metrics              = [["Nifty500/Pipeline", "PipelineSuccess"], ["Nifty500/Pipeline", "PipelineFailure"]]
        }
      },
      {
        type = "metric", x = 12, y = 0, width = 12, height = 6
        properties = {
          title                = "Ingestion volume (rows ingested)"
          region               = local.region
          view                 = "singleValue"
          stat                 = "Sum"
          setPeriodToTimeRange = true
          metrics              = [["Nifty500/Pipeline", "RowsIngested"]]
        }
      },
      {
        type = "metric", x = 0, y = 6, width = 12, height = 6
        properties = {
          title  = "MCP latency (ms)"
          region = local.region
          view   = "timeSeries"
          period = 300
          metrics = [
            ["Nifty500/MCP", "ToolLatencyMs", { stat = "Average" }],
            ["Nifty500/MCP", "ToolLatencyMs", { stat = "p95" }]
          ]
        }
      },
      {
        type = "metric", x = 12, y = 6, width = 12, height = 6
        properties = {
          title   = "MCP tool calls and failures"
          region  = local.region
          view    = "timeSeries"
          period  = 300
          stat    = "Sum"
          metrics = [["Nifty500/MCP", "ToolCalls"], ["Nifty500/MCP", "ToolErrors"]]
        }
      },
      {
        type = "metric", x = 0, y = 12, width = 24, height = 6
        properties = {
          title                = "Gemini calls and errors (quota use)"
          region               = local.region
          view                 = "singleValue"
          stat                 = "Sum"
          setPeriodToTimeRange = true
          metrics              = [["Nifty500/Gemini", "GeminiCalls"], ["Nifty500/Gemini", "GeminiErrors"]]
        }
      },
    ]
  })
}