from __future__ import annotations

from typing import Any


def build_context(scan: dict[str, Any]) -> list[dict[str, Any]]:
    """Create transparent, conservative descriptions from the inspected schema."""
    context = []
    for table in scan["tables"]:
        columns = []
        for column in table["columns"]:
            columns.append({
                "name": column["name"],
                "description": column["description"] or infer_column_description(table["name"], column["name"]),
                "source": "database comment" if column["description"] else "schema inference",
            })
        context.append({"table": table["name"], "description": table["description"] or infer_table_description(table["name"]), "columns": columns})
    return context


def infer_table_description(table: str) -> str:
    names = {
        "orders": "Records customer purchase orders.", "customers": "Records customer accounts.",
        "products": "Catalog of products available for sale.", "order_items": "Line items belonging to purchase orders.",
        "payments": "Payment attempts or outcomes for orders.", "inventory_snapshots": "Point-in-time inventory quantities.",
    }
    return names.get(table, f"Records related to {table.replace('_', ' ')}.")


def infer_column_description(table: str, column: str) -> str:
    if column.endswith("_id"):
        return f"Identifier of the related {column.removesuffix('_id')} record."
    terms = {"status": "Current lifecycle status; its business semantics must be confirmed.", "total_amount": "Monetary amount associated with this record.", "order_date": "Date and time the order was placed.", "created_at": "Date and time this record was created.", "recorded_at": "Date and time this snapshot was recorded."}
    return terms.get(column, f"{column.replace('_', ' ').capitalize()} for this {table.removesuffix('s')} record.")
