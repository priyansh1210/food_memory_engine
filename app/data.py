"""Query helpers for the Dash app. Caches small lookups per-process."""
from __future__ import annotations

from functools import lru_cache

import pandas as pd
from sqlalchemy import text

from common.config import get_engine


def query(sql: str) -> pd.DataFrame:
    return pd.read_sql(text(sql), get_engine())


@lru_cache(maxsize=1)
def headcount_summary() -> dict:
    df = query("""
        SELECT
            COUNT(*) FILTER (WHERE is_active) AS active,
            COUNT(*) FILTER (WHERE NOT is_active) AS exited,
            COUNT(*) AS total,
            COUNT(DISTINCT department) AS departments
        FROM analytics_marts.dim_employee
    """)
    return df.iloc[0].to_dict()


def kpi_cards() -> dict:
    summary = headcount_summary()
    avg = query("""
        SELECT
            ROUND(AVG(avg_engagement)::numeric, 2) AS avg_eng,
            ROUND(AVG(avg_satisfaction)::numeric, 2) AS avg_sat,
            ROUND(AVG(avg_rating)::numeric, 2) AS avg_rating
        FROM analytics_marts.dim_employee
        WHERE is_active = true
    """).iloc[0].to_dict()
    attrition = query("""
        SELECT
            ROUND(100.0 * SUM(has_exited)::numeric / NULLIF(COUNT(*),0), 2) AS attrition_pct
        FROM analytics_marts.fct_attrition
    """).iloc[0].to_dict()
    risk = query("""
        SELECT COUNT(*) AS n
        FROM ml.employee_risk r
        JOIN analytics_marts.dim_employee d USING (employee_id)
        WHERE d.is_active = true AND r.risk_band = 'High'
    """).iloc[0].to_dict()
    return {**summary, **avg, **attrition, "high_risk": risk["n"]}


def headcount_by_department() -> pd.DataFrame:
    return query("""
        SELECT department,
               COUNT(*) FILTER (WHERE is_active) AS active,
               COUNT(*) FILTER (WHERE NOT is_active) AS exited
        FROM analytics_marts.dim_employee
        GROUP BY 1
        ORDER BY active DESC
    """)


def attrition_by_department() -> pd.DataFrame:
    return query("""
        SELECT department,
               ROUND(100.0 * SUM(has_exited)::numeric / COUNT(*), 2) AS attrition_pct,
               COUNT(*) AS n
        FROM analytics_marts.fct_attrition
        GROUP BY 1 ORDER BY attrition_pct DESC
    """)


def risk_distribution() -> pd.DataFrame:
    return query("""
        SELECT risk_band, COUNT(*) AS n
        FROM ml.employee_risk r
        JOIN analytics_marts.dim_employee d USING (employee_id)
        WHERE d.is_active = true
        GROUP BY 1
    """)


def top_risk_employees(limit: int = 25) -> pd.DataFrame:
    return query(f"""
        SELECT d.employee_id, d.full_name, d.department, d.level,
               d.avg_engagement, d.avg_rating,
               r.attrition_risk, r.burnout_score, r.risk_band
        FROM ml.employee_risk r
        JOIN analytics_marts.dim_employee d USING (employee_id)
        WHERE d.is_active = true
        ORDER BY r.attrition_risk DESC
        LIMIT {limit}
    """)


def engagement_trend() -> pd.DataFrame:
    return query("""
        SELECT month, department, avg_engagement, avg_satisfaction, avg_nps
        FROM analytics_marts.mart_engagement
        ORDER BY month, department
    """)


def feedback_sentiment_mix() -> pd.DataFrame:
    return query("""
        SELECT sentiment_label, COUNT(*) AS n
        FROM nlp.feedback_signals
        GROUP BY 1
    """)


def feedback_topic_counts() -> pd.DataFrame:
    return query("""
        SELECT t AS topic, sentiment_label, COUNT(*) AS n
        FROM nlp.feedback_signals, unnest(topics) AS t
        GROUP BY 1, 2
        ORDER BY n DESC
    """)


def at_risk_teams() -> pd.DataFrame:
    return query("""
        SELECT manager_name, department, team_size, attrition_pct,
               avg_engagement, avg_perf_rating, is_at_risk_team
        FROM analytics_marts.mart_team_health
        ORDER BY attrition_pct DESC
    """)


def hiring_funnel() -> pd.DataFrame:
    return query("""
        SELECT department, role,
               total_applied, reached_screen, reached_interview, offers_extended, hires,
               hire_rate_pct, avg_days_to_decision
        FROM analytics_marts.mart_hiring_funnel
        ORDER BY total_applied DESC
    """)


def recent_negative_feedback(limit: int = 20) -> pd.DataFrame:
    return query(f"""
        SELECT source, source_date, employee_id, sentiment_score, topics, text
        FROM nlp.feedback_signals
        WHERE sentiment_label = 'negative'
        ORDER BY source_date DESC NULLS LAST
        LIMIT {limit}
    """)
