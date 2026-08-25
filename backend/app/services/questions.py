from __future__ import annotations

import re
from datetime import date
from typing import Any

from sqlalchemy import create_engine, text

from app.services.llm import enrich_with_llm


READ_ONLY = re.compile(r"^\s*select\b", re.IGNORECASE | re.DOTALL)
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|grant|revoke|truncate|copy|call)\b|;.+", re.IGNORECASE | re.DOTALL)


def validate_read_only_sql(sql: str) -> bool:
    return bool(READ_ONLY.match(sql)) and not bool(FORBIDDEN.search(sql))


def analyze_question(question: str, scan: dict[str, Any], database_url: str) -> dict[str, Any]:
    normalized = question.lower()
    if any(word in normalized for word in ("revenue", "sales", "earned", "spend", "completed-order")):
        result = _revenue_answer(question, scan, database_url)
    else:
        result = {
            "answer": "I cannot answer this safely from the available curated context yet.",
            "verdict": "INSUFFICIENT CONTEXT", "confidence": 35,
            "sql": None,
            "context_used": ["Schema and quality scan"],
            "warnings": ["No approved business definition or deterministic analysis exists for this question."],
        }
    result["llm_explanation"] = enrich_with_llm(question, result)
    result["llm_used"] = bool(result["llm_explanation"])
    return result


def _revenue_answer(question: str, scan: dict[str, Any], database_url: str) -> dict[str, Any]:
    sql = "SELECT COALESCE(SUM(total_amount), 0) AS revenue FROM orders WHERE status = 'completed' AND order_date >= date_trunc('month', CURRENT_DATE) - INTERVAL '1 month' AND order_date < date_trunc('month', CURRENT_DATE)"
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            revenue = connection.execute(text(sql)).scalar_one()
    finally:
        engine.dispose()
    status_finding = next((f for f in scan["findings"] if f["subject"] == "orders.status" and f["kind"] == "null_heavy"), None)
    warnings = ["“Revenue” is not formally defined in the source database."]
    if status_finding:
        warnings.insert(0, status_finding["evidence"] + " Orders with missing status are excluded.")
    return {
        "answer": f"Suggested completed-order revenue for last month is ${float(revenue):,.2f}.",
        "verdict": "PARTIALLY TRUSTWORTHY", "confidence": 87 if status_finding else 92,
        "sql": sql,
        "context_used": ["orders.total_amount: monetary order total", "orders.order_date: order timestamp", "orders.status: lifecycle status", "Completed-order revenue definition"],
        "warnings": warnings,
        "suggested_definition": "Revenue = SUM(total_amount) WHERE status = 'completed'",
    }


_REVENUE_VARIANTS = [
    "What was our revenue last month?", "How much did we earn last month?", "What is our revenue?",
    "Show completed-order revenue.", "Calculate monthly sales.", "What did customers spend last month?",
    "How much revenue came from orders?", "Give me last month's completed sales.",
    "What is total revenue for the previous month?", "Can I see our recent revenue?",
]
_CONTEXT_GAPS = [
    "Which marketing campaign has the highest ROI?", "What is customer lifetime value?",
    "Which products are returned most often?", "What is our net revenue after refunds?",
    "Which customers are likely to churn?", "What is inventory turnover?",
    "How many active subscriptions do we have?", "Which channel acquired the best customers?",
    "What is average shipping time?", "Which city has the highest conversion?",
    "How much tax did we collect?", "What is our gross margin?",
    "Which support agents resolve tickets fastest?", "What discount codes drive sales?",
    "How many users visited yesterday?", "What is the refund rate?",
    "Which warehouses are delayed?", "What is our cost of goods sold?",
    "How many carts were abandoned?", "What is the customer acquisition cost?",
]
EVALUATION_QUESTIONS = [
    {"question": question, "expected_tables": ["orders"], "expected_verdict": "PARTIALLY TRUSTWORTHY"}
    for question in _REVENUE_VARIANTS
] + [
    {"question": question, "expected_tables": [], "expected_verdict": "INSUFFICIENT CONTEXT"}
    for question in _CONTEXT_GAPS
]
