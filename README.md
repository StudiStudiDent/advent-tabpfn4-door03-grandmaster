# Advent of TabPFN-4 — Door 3: Grandmaster

**Track B: In the Wild**  
Dataset: NASA Kepler Exoplanet Search Results (~9,500 KOIs, 50 features)  
GitHub: https://github.com/StudiStudiDent/advent-tabpfn4-door03-grandmaster

## What we tested

Can Autofit (TabPFN-4 `v4_default` + automated feature engineering) match NASA's manual vetting process for exoplanet false-positive detection?

Dataset: 5,087 labeled KOIs (3,090 CONFIRMED, 1,997 FALSE POSITIVE after dropping 1,977 CANDIDATES). We used 16 photometric and orbital features, dropping all NASA false-positive flag columns to prevent leakage.

We dropped all NASA's false-positive flags from the training data, keeping only raw photometry, orbital parameters, and sky positions. Then we ran Autofit and watched what it found.

## What it found

Experiment 016 built a cross-row feature: does any other star in the dataset share this KOI's orbital period? Out of 1,267 KOIs that matched another star's period, 1,246 were false positives — a 98.3% hit rate against a 50.6% background false-positive rate (1.94x lift).

That's NASA's Ephemeris Contamination criterion (`koi_fpflag_ec`), approximated from raw photometry without being told it existed. See [STORY.txt](STORY.txt) for a fuller explanation.

Log-loss improved 8.7% over baseline (0.2976 → 0.2718, ensemble).

## How to run

```bash
pip install tabpfn-client scikit-learn pandas numpy
python 01_download.py    # downloads Kepler dataset from NASA Exoplanet Archive (no credentials needed)
python retrain.py        # standalone demo of the period-matching principle
```

Needs `TABPFN_TOKEN` set. To reproduce the exact cross-validated scores from the leaderboard: `autofit retrain d3b7f8`.

> **Note:** `retrain.py` is a simplified standalone demo using a single 80/20 split. The leaderboard scores (baseline 0.2976, best 0.2720) come from Autofit's locked cross-validation folds and will differ from `retrain.py` output.

## Results

| Experiment | Log-loss | vs Baseline |
|------------|----------|-------------|
| Baseline   | 0.2976   | —           |
| Best (016) | 0.2720   | -8.6%       |
| Ensemble   | 0.2718   | -8.7%       |

Full Autofit session: 30 experiments across 3 rounds, session ID `d3b7f8`. Plateau confirmed after round 3 — 14 experiments in [0.2727–0.2782], 016 is the final model.
