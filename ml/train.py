"""Train attrition classifier. Saves pipeline + feature meta as artifacts."""
from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.features import CATEGORICAL, FEATURE_COLS, load_features

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)


def build_pipeline() -> Pipeline:
    numeric = [c for c in FEATURE_COLS if c not in CATEGORICAL]
    categorical = [c for c in FEATURE_COLS if c in CATEGORICAL]
    pre = ColumnTransformer([
        ("num", StandardScaler(), numeric),
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
    ])
    clf = RandomForestClassifier(
        n_estimators=300,
        max_depth=10,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    return Pipeline([("pre", pre), ("clf", clf)])


def main() -> None:
    df = load_features()
    print(f"Loaded {len(df)} employees from warehouse")
    df = df.dropna(subset=["has_exited"])
    df["has_exited"] = df["has_exited"].astype(int)

    X = df[FEATURE_COLS]
    y = df["has_exited"]

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
    pipe = build_pipeline()
    pipe.fit(X_tr, y_tr)

    probas = pipe.predict_proba(X_te)[:, 1]
    preds = pipe.predict(X_te)
    auc = roc_auc_score(y_te, probas)
    report = classification_report(y_te, preds, target_names=["stayed", "exited"], output_dict=True)
    print(f"\nROC-AUC: {auc:.3f}")
    print(classification_report(y_te, preds, target_names=["stayed", "exited"]))

    # Save artifacts
    joblib.dump(pipe, ARTIFACTS_DIR / "attrition_model.pkl")
    meta = {
        "roc_auc": float(auc),
        "report": report,
        "feature_cols": FEATURE_COLS,
        "categorical": list(CATEGORICAL),
        "n_train": len(X_tr),
        "n_test": len(X_te),
        "n_positive_train": int(y_tr.sum()),
    }
    (ARTIFACTS_DIR / "attrition_meta.json").write_text(json.dumps(meta, indent=2))
    print(f"\nSaved model + meta to {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
