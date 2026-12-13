"""
retrain.py -- Door 3: Grandmaster (NASA Kepler)

Standalone demo of the period-matching principle from Autofit session d3b7f8.
Shows the core signal (period_match feature) that drove an 8.7% log-loss
improvement. This is a simplified version of Experiment 016 (global_partner_label),
which uses BallTree spatial search, epoch alignment, and harmonic ratios via
the Autofit framework. Scores here will differ from the cross-validated Autofit
scores (baseline 0.2976, best 0.2720) since this uses a single 80/20 split.

To reproduce the exact CV scores: `autofit retrain d3b7f8` (requires TABPFN_TOKEN).

Usage:
    python 01_download.py    # once, downloads kepler_koi.csv from NASA API
    python retrain.py        # trains + evaluates on 80/20 split

Output:
    results/retrain_scores.txt
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.metrics import log_loss
from sklearn.preprocessing import LabelEncoder
from tabpfn_client import TabPFNClassifier

DATA_DIR = Path(__file__).parent / "data"
RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# Columns that directly encode the false-positive verdict -- drop to avoid leakage
DROP_FLAG_COLS = [
    "koi_fpflag_nt", "koi_fpflag_ss", "koi_fpflag_co", "koi_fpflag_ec",
    "koi_score", "koi_pdisposition",
]

FEATURE_COLS = [
    "koi_period", "koi_time0bk", "koi_impact", "koi_duration",
    "koi_depth", "koi_prad", "koi_teq", "koi_insol",
    "koi_model_snr", "koi_tce_plnt_num", "koi_steff", "koi_slogg",
    "koi_srad", "koi_kepmag",
    "ra", "dec",
]


def add_period_match_feature(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each KOI: does any other KOI share the same orbital period (within 1%)?
    This is the core of NASA's ephemeris contamination check -- the signal
    Autofit session d3b7f8 discovered in experiment 016 (global_partner_label).
    """
    periods = df["koi_period"].fillna(0).values
    has_match = np.zeros(len(df), dtype=int)

    for i, p in enumerate(periods):
        if p <= 0:
            continue
        ratio = np.abs(periods - p) / p
        ratio[i] = 1.0  # exclude self
        if (ratio < 0.01).any():
            has_match[i] = 1

    df = df.copy()
    df["period_match"] = has_match
    return df


def main():
    csv = DATA_DIR / "kepler_koi.csv"
    if not csv.exists():
        raise FileNotFoundError("Run 01_download.py first.")

    df = pd.read_csv(csv, comment="#")
    df = df[df["koi_disposition"].isin(["CONFIRMED", "FALSE POSITIVE"])].copy()
    df = df.drop(columns=[c for c in DROP_FLAG_COLS if c in df.columns])
    df = add_period_match_feature(df)

    feature_cols = [c for c in FEATURE_COLS + ["period_match"] if c in df.columns]
    X = df[feature_cols].fillna(df[feature_cols].median()).values
    le = LabelEncoder()
    y = le.fit_transform(df["koi_disposition"].values)

    # Stratified 80/20 split
    sss = StratifiedShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    tr_idx, te_idx = next(sss.split(X, y))
    X_tr, X_te = X[tr_idx], X[te_idx]
    y_tr, y_te = y[tr_idx], y[te_idx]

    print(f"Train: {len(X_tr):,}  Test: {len(X_te):,}")
    print(f"period_match positive rate (train): "
          f"{df.iloc[tr_idx]['period_match'].mean():.1%}")

    # Baseline: TabPFN-4 without period_match feature
    X_tr_base, X_te_base = X_tr[:, :-1], X_te[:, :-1]
    clf_base = TabPFNClassifier(model_path="v4_default", random_state=42)
    clf_base.fit(X_tr_base, y_tr)
    ll_base = log_loss(y_te, clf_base.predict_proba(X_te_base))

    # With period_match feature (simplified demo of experiment 016 signal)
    clf_full = TabPFNClassifier(model_path="v4_default", random_state=42)
    clf_full.fit(X_tr, y_tr)
    ll_full = log_loss(y_te, clf_full.predict_proba(X_te))

    # Contamination precision check
    fp_rate = df[df["period_match"] == 1]["koi_disposition"].eq("FALSE POSITIVE").mean()

    result = (
        f"Baseline (no period_match):  log-loss = {ll_base:.4f}\n"
        f"With period_match feature:   log-loss = {ll_full:.4f}\n"
        f"Improvement:                 {(ll_base - ll_full) / ll_base:.1%}\n\n"
        f"Ephemeris contamination check:\n"
        f"  FP rate among period-matched KOIs: {fp_rate:.1%}\n"
        f"  (Autofit session d3b7f8 found 98.3% on the full dataset)\n"
    )
    print(result)
    (RESULTS_DIR / "retrain_scores.txt").write_text(result)
    print("Saved: results/retrain_scores.txt")


if __name__ == "__main__":
    main()
