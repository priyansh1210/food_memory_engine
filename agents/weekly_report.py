"""Auto-generate a weekly HR insights report (markdown) using SQL + Gemini synthesis."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from common.config import get_engine
from common.llm import generate

REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _df(sql: str) -> pd.DataFrame:
    return pd.read_sql(text(sql), get_engine())


def gather() -> dict[str, pd.DataFrame]:
    return {
        "headcount_by_dept": _df("""
            SELECT department,
                   COUNT(*) FILTER (WHERE is_active) AS active,
                   COUNT(*) FILTER (WHERE NOT is_active) AS exited
            FROM analytics_marts.dim_employee
            GROUP BY 1 ORDER BY active DESC
        """),
        "top_attrition_depts": _df("""
            SELECT department,
                   ROUND(100.0 * SUM(has_exited) / COUNT(*), 2) AS attrition_pct,
                   COUNT(*) AS n
            FROM analytics_marts.fct_attrition
            GROUP BY 1
            ORDER BY attrition_pct DESC
            LIMIT 5
        """),
        "high_risk_employees": _df("""
            SELECT d.employee_id, d.full_name, d.department, d.level,
                   r.attrition_risk, r.burnout_score, r.risk_band
            FROM ml.employee_risk r
            JOIN analytics_marts.dim_employee d USING (employee_id)
            WHERE d.is_active = true AND r.risk_band = 'High'
            ORDER BY r.attrition_risk DESC
            LIMIT 10
        """),
        "exit_reasons": _df("""
            SELECT primary_reason, COUNT(*) AS n
            FROM raw.exit_interviews
            GROUP BY 1 ORDER BY n DESC
        """),
        "negative_feedback_themes": _df("""
            SELECT t AS topic, COUNT(*) AS n
            FROM nlp.feedback_signals, unnest(topics) AS t
            WHERE sentiment_label = 'negative'
            GROUP BY 1 ORDER BY n DESC LIMIT 7
        """),
        "at_risk_teams": _df("""
            SELECT manager_name, department, team_size, attrition_pct,
                   avg_engagement, avg_perf_rating
            FROM analytics_marts.mart_team_health
            WHERE is_at_risk_team = true
            ORDER BY attrition_pct DESC LIMIT 10
        """),
        "hiring_funnel": _df("""
            SELECT department, hires, total_applied, hire_rate_pct, avg_days_to_decision
            FROM analytics_marts.mart_hiring_funnel
            ORDER BY hires DESC LIMIT 10
        """),
    }


REPORT_SYSTEM = """You are a Chief People Officer's analyst. Write a crisp executive weekly HR report.

Structure:
# Weekly HR Intelligence Report — <date>

## Headlines
3-5 bullet headlines: the most important things leadership must know this week.

## Attrition & Retention
What is happening, where, and why. Use specific numbers from the data.

## Team Health
Call out at-risk teams by manager name.

## Voice of Employee
Top negative themes from sentiment-tagged feedback. What are people complaining about?

## Hiring
Where the funnel is healthy vs stuck.

## Recommendations
3-4 specific actions for HRBPs / leadership next week.

Tone: factual, concise, decision-oriented. Quote numbers. Never invent data not in the inputs.
"""


def build_report() -> str:
    tables = gather()
    pieces: list[str] = []
    for name, df in tables.items():
        pieces.append(f"### {name}\n{df.to_markdown(index=False) if not df.empty else '(no data)'}")
    data_md = "\n\n".join(pieces)
    prompt = (
        f"As of {date.today().isoformat()}, here is this week's HR data:\n\n{data_md}\n\n"
        "Write the report following the structure in the system instructions."
    )
    return generate(prompt, system=REPORT_SYSTEM, temperature=0.2, max_tokens=1800)


def main() -> None:
    md = build_report()
    out = REPORTS_DIR / f"hr_report_{date.today().isoformat()}.md"
    out.write_text(md, encoding="utf-8")
    print(f"Wrote {out}")
    print("\n--- preview ---\n")
    print(md[:1200] + ("…" if len(md) > 1200 else ""))


if __name__ == "__main__":
    main()
