"""
Download NASA Kepler Exoplanet dataset from NASA Exoplanet Archive (public API).
No credentials needed.

Target: koi_disposition (CONFIRMED / FALSE POSITIVE / CANDIDATE)
~10k KOI entries, ~50 stellar + transit features.
"""
import urllib.request
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# NASA Exoplanet Archive — Kepler Objects of Interest cumulative table
NASA_URL = (
    "https://exoplanetarchive.ipac.caltech.edu/cgi-bin/nstedAPI/nph-nstedAPI"
    "?table=cumulative&select=*&format=csv"
)


def download() -> Path:
    out = DATA_DIR / "kepler_koi.csv"
    if out.exists():
        print(f"Already downloaded: {out}")
        return out

    print("Downloading NASA Kepler KOI cumulative table...")
    urllib.request.urlretrieve(NASA_URL, out)
    df = pd.read_csv(out, comment="#")
    print(f"  Rows: {len(df):,}  Columns: {df.shape[1]}")
    print(f"  Target distribution:\n{df['koi_disposition'].value_counts()}")
    return out


if __name__ == "__main__":
    download()
