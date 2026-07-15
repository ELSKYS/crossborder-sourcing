"""Lightweight column add for existing SQLite/Postgres tables (no Alembic)."""

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


# column_name -> SQL type fragment (portable-ish)
NEW_COLUMNS: list[tuple[str, str]] = [
    ("company_name", "VARCHAR(200)"),
    ("company_country", "VARCHAR(100)"),
    ("company_city", "VARCHAR(100)"),
    ("job_title", "VARCHAR(100)"),
    ("product_category", "VARCHAR(100)"),
    ("target_market", "VARCHAR(200)"),
    ("moq_note", "VARCHAR(200)"),
    ("target_unit_price", "VARCHAR(100)"),
    ("service_types", "VARCHAR(500)"),
    ("preferred_cities", "VARCHAR(300)"),
    ("known_suppliers", "TEXT"),
    ("visit_requirements", "TEXT"),
    ("video_requirements", "TEXT"),
    ("timeline", "VARCHAR(200)"),
    ("language", "VARCHAR(50)"),
    ("deliverable_links", "TEXT"),
]


def ensure_schema(engine: Engine) -> None:
    insp = inspect(engine)
    if "demand_orders" not in insp.get_table_names():
        return
    existing = {c["name"] for c in insp.get_columns("demand_orders")}
    with engine.begin() as conn:
        for col, col_type in NEW_COLUMNS:
            if col in existing:
                continue
            conn.execute(text(f"ALTER TABLE demand_orders ADD COLUMN {col} {col_type}"))
