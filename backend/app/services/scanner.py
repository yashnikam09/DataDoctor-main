from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from app.core.config import settings


def _json_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _quote(engine: Engine, name: str) -> str:
    return engine.dialect.identifier_preparer.quote(name)


def scan_database(database_url: str) -> dict[str, Any]:
    """Collect metadata plus bounded data-quality evidence from a PostgreSQL target."""
    engine = create_engine(database_url, pool_pre_ping=True, connect_args={"options": f"-c statement_timeout={settings.query_timeout_seconds * 1000}"})
    inspector = inspect(engine)
    tables: list[dict[str, Any]] = []
    relationships: list[dict[str, str]] = []
    findings: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc)

    try:
        with engine.connect() as connection:
            for table_name in inspector.get_table_names(schema="public"):
                quoted_table = _quote(engine, table_name)
                columns = inspector.get_columns(table_name, schema="public")
                foreign_keys = inspector.get_foreign_keys(table_name, schema="public")
                comment = inspector.get_table_comment(table_name, schema="public").get("text")
                row_count = connection.execute(text(f"SELECT COUNT(*) FROM {quoted_table}")).scalar_one()
                column_data: list[dict[str, Any]] = []

                if not comment:
                    findings.append(_finding("missing_description", "low", table_name, "Table has no business description.", "Add a table description for people and AI systems."))

                for column in columns:
                    name = column["name"]
                    quoted_column = _quote(engine, name)
                    nullable = column.get("nullable", True)
                    null_count = connection.execute(text(f"SELECT COUNT(*) FROM {quoted_table} WHERE {quoted_column} IS NULL")).scalar_one()
                    null_rate = round((null_count / row_count) * 100, 1) if row_count else 0
                    values: list[Any] = []
                    if row_count and ("CHAR" in str(column["type"]).upper() or "TEXT" in str(column["type"]).upper() or name in {"status", "currency"}):
                        rows = connection.execute(text(f"SELECT {quoted_column}, COUNT(*) AS count FROM {quoted_table} WHERE {quoted_column} IS NOT NULL GROUP BY {quoted_column} ORDER BY count DESC LIMIT 8")).all()
                        values = [{"value": _json_value(row[0]), "count": row[1]} for row in rows]
                    column_data.append({"name": name, "type": str(column["type"]), "nullable": nullable, "null_count": null_count, "null_rate": null_rate, "distinct_values": values, "description": column.get("comment")})
                    if null_rate >= 10:
                        findings.append(_finding("null_heavy", "high" if name == "status" else "medium", f"{table_name}.{name}", f"{null_rate}% of values are NULL.", "Define whether missing values are valid, then backfill or enforce a constraint."))

                for fk in foreign_keys:
                    for local, remote in zip(fk["constrained_columns"], fk["referred_columns"]):
                        relationships.append({"from": f"{table_name}.{local}", "to": f"{fk['referred_table']}.{remote}", "meaning": _relationship_meaning(local)})

                # Candidate duplicate detection on likely natural keys only.
                for column in column_data:
                    if column["name"] in {"email", "sku"}:
                        qcol = _quote(engine, column["name"])
                        duplicate_groups = connection.execute(text(f"SELECT COUNT(*) FROM (SELECT {qcol} FROM {quoted_table} WHERE {qcol} IS NOT NULL GROUP BY {qcol} HAVING COUNT(*) > 1) duplicates")).scalar_one()
                        if duplicate_groups:
                            findings.append(_finding("duplicate_records", "medium", f"{table_name}.{column['name']}", f"{duplicate_groups} duplicate value group(s) found.", "Review duplicate records and add a uniqueness constraint if appropriate."))

                timestamp_columns = [c["name"] for c in columns if any(token in c["name"].lower() for token in ("created_at", "updated_at", "recorded_at", "date"))]
                for timestamp_column in timestamp_columns:
                    latest = connection.execute(text(f"SELECT MAX({_quote(engine, timestamp_column)}) FROM {quoted_table}")).scalar_one()
                    if latest and hasattr(latest, "tzinfo"):
                        age_days = (now - latest.astimezone(timezone.utc)).days
                        if age_days > 120:
                            findings.append(_finding("stale_table", "medium", table_name, f"Latest {timestamp_column} is {age_days} days old.", "Confirm whether this data source is still maintained."))
                            break

                tables.append({"name": table_name, "description": comment, "row_count": row_count, "columns": column_data})
    finally:
        engine.dispose()

    return {"tables": tables, "relationships": relationships, "findings": findings}


def _relationship_meaning(column: str) -> str:
    if column.endswith("_id"):
        return f"Identifies the related {column.removesuffix('_id')}"
    return "Links related records"


def _finding(kind: str, severity: str, subject: str, evidence: str, recommendation: str) -> dict[str, str]:
    return {"kind": kind, "severity": severity, "subject": subject, "evidence": evidence, "recommendation": recommendation}
