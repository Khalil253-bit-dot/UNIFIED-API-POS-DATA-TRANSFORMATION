# etl_core.py
import hashlib
import json
import datetime

from ingestion import fetch_items, fetch_orders_soap
from models import Session, UnifiedRecord

SKU_PREFIX = "SPTBG-"


def transform_sku_id(value):
    """Convert a source SKU ID to the prefixed string used by the unified DB."""
    if value is None:
        raise ValueError("A source record is missing its sku_id.")
    sku_id = str(value).strip()
    return sku_id if sku_id.startswith(SKU_PREFIX) else f"{SKU_PREFIX}{sku_id}"


def normalize_item(item):
    return {
        "source_type": "items",
        "sku_id": transform_sku_id(item.get("id")),
        "sku_name": item.get("name"),
        "quantity": item.get("quantity_on_hand"),
        "unit_price": float(item.get("price")),
        "total_price": float(item.get("price")),
        "currency": item.get("currency"),
        "status": "available",
        "transaction_date": datetime.datetime.fromisoformat(item.get("created")),
        "raw_payload_hash": hashlib.md5(
            json.dumps(item, sort_keys=True).encode()
        ).hexdigest(),
    }


def normalize_order(order):
    try:
        txn_date = (
            datetime.datetime.fromisoformat(order.get("transaction_date", ""))
            if order.get("transaction_date")
            else None
        )
    except ValueError:
        txn_date = None

    return {
        "source_type": "orders",
        "sku_id": transform_sku_id(order.get("sku_id")),
        "sku_name": order.get("sku_name", ""),
        "quantity": int(order.get("quantity", 0)),
        "unit_price": float(order.get("unit_price", 0.0)),
        "total_price": float(order.get("total_price", 0.0)),
        "currency": order.get("currency", "USD"),
        "status": order.get("status", "unknown"),
        "transaction_date": txn_date,
        "raw_payload_hash": hashlib.md5(
            json.dumps(order, sort_keys=True).encode()
        ).hexdigest(),
    }


def load_to_db(records):
    session = Session()
    try:
        for payload in records:
            session.add(UnifiedRecord(**payload))
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def run_etl():
    print("--- Starting ETL Pipeline ---")
    items = fetch_items()
    item_records = [normalize_item(item) for item in items]

    orders = fetch_orders_soap()
    order_records = [normalize_order(order) for order in orders]

    print("Loading to relational model...")
    load_to_db(item_records + order_records)
    print("--- ETL Pipeline Complete ---\\n")
