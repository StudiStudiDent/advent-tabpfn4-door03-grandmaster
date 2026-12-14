# Advent of TabPFN-4 — Door 3: Grandmaster

**Track B: In the Wild**  
Dataset: NASA Kepler Exoplanet Search Results (~9,500 KOIs, 50 raw features, 16 used)  
GitHub: https://github.com/StudiStudiDent/advent-tabpfn4-door03-grandmaster

## What we tested

We gave Autofit (TabPFN-4 `v4_default` + automated feature engineering) the Kepler dataset and stripped out all NASA's false-positive flags before it ran. The question was whether it could figure out what made something a false positive from raw photometry alone.

5,087 labeled KOIs: 3,090 CONFIRMED, 1,997 FALSE POSITIVE (1,977 CANDIDATES dropped). 16 photometric and orbital features, no vetting flags.

## What it found

Experiment 016 built a cross-row feature: does any other star in the dataset share this KOI's orbital period? Of the 1,267 KOIs that matched another star's period, 1,246 were false positives — 98.3%, against a 39.3% background rate (2.50x lift).

That turns out to be NASA's Ephemeris Contamination criterion (`koi_fpflag_ec`), which flags eclipsing binaries whose dimming period overlaps with a planetary transit. Autofit found it without being told it existed. See [STORY.txt](STORY.txt) for the full account.

Log-loss: 0.2976 → 0.2718 (−8.7%, ensemble).

## How to run

```bash
pip install tabpfn-client scikit-learn pandas numpy
python 01_download.py    # NASA Exoplanet Archive, no credentials needed
python retrain.py        # standalone demo of the period-matching principle
```

Set `TABPFN_TOKEN` first. For the exact cross-validated scores: `autofit retrain d3b7f8` (uses the **Autofit CLI**; same session is also resumable via the Claude Code plugin).

`retrain.py` runs a single 80/20 split, not Autofit's locked CV folds — expect different numbers than the table below.

## Results

| Experiment | Log-loss | vs Baseline |
|------------|----------|-------------|
| Baseline   | 0.2976   | —           |
| Best (016) | 0.2720   | −8.6%       |
| Ensemble   | 0.2718   | −8.7%       |

30 experiments across 3 rounds, session `d3b7f8`. After round 3, 14 consecutive experiments landed between 0.2727 and 0.2782 — the plateau held, so 016 is the final model.
