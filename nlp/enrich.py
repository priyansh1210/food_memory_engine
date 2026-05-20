"""
NLP enrichment for survey + exit interview free-text.

For each comment:
  - VADER sentiment (compound) → label (positive / neutral / negative)
  - Gemini-based topic classification into a fixed taxonomy

Writes results to nlp.feedback_signals (one row per source comment).
"""
from __future__ import annotations

import json
import re
import time

import pandas as pd
from sqlalchemy import text
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from common.config import get_engine
from common.llm import generate_json

ANALYZER = SentimentIntensityAnalyzer()

TOPICS = [
    "burnout",
    "manager_issues",
    "toxic_culture",
    "compensation",
    "career_growth",
    "work_life_balance",
    "recognition",
    "workload",
    "leadership",
    "team_collaboration",
    "positive",
    "other",
]


DDL = """
CREATE SCHEMA IF NOT EXISTS nlp;
DROP TABLE IF EXISTS nlp.feedback_signals;
CREATE TABLE nlp.feedback_signals (
    id SERIAL PRIMARY KEY,
    source TEXT NOT NULL,
    employee_id INT NOT NULL,
    source_date DATE,
    text TEXT,
    sentiment_score NUMERIC(5,4),
    sentiment_label TEXT,
    topics TEXT[],
    enriched_at TIMESTAMP DEFAULT now()
);
CREATE INDEX ON nlp.feedback_signals (employee_id);
CREATE INDEX ON nlp.feedback_signals (source);
"""


def sentiment_for(text_in: str) -> tuple[float, str]:
    if not text_in or not text_in.strip():
        return 0.0, "neutral"
    s = ANALYZER.polarity_scores(text_in)
    c = float(s["compound"])
    if c >= 0.2:
        label = "positive"
    elif c <= -0.2:
        label = "negative"
    else:
        label = "neutral"
    return round(c, 4), label


_TOPIC_PROMPT = """Classify the following employee feedback into one or more topics from this fixed list:
{topics}

Return ONLY a JSON object of the form: {{"topics": ["topic1", "topic2"]}}

Rules:
- Choose only topics from the list above.
- 1 to 3 topics maximum.
- If the feedback is clearly positive use "positive".
- If nothing fits, use "other".

Feedback:
\"\"\"{comment}\"\"\""""


_BATCH_PROMPT = """Classify each of the following employee feedback items into one or more topics from this fixed list:
{topics}

Return ONLY a JSON array of objects in the same order as inputs, each of the form:
{{"id": <inputrow_id>, "topics": ["topic1", "topic2"]}}

Rules:
- 1 to 3 topics maximum per item.
- Choose only topics from the list above.
- For clearly positive feedback use "positive". If nothing fits, use "other".

Inputs (JSON):
{items}
"""


def _strip_code_fences(s: str) -> str:
    s = s.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    return s


def classify_topics_batch(items: list[dict]) -> dict[int, list[str]]:
    """items: list of {"id": int, "text": str}. Returns {id: [topics]}."""
    if not items:
        return {}
    prompt = _BATCH_PROMPT.format(
        topics=", ".join(TOPICS),
        items=json.dumps(items, ensure_ascii=False),
    )
    try:
        raw = generate_json(prompt, temperature=0.0, max_tokens=2048)
        raw = _strip_code_fences(raw)
        data = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print(f"  ! topic batch failed ({e}); falling back to 'other'")
        return {it["id"]: ["other"] for it in items}
    out: dict[int, list[str]] = {}
    for row in data if isinstance(data, list) else []:
        rid = row.get("id")
        topics = [t for t in row.get("topics", []) if t in TOPICS]
        if not topics:
            topics = ["other"]
        if isinstance(rid, int):
            out[rid] = topics[:3]
    # Backfill anything Gemini skipped
    for it in items:
        out.setdefault(it["id"], ["other"])
    return out


def fetch_comments() -> pd.DataFrame:
    engine = get_engine()
    q = text("""
        select 'survey' as source, employee_id, survey_date as source_date, comment as text
        from raw.surveys
        where comment is not null and length(trim(comment)) > 0
        union all
        select 'exit' as source, employee_id, exit_date as source_date, comment as text
        from raw.exit_interviews
        where comment is not null and length(trim(comment)) > 0
    """)
    return pd.read_sql(q, engine)


def main(batch_size: int = 25) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        for stmt in DDL.strip().split(";"):
            s = stmt.strip()
            if s:
                conn.execute(text(s))

    df = fetch_comments().reset_index(drop=True)
    df["row_id"] = df.index
    print(f"Enriching {len(df)} comments…")

    # Sentiment (fast, local)
    df[["sentiment_score", "sentiment_label"]] = df["text"].apply(
        lambda t: pd.Series(sentiment_for(t))
    )

    # Topics in batches (Gemini)
    topics_map: dict[int, list[str]] = {}
    for start in range(0, len(df), batch_size):
        chunk = df.iloc[start:start + batch_size]
        items = [{"id": int(r.row_id), "text": str(r.text)[:600]} for r in chunk.itertuples()]
        result = classify_topics_batch(items)
        topics_map.update(result)
        print(f"  enriched {min(start + batch_size, len(df))} / {len(df)}")
        time.sleep(0.4)  # be gentle with free tier

    df["topics"] = df["row_id"].map(topics_map).apply(lambda v: v or ["other"])
    df["topics_pg"] = df["topics"].apply(lambda lst: "{" + ",".join(lst) + "}")

    out = df[["source", "employee_id", "source_date", "text", "sentiment_score", "sentiment_label", "topics_pg"]].rename(
        columns={"topics_pg": "topics"}
    )

    # Insert row-by-row via SQL to handle array literal cleanly
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO nlp.feedback_signals
                (source, employee_id, source_date, text, sentiment_score, sentiment_label, topics)
                VALUES (:source, :employee_id, :source_date, :text, :sentiment_score, :sentiment_label, CAST(:topics AS TEXT[]))
                """
            ),
            out.to_dict(orient="records"),
        )
    print(f"Wrote {len(out)} enriched rows to nlp.feedback_signals")


if __name__ == "__main__":
    main()
