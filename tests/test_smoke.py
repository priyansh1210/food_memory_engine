"""Smoke tests — run AFTER `make build` to verify the pipeline produced data."""
from __future__ import annotations

import pytest
from sqlalchemy import text

from common.config import get_engine


def _count(sql: str) -> int:
    with get_engine().connect() as conn:
        return int(conn.execute(text(sql)).scalar() or 0)


def test_raw_loaded():
    assert _count("SELECT COUNT(*) FROM raw.employees") > 0
    assert _count("SELECT COUNT(*) FROM raw.attendance") > 0
    assert _count("SELECT COUNT(*) FROM raw.surveys") > 0


def test_marts_built():
    assert _count("SELECT COUNT(*) FROM analytics_marts.dim_employee") > 0
    assert _count("SELECT COUNT(*) FROM analytics_marts.fct_attrition") > 0
    assert _count("SELECT COUNT(*) FROM analytics_marts.mart_engagement") > 0


def test_ml_predictions():
    assert _count("SELECT COUNT(*) FROM ml.employee_risk") > 0


def test_nlp_signals():
    assert _count("SELECT COUNT(*) FROM nlp.feedback_signals") > 0


@pytest.mark.skip(reason="hits Gemini API — run manually with GOOGLE_API_KEY")
def test_text2sql_smoke():
    from text2sql.engine import ask
    res = ask("How many active employees do we have?")
    assert res.error is None, res.error
    assert res.rows
