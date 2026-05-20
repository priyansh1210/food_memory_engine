"""Feature engineering for attrition + burnout models. Reads from marts."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import text

from common.config import get_engine

FEATURE_COLS = [
    "tenure_years",
    "age",
    "salary_inr",
    "avg_rating",
    "n_reviews",
    "avg_engagement",
    "avg_satisfaction",
    "avg_nps",
    "last3m_avg_ot",
    "department",
    "level",
    "location",
    "gender",
]

CATEGORICAL = {"department", "level", "location", "gender"}


def load_features() -> pd.DataFrame:
    """Join dim_employee + fct_attrition to get per-employee features + label."""
    engine = get_engine()
    q = text("""
        select
            d.employee_id,
            d.tenure_years,
            d.age,
            d.salary_inr,
            d.avg_rating,
            d.n_reviews,
            coalesce(d.avg_engagement, 5.5) as avg_engagement,
            coalesce(d.avg_satisfaction, 5.5) as avg_satisfaction,
            coalesce(d.avg_nps, 0) as avg_nps,
            coalesce(a.last3m_avg_ot, 0) as last3m_avg_ot,
            d.department,
            d.level,
            d.location,
            d.gender,
            a.has_exited
        from analytics_marts.dim_employee d
        left join analytics_marts.fct_attrition a using (employee_id)
    """)
    return pd.read_sql(q, engine)


def burnout_score(row: pd.Series) -> float:
    """
    Hybrid rule-based burnout score in [0, 1].
    Inputs: avg_engagement (1-10), avg_satisfaction (1-10), last3m_avg_ot, n_reviews
    Higher = more at risk.
    """
    eng = row.get("avg_engagement", 5.5) or 5.5
    sat = row.get("avg_satisfaction", 5.5) or 5.5
    ot = row.get("last3m_avg_ot", 0) or 0
    # Normalize each driver to 0..1 risk
    eng_risk = max(0, (7 - eng) / 6)         # below 7 = increasing risk
    sat_risk = max(0, (7 - sat) / 6)
    ot_risk = min(1, ot / 4.0)                # 4h avg daily OT = max risk
    # Weighted blend
    score = 0.35 * eng_risk + 0.25 * sat_risk + 0.40 * ot_risk
    return round(min(1.0, max(0.0, float(score))), 3)
