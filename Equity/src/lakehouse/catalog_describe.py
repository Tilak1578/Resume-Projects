"""Day 5 deliverable check: confirm the catalog can list and describe all three tables.

Usage:
    python src/lakehouse/catalog_describe.py
"""
from pyiceberg.catalog import load_catalog
from catalog_setup import CATALOG_CONFIG, CATALOG_NAME, NAMESPACE  # reuse Step 3's config

catalog = load_catalog(CATALOG_NAME, **CATALOG_CONFIG)

print("Namespaces:", catalog.list_namespaces())
print("Tables in namespace:", catalog.list_tables(NAMESPACE))

for identifier in catalog.list_tables(NAMESPACE):
    table = catalog.load_table(identifier)
    print(f"\n--- {identifier} ---")
    print(table.schema())