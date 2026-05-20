"""Batch-predict attrition + burnout for ALL active employees. Persist to DB."""
from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy import text

from common.config import get_engine
from ml.features import FEATURE_COLS, burnout_score, load_features

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"

PREDICTIONS_DDL = """
CREATE SCHEMA IF NOT EXISTS ml;
DROP TABLE IF EXISTS ml.employee_risk;
CREATE TABLE ml.employee_risk (
    employee_id INT PRIMARY KEY,
    attrition_risk NUMERIC(5,4),
    burnout_score NUMERIC(5,4),
    risk_band TEXT,
    generated_at TIMESTAMP DEFAULT now()
);
"""


def band(p: float) -> str:
    if p >= 0.65:
        return "High"
    if p >= 0.35:
        return "Medium"
    return "Low"


def main() -> None:
    model_path = ARTIFACTS_DIR / "attrition_model.pkl"
    if not model_path.exists():
        raise SystemExit("No trained model found. Run `python -m ml.train` first.")
    pipe = joblib.load(model_path)

    df = load_features()
    X = df[FEATURE_COLS]
    df["attrition_risk"] = pipe.predict_proba(X)[:, 1]
    df["burnout_score"] = df.apply(burnout_score, axis=1)
    df["risk_band"] = df["attrition_risk"].apply(band)

    out = df[["employee_id", "attrition_risk", "burnout_score", "risk_band"]]

    engine = get_engine()
    with engine.begin() as conn:
        for stmt in PREDICTIONS_DDL.strip().split(";"):
            s = stmt.strip()
            if s:
                conn.execute(text(s))
    out.to_sql("employee_risk", engine, schema="ml", if_exists="append", index=False, method="multi", chunksize=2000)
    print(f"Wrote {len(out)} risk predictions to ml.employee_risk")
    print("\nTop 10 highest attrition risk:")
    top = (
        df.sort_values("attrition_risk", ascending=False)
        .head(10)[["employee_id", "department", "level", "attrition_risk", "burnout_score"]]
    )
    print(top.to_string(index=False))


if __name__ == "__main__":
    main()
