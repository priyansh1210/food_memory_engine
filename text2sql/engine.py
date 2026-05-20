"""
Natural-language → SQL with Gemini.

Safe execution:
- read-only Postgres user would be ideal in prod; here we guard at the app layer.
- Reject queries that aren't a single SELECT.
- Wrap in a read-only transaction.
- Hard LIMIT enforcement.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import text

from common.config import get_engine
from common.llm import generate

SCHEMA_DESCRIPTION = """
You are translating English questions into PostgreSQL queries against an HR analytics warehouse.

AVAILABLE TABLES (schema-qualified):

analytics_marts.dim_employee
  - employee_id INT, full_name TEXT, email TEXT, gender TEXT, age INT,
  - department TEXT, role TEXT, level TEXT, location TEXT,
  - hire_date DATE, tenure_days INT, tenure_years NUMERIC,
  - manager_id INT, manager_name TEXT, salary_inr INT,
  - is_active BOOL, exit_date DATE,
  - avg_rating NUMERIC, n_reviews INT, latest_rating INT,
  - avg_engagement NUMERIC, avg_satisfaction NUMERIC, avg_nps NUMERIC

analytics_marts.fct_attendance_monthly
  - employee_id INT, month DATE, work_days INT,
  - total_hours NUMERIC, overtime_hours NUMERIC,
  - avg_hours_per_day NUMERIC, avg_overtime_per_day NUMERIC,
  - leave_days INT, overtime_days INT

analytics_marts.fct_attrition
  - employee_id INT, full_name TEXT, department TEXT, role TEXT, level TEXT,
  - hire_date DATE, exit_date DATE, is_active BOOL, tenure_days INT,
  - has_exited INT, exit_reason TEXT, would_recommend BOOL,
  - exit_comment TEXT, last3m_avg_ot NUMERIC

analytics_marts.mart_engagement
  - department TEXT, month DATE, n_responses INT,
  - avg_engagement NUMERIC, avg_satisfaction NUMERIC, avg_nps NUMERIC,
  - detractors INT, promoters INT

analytics_marts.mart_hiring_funnel
  - department TEXT, role TEXT, total_applied INT, reached_screen INT,
  - reached_interview INT, offers_extended INT, hires INT,
  - avg_days_to_decision NUMERIC, hire_rate_pct NUMERIC, offer_acceptance_pct NUMERIC

analytics_marts.mart_team_health
  - manager_id INT, manager_name TEXT, department TEXT,
  - team_size INT, exits INT, attrition_pct NUMERIC,
  - avg_engagement NUMERIC, avg_satisfaction NUMERIC, avg_nps NUMERIC,
  - avg_perf_rating NUMERIC, is_at_risk_team BOOL

ml.employee_risk
  - employee_id INT, attrition_risk NUMERIC (0..1), burnout_score NUMERIC (0..1),
  - risk_band TEXT ('Low'|'Medium'|'High'), generated_at TIMESTAMP

nlp.feedback_signals
  - id INT, source TEXT ('survey'|'exit'), employee_id INT, source_date DATE,
  - text TEXT, sentiment_score NUMERIC (-1..1),
  - sentiment_label TEXT ('positive'|'neutral'|'negative'),
  - topics TEXT[]   -- e.g. burnout, manager_issues, toxic_culture, compensation, etc.

RULES:
- Output ONLY a single SQL query, no commentary, no markdown fences.
- The query MUST be a SELECT. Never INSERT/UPDATE/DELETE/DROP/ALTER/CREATE.
- Always include a LIMIT (default 100) unless the user asks for a single aggregate.
- Use schema-qualified table names exactly as listed above.
- Prefer marts over raw tables.
- For "active employees" filter on is_active = true.
- For attrition/exit analysis use fct_attrition.
- For risk/burnout questions use ml.employee_risk.
- For sentiment / feedback themes use nlp.feedback_signals (note topics is a TEXT[]; use ANY()).
- Use Postgres-flavored SQL (date_trunc, ::date casts, EXTRACT, etc.).
"""

_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|VACUUM|ANALYZE)\b",
    re.IGNORECASE,
)


@dataclass
class T2SResult:
    question: str
    sql: str
    rows: list[dict]
    columns: list[str]
    error: str | None = None


def _strip_fences(sql: str) -> str:
    sql = sql.strip()
    sql = re.sub(r"^```(?:sql)?\s*", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\s*```\s*$", "", sql)
    return sql.strip().rstrip(";").strip()


def _enforce_limit(sql: str, default_limit: int = 100) -> str:
    # If no LIMIT and the outer statement is a SELECT, append one.
    if re.search(r"\blimit\s+\d+\b", sql, re.IGNORECASE):
        return sql
    return f"{sql}\nLIMIT {default_limit}"


def validate_sql(sql: str) -> str | None:
    """Returns error message string, or None if OK."""
    if not sql:
        return "Empty SQL"
    if _FORBIDDEN.search(sql):
        return "Only SELECT statements are allowed."
    # Allow CTEs starting with WITH, but ensure no semicolons / multi-statements
    if ";" in sql.strip().rstrip(";"):
        return "Multiple statements are not allowed."
    first_keyword = re.match(r"\s*(\w+)", sql, re.IGNORECASE)
    if not first_keyword:
        return "Could not parse SQL."
    head = first_keyword.group(1).upper()
    if head not in ("SELECT", "WITH"):
        return f"Only SELECT/WITH queries allowed (got {head})."
    return None


def nl_to_sql(question: str) -> str:
    sql_raw = generate(
        prompt=f"User question: {question}",
        system=SCHEMA_DESCRIPTION,
        temperature=0.0,
        max_tokens=600,
    )
    sql = _strip_fences(sql_raw)
    sql = _enforce_limit(sql, default_limit=100)
    return sql


def run_query(sql: str) -> tuple[list[dict], list[str]]:
    engine = get_engine()
    with engine.connect() as conn:
        conn = conn.execution_options(postgresql_readonly=True)
        df = pd.read_sql(text(sql), conn)
    # Convert any non-JSON-friendly types
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")
    return df.to_dict(orient="records"), df.columns.tolist()


def ask(question: str) -> T2SResult:
    try:
        sql = nl_to_sql(question)
    except Exception as e:  # noqa: BLE001
        return T2SResult(question=question, sql="", rows=[], columns=[], error=f"LLM error: {e}")

    err = validate_sql(sql)
    if err:
        return T2SResult(question=question, sql=sql, rows=[], columns=[], error=err)
    try:
        rows, cols = run_query(sql)
    except Exception as e:  # noqa: BLE001
        return T2SResult(question=question, sql=sql, rows=[], columns=[], error=f"SQL error: {e}")
    return T2SResult(question=question, sql=sql, rows=rows, columns=cols)


if __name__ == "__main__":
    # Tiny CLI for smoke-testing
    import sys
    q = " ".join(sys.argv[1:]) or "Which 5 departments have the highest attrition rate?"
    res = ask(q)
    print(f"Q: {res.question}")
    print(f"\nSQL:\n{res.sql}\n")
    if res.error:
        print(f"ERROR: {res.error}")
    else:
        print(f"Columns: {res.columns}")
        for r in res.rows[:10]:
            print(r)
