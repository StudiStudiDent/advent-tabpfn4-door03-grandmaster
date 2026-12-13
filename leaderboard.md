# Leaderboard (30 successful, 0 failed) — 3 rounds
Direction: lower is better

Ensemble (016 × 0.75 + 017 × 0.25): **0.2718** (-8.7% vs baseline)

| rank | experiment | score | vs baseline | notes |
|---|---|---|---|---|
| 1 | global_partner_label (016) | 0.27195 | -8.6% | ⭐ best single |
| 2 | transit_coverage (023) | 0.27290 | -8.3% | round 2 |
| 3 | physics_on_eph (017) | 0.27267 | -8.3% | in ensemble |
| 4 | grazing_param (025) | 0.27410 | -7.9% | round 2 |
| 5 | no_sign_flip (022) | 0.27470 | -7.7% | round 2 |
| 6 | physics_noclip (021) | 0.27520 | -7.5% | round 2 |
| 7 | ephem_partner_label (014) | 0.27301 | -8.3% | |
| 8 | neighbor_label_mix (018) | 0.27377 | -8.0% | |
| 9 | no_outlier_clip (019) | 0.27399 | -7.9% | |
| 10 | ephem_preproc2 (015) | 0.27423 | -7.8% | |
| 11 | temp105 (024) | 0.27820 | -6.5% | round 2 |
| 12 | drop_redundant (020) | 0.27551 | -7.4% | |
| 13 | ephem_epoch_global (013) | 0.27581 | -7.3% | |
| 14 | ephemeris_match (012) | 0.27707 | -6.9% | |
| 15 | centroid_sig (028) | 0.27723 | -6.9% | round 3 |
| 16 | sibling_labels (010) | 0.28968 | -2.7% | |
| 17 | sibling_period (011) | 0.29261 | -1.7% | |
| 18 | portfolio_autocat (003) | 0.29338 | -1.4% | |
| 19 | quarters_bits (005) | 0.29345 | -1.4% | |
| 20 | portfolio_combo (004) | 0.29381 | -1.3% | |
| 21 | portfolio_preprocess (002) | 0.29384 | -1.3% | |
| 22 | physics_feats (006) | 0.29424 | -1.1% | |
| 23 | temp11 (009) | 0.29452 | -1.0% | |
| 24 | avg_probs (007) | 0.29457 | -1.0% | |
| — | baseline (001) | 0.29764 | — | reference |
| — | temp09 (008) | 0.30081 | +1.1% | below baseline |

Round 3 directed experiments (026-030):

| # | Experiment | Score | vs baseline | direction |
|---|---|---|---|---|
| 026 | global_harmonic | 0.27423 | -7.8% | harmonic periods (2x/0.5x/3x) |
| 027 | epoch_aligned | 0.27417 | -7.9% | period + epoch alignment |
| 028 | centroid_sig | 0.27723 | -6.9% | centroid shift significance |
| 029 | transitive_labels | 0.27460 | -7.7% | graph-based contamination network |
| 030 | eph_avg_probs | 0.27320 | -8.2% | probability averaging (A/B) |

**Plateau confirmed: 14 experiments in a row scored 0.2727-0.2782. 016 is the final model.**
