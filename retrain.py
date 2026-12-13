"""
retrain.py — Tür 3: Impress the Grandmaster (Track B)

Scheduled nightly retrain: downloads the latest ENTSO-E delta,
starts a new Autofit session, and archives the report.

A team can run this daily with:
    # cron: 0 3 * * * cd /path/to/door-03-grandmaster && python retrain.py

Usage:
    python retrain.py [--dry-run]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:
    import pandas as pd
    from entsoe import EntsoePandasClient
except ImportError:
    sys.exit("Install: pip install entsoe-py pandas pyarrow")

API_KEY = os.environ.get("ENTSOE_API_KEY", "")
DATA_DIR = Path(__file__).parent / "data"
OUTPUT_DIR = Path(__file__).parent / "output"
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

ZONES = ["10YDE-VE-------2", "10YFR-RTE------C", "10YES-REE------0"]  # subset for speed
TARGET = "co2_intensity_g_per_kwh"

# Shared emission factors
sys.path.insert(0, str(Path(__file__).parent.parent / "shared"))
from emission_factors import EMISSION_FACTORS_G_CO2_PER_KWH, compute_co2_intensity


def fetch_latest_generation(client: EntsoePandasClient, days_back: int = 7) -> pd.DataFrame:
    """Download the last N days of generation data for the configured zones."""
    end = pd.Timestamp.now(tz="Europe/Berlin").floor("H")
    start = end - pd.Timedelta(days=days_back)
    frames = []
    for zone in ZONES:
        try:
            df = client.query_generation(zone, start=start, end=end)
            if isinstance(df.columns, pd.MultiIndex):
                df = df.xs("Actual Aggregated", level=1, axis=1, drop_level=True)
            df["zone"] = zone
            df.index.name = "timestamp"
            frames.append(df.reset_index())
        except Exception as e:
            print(f"  Warning: {zone}: {e}")
    return pd.concat(frames, sort=False) if frames else pd.DataFrame()


def build_dataset(df: pd.DataFrame) -> pd.DataFrame:
    gen_cols = [c for c in df.columns if c in EMISSION_FACTORS_G_CO2_PER_KWH]
    df["co2_intensity_g_per_kwh"] = df[gen_cols].apply(
        lambda r: compute_co2_intensity(r.to_dict()), axis=1
    )
    df = df.dropna(subset=["co2_intensity_g_per_kwh"])
    ts = pd.to_datetime(df["timestamp"])
    df["hour"] = ts.dt.hour
    df["day_of_week"] = ts.dt.dayofweek
    df["month"] = ts.dt.month
    df["total_generation_mw"] = df[gen_cols].sum(axis=1)
    renewable = [c for c in gen_cols if any(r in c for r in ["Wind", "Solar", "Hydro"])]
    df["renewables_share"] = df[renewable].sum(axis=1) / df["total_generation_mw"].clip(lower=1)
    keep = ["zone", "hour", "day_of_week", "month",
            "total_generation_mw", "renewables_share"] + gen_cols + [TARGET]
    return df[[c for c in keep if c in df.columns]]


def run_autofit(csv_path: Path, session_dir: Path, dry_run: bool) -> None:
    context = (
        "One row = one hour in one European bidding zone. "
        "Target: co2_intensity_g_per_kwh (gCO2/kWh). "
        "Zone is a categorical grouping. Metric: RMSE, lower is better."
    )
    cmd = [
        "autofit", "start", str(csv_path),
        "--target", TARGET,
        "--metric", "rmse",
        "--max-iterations", "10",
        "--context", context,
        "--audience", "expert",
    ]
    if dry_run:
        print(f"[dry-run] Would run: {' '.join(cmd)}")
        return
    print(f"Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)


def archive_report(run_date: str) -> None:
    """Move any new autofit-report-*.html to output/<date>/."""
    dest = OUTPUT_DIR / run_date
    dest.mkdir(exist_ok=True)
    for report in Path(".").glob("autofit-report-*.html"):
        shutil.move(str(report), str(dest / report.name))
        print(f"Archived: {report.name} → {dest}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not API_KEY and not args.dry_run:
        sys.exit("Set ENTSOE_API_KEY. Register free at transparency.entsoe.eu")

    run_date = datetime.now().strftime("%Y-%m-%d")
    csv_path = DATA_DIR / f"generation_latest_{run_date}.csv"

    print(f"=== Autofit Scheduled Retrain — {run_date} ===")

    if not args.dry_run:
        client = EntsoePandasClient(api_key=API_KEY)
        print("Fetching latest ENTSO-E data (last 7 days)...")
        raw = fetch_latest_generation(client, days_back=7)
        if raw.empty:
            sys.exit("No data fetched.")
        dataset = build_dataset(raw)
        dataset.to_csv(csv_path, index=False)
        print(f"Dataset: {len(dataset):,} rows → {csv_path}")
    else:
        # In dry-run, use existing data if available
        existing = sorted(DATA_DIR.glob("generation_latest_*.csv"))
        csv_path = existing[-1] if existing else csv_path
        print(f"[dry-run] Using: {csv_path}")

    run_autofit(csv_path, OUTPUT_DIR / run_date, args.dry_run)

    if not args.dry_run:
        archive_report(run_date)

    print(f"\nDone. Reports in: {OUTPUT_DIR / run_date}")


if __name__ == "__main__":
    main()
