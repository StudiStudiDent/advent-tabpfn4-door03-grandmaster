# Advent of TabPFN-4 — Door 3: Grandmaster

**Track B: In the Wild**  
Dataset: NASA Kepler Exoplanet Search Results (~9,500 KOIs, 50 features)

## What we tested

Can Autofit (TabPFN-4 + automated feature engineering) match NASA's manual vetting process for exoplanet false-positive detection?

We dropped all NASA's false-positive flags from the training data, keeping only raw photometry, orbital parameters, and sky positions. Then we ran Autofit and watched what it found.

## What it found

Experiment 016 built a cross-row feature: does any other star in the dataset share this KOI's orbital period and epoch? Out of 1,267 KOIs that matched another star's period, 1,246 were false positives — a 98.3% hit rate.

That's NASA's Ephemeris Contamination criterion (`koi_fpflag_ec`), reconstructed from scratch without being told it existed. See [STORY.txt](STORY.txt) for a fuller explanation.

Log-loss improved 8.7% over baseline (0.2976 → 0.2718, ensemble).

## How to run

```bash
pip install tabpfn-client autofit scikit-learn pandas
python 01_download.py    # downloads Kepler dataset from Kaggle
python retrain.py        # retrains the final model (Autofit session d3b7f8)
```

Needs `TABPFN_TOKEN` set, or run `autofit login` first.

## Results

| Experiment | Log-loss | vs Baseline |
|------------|----------|-------------|
| Baseline   | 0.2976   | —           |
| Best (016) | 0.2720   | -8.6%       |
| Ensemble   | 0.2718   | -8.7%       |

Full Autofit session: 30 experiments across 3 rounds, session ID `d3b7f8`. Plateau confirmed after round 3 — 014 experiments in [0.2727–0.2782], 016 is the final model.
