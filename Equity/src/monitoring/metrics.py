import os

import boto3

REGION = "ap-southeast-2"
_cw = None


def emit(namespace, **values):
    """Send counts to CloudWatch. Never raises: monitoring must not break the pipeline."""
    global _cw
    if os.environ.get("METRICS_OFF") == "1":
        return
    try:
        if _cw is None:
            _cw = boto3.client("cloudwatch", region_name=REGION)
        _cw.put_metric_data(
            Namespace=namespace,
            MetricData=[{"MetricName": k, "Value": float(v), "Unit": "Count"} for k, v in values.items()],
        )
    except Exception as e:
        print(f"[metrics] skipped: {e}")