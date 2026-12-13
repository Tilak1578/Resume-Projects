"""Day 5: connect to the local Iceberg REST catalog and create empty table schemas
for ohlc_daily, corporate_actions, and index_membership.

Usage:
    python src/lakehouse/catalog_setup.py
"""
from __future__ import annotations

from pyiceberg.catalog import load_catalog
from pyiceberg.schema import Schema
from pyiceberg.types import (
    DateType,
    DoubleType,
    LongType,
    NestedField,
    StringType,
)

CATALOG_NAME = "nifty500"
NAMESPACE = "nifty500"

CATALOG_CONFIG = {
    "uri": "http://localhost:8181",
    "s3.endpoint": "http://localhost:9000",
    "s3.access-key-id": "minioadmin",
    "s3.secret-access-key": "minioadmin123",
    "s3.path-style-access": "true",
}

OHLC_DAILY_SCHEMA = Schema(
    NestedField(1, "ticker", StringType(), required=True),
    NestedField(2, "trade_date", DateType(), required=True),
    NestedField(3, "open", DoubleType(), required=False),
    NestedField(4, "high", DoubleType(), required=False),
    NestedField(5, "low", DoubleType(), required=False),
    NestedField(6, "close", DoubleType(), required=False),
    NestedField(7, "adj_close", DoubleType(), required=False),
    NestedField(8, "volume", LongType(), required=False),
)

CORPORATE_ACTIONS_SCHEMA = Schema(
    NestedField(1, "ticker", StringType(), required=True),
    NestedField(2, "event_date", DateType(), required=True),
    NestedField(3, "event_type", StringType(), required=True),  # split, bonus, dividend
    NestedField(4, "ratio_or_amount", DoubleType(), required=False),
    NestedField(5, "source", StringType(), required=False),
)

INDEX_MEMBERSHIP_SCHEMA = Schema(
    NestedField(1, "ticker", StringType(), required=True),
    NestedField(2, "valid_from", DateType(), required=True),
    NestedField(3, "valid_to", DateType(), required=False),  # null/open-ended = still a member
    NestedField(4, "source", StringType(), required=False),
)

TABLES = {
    "ohlc_daily": OHLC_DAILY_SCHEMA,
    "corporate_actions": CORPORATE_ACTIONS_SCHEMA,
    "index_membership": INDEX_MEMBERSHIP_SCHEMA,
}


def main() -> None:
    catalog = load_catalog(CATALOG_NAME, **CATALOG_CONFIG)

    if NAMESPACE not in [ns[0] for ns in catalog.list_namespaces()]:
        catalog.create_namespace(NAMESPACE)
        print(f"Created namespace '{NAMESPACE}'.")
    else:
        print(f"Namespace '{NAMESPACE}' already exists.")

    for name, schema in TABLES.items():
        identifier = f"{NAMESPACE}.{name}"
        if catalog.table_exists(identifier):
            print(f"Table '{identifier}' already exists, skipping.")
            continue
        catalog.create_table(identifier=identifier, schema=schema)
        print(f"Created table '{identifier}'.")


if __name__ == "__main__":
    main()

