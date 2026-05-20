"""
Talent Review Agent.

A multi-step agent that prepares a talent review packet for a given employee.
Steps:
  1. fetch_profile      - basic employee facts from dim_employee
  2. fetch_performance  - review history + average rating
  3. fetch_risk         - attrition + burnout scores from ml.employee_risk
  4. fetch_feedback     - recent sentiment + topics from nlp.feedback_signals
  5. synthesize         - Gemini draft of a manager-ready summary with recommendation

The "agent" pattern: each step appends evidence to a TalentReviewContext
object. The final LLM call sees structured tool output, not raw SQL — same
idea as classic tool-using agents but kept dependency-free.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any

import pandas as pd
from sqlalchemy import text

from common.config import get_engine
from common.llm import generate


@dataclass
class TalentReviewContext:
    employee_id: int
    profile: dict[str, Any] = field(default_factory=dict)
    performance: dict[str, Any] = field(default_factory=dict)
    risk: dict[str, Any] = field(default_factory=dict)
    feedback: dict[str, Any] = field(default_factory=dict)
    summary: str = ""


def _q1(sql: str, **params: Any) -> dict[str, Any]:
    engine = get_engine()
    with engine.connect() as conn:
        row = conn.execute(text(sql), params).mappings().first()
    return dict(row) if row else {}


def _qall(sql: str, **params: Any) -> list[dict[str, Any]]:
    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]


def fetch_profile(ctx: TalentReviewContext) -> None:
    ctx.profile = _q1(
        """
        SELECT employee_id, full_name, department, role, level, location,
               hire_date, tenure_years, manager_name, salary_inr, is_active
        FROM analytics_marts.dim_employee
        WHERE employee_id = :eid
        """,
        eid=ctx.employee_id,
    )


def fetch_performance(ctx: TalentReviewContext) -> None:
    reviews = _qall(
        """
        SELECT review_date, rating, promotion_recommended, comments
        FROM analytics_stg.stg_performance_reviews
        WHERE employee_id = :eid
        ORDER BY review_date DESC
        """,
        eid=ctx.employee_id,
    )
    summary = _q1(
        """
        SELECT avg_rating, n_reviews, latest_rating, avg_engagement, avg_satisfaction
        FROM analytics_marts.dim_employee
        WHERE employee_id = :eid
        """,
        eid=ctx.employee_id,
    )
    ctx.performance = {"reviews": reviews, **summary}


def fetch_risk(ctx: TalentReviewContext) -> None:
    ctx.risk = _q1(
        """
        SELECT attrition_risk, burnout_score, risk_band
        FROM ml.employee_risk
        WHERE employee_id = :eid
        """,
        eid=ctx.employee_id,
    )


def fetch_feedback(ctx: TalentReviewContext) -> None:
    rows = _qall(
        """
        SELECT source, source_date, sentiment_label, sentiment_score, topics, text
        FROM nlp.feedback_signals
        WHERE employee_id = :eid
        ORDER BY source_date DESC NULLS LAST
        LIMIT 5
        """,
        eid=ctx.employee_id,
    )
    ctx.feedback = {"items": rows, "count": len(rows)}


SYNTH_SYSTEM = """You are an HR Business Partner preparing a talent review packet.

You are given structured evidence (profile, performance, attrition/burnout risk, feedback themes).
Produce a manager-ready summary in this exact markdown structure:

## Talent Review — {Name}

**Snapshot:** one-line tenure/role/level/department.

**Performance trajectory:** 2-3 sentences using actual ratings and direction (rising / stable / declining).

**Risk signals:** mention attrition risk band, burnout score, and any concerning feedback themes (e.g. burnout, manager_issues, toxic_culture). If clean, say so.

**Recommendation:** ONE of — `Promotion-ready` / `Watch — high performer` / `Retention risk — intervene` / `Steady contributor` / `Performance concern`. One sentence justification.

**Suggested actions for manager:** 2-4 specific, actionable bullets (e.g. "schedule comp review", "discuss workload Tue 1:1", "nominate for promo packet H2").

Keep total under 200 words. Be specific to the data — do not generalize."""


def synthesize(ctx: TalentReviewContext) -> None:
    payload = {
        "profile": ctx.profile,
        "performance": ctx.performance,
        "risk": ctx.risk,
        "feedback": ctx.feedback,
    }

    def _default(o: Any) -> Any:
        try:
            import datetime as dt
            if isinstance(o, (dt.date, dt.datetime)):
                return o.isoformat()
        except Exception:
            pass
        return str(o)

    prompt = "Evidence (JSON):\n" + json.dumps(payload, default=_default, indent=2)
    ctx.summary = generate(prompt, system=SYNTH_SYSTEM, temperature=0.2, max_tokens=600)


def run(employee_id: int) -> TalentReviewContext:
    ctx = TalentReviewContext(employee_id=employee_id)
    for step in (fetch_profile, fetch_performance, fetch_risk, fetch_feedback, synthesize):
        step(ctx)
    return ctx


if __name__ == "__main__":
    import sys
    eid = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    res = run(eid)
    print(res.summary)
    print("\n--- Evidence ---")
    print(json.dumps(asdict(res), default=str, indent=2)[:1500] + "…")
