from pyspark.sql import SparkSession

ICEBERG_VERSION = "1.6.1"
SPARK_VERSION_TAG = "3.5_2.12"

def get_spark() -> SparkSession:
    packages = ",".join([
        f"org.apache.iceberg:iceberg-spark-runtime-{SPARK_VERSION_TAG}:{ICEBERG_VERSION}",
        "org.apache.iceberg:iceberg-aws-bundle:1.6.1",
        "org.apache.hadoop:hadoop-aws:3.3.4",
    ])
    return (
        SparkSession.builder.appName("nifty500-day10")
        .config("spark.jars.packages", packages)
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
        .config("spark.sql.catalog.nifty500", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.nifty500.type", "rest")
        .config("spark.sql.catalog.nifty500.uri", "http://localhost:8181")
        .config("spark.sql.catalog.nifty500.warehouse", "s3://nifty500-bronze/warehouse/")
        .config("spark.sql.catalog.nifty500.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
        .config("spark.sql.catalog.nifty500.s3.endpoint", "http://localhost:9000")
        .config("spark.sql.catalog.nifty500.s3.access-key-id", "minioadmin")
        .config("spark.sql.catalog.nifty500.s3.secret-access-key", "minioadmin123")
        .config("spark.sql.catalog.nifty500.s3.path-style-access", "true")
        .config("spark.sql.catalog.nifty500.client.region", "us-east-1")
        .config("spark.hadoop.fs.s3a.endpoint", "http://localhost:9000")
        .config("spark.hadoop.fs.s3a.access.key", "minioadmin")
        .config("spark.hadoop.fs.s3a.secret.key", "minioadmin123")
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )