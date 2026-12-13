"""Shared MinIO (S3-compatible) client helper and one-time bucket setup.

Set CLOUD_MODE=1 to target the real AWS S3 bucket created in Day 21's
Terraform (nifty500-equity-datalake-...) instead of local MinIO.

Usage:
    python src/streaming/minio_client.py   # creates the bronze bucket if missing
"""
from __future__ import annotations

import os

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

CLOUD_MODE = os.environ.get("CLOUD_MODE", "0") == "1"

# Local MinIO settings (unchanged, default path)
ENDPOINT = os.environ.get("MINIO_ENDPOINT", "http://localhost:9000")
ACCESS_KEY = "minioadmin"
SECRET_KEY = "minioadmin123"
LOCAL_BRONZE_BUCKET = "nifty500-bronze"

# Real AWS S3 settings (Day 21 Terraform output)
CLOUD_BUCKET = "nifty500-equity-datalake-190382576646"
CLOUD_BRONZE_PREFIX = "bronze"  # objects land under s3://<bucket>/bronze/...
CLOUD_REGION = "ap-southeast-2"

BRONZE_BUCKET = CLOUD_BUCKET if CLOUD_MODE else LOCAL_BRONZE_BUCKET


def get_s3_client():
    if CLOUD_MODE:
        # Real AWS S3: uses your AWS CLI credentials (aws configure), no custom endpoint.
        return boto3.client("s3", region_name=CLOUD_REGION)
    return boto3.client(
        "s3",
        endpoint_url=ENDPOINT,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY,
        config=Config(signature_version="s3v4"),
        region_name="us-east-1",
    )


def ensure_bucket(s3, name: str) -> None:
    if CLOUD_MODE:
        # The bucket already exists (created by Terraform) — nothing to do.
        print(f"Cloud mode: using existing bucket '{name}'.")
        return
    try:
        s3.head_bucket(Bucket=name)
        print(f"Bucket '{name}' already exists.")
    except ClientError:
        s3.create_bucket(Bucket=name)
        print(f"Created bucket '{name}'.")


if __name__ == "__main__":
    client = get_s3_client()
    ensure_bucket(client, BRONZE_BUCKET)
    print("Buckets:", [b["Name"] for b in client.list_buckets()["Buckets"]])