# Direction Shift coverage study

**Coverage rose from 34 to 123 of 124 development speeds and from 11 to 38 of 38 Baxter speeds.** Development rider 4562 in 16f2efafd3 has only one recorded box. Its speed remains missing. Reverse projection contributed most development recoveries. Forward projection contributed most Baxter recoveries.

**Review Baxter job c842626de9, rider 5 first.** The merged path reached the left edge and lingered for roughly 70 frames. The two-point fallback projected from the end of that path. The forecast at 21233.69 differs by 76.69 frames from reference 21157. The speed was 7.25 mph against 17.83 mph. This low-confidence case stays in all reported metrics. A short forecast horizon can hide an unreliable starting point.

Also review e1b67ab7f6 rider 3. Its new high-confidence crossing was within 0.40 frames, but the inherited crossing missed by 14.88 frames. Its speed error was 3.42 mph. Tiers describe the added estimates only. They cannot certify inherited evidence or whole-speed accuracy. Baxter has only one new high and one new medium speed.

[Open the rider review list](results/coverage_review.csv). The two audit CSVs give fit diagnostics and first rejection reasons. They include predictions without references. Summary metrics include scored cases only.


The 81 original crop results were reproduced rider by rider. First failures are mutually exclusive. Other checks may also fail.

- unstable dimensions (14)
- sparse history (12)
- short history (5)
- already past gate (3)
- too few reliable boxes (2)
- no terminal clipping (1)
- outside gate support (1)
- position residual (1)

Each table gives absolute errors over returned predictions. Percentages use returned speeds as the denominator. P95 uses linear interpolation. A dash means no estimate. The speed tier is the weaker of its two crossing tiers. Baseline hits keep their separate label. Confidence is a screening heuristic, not a probability.

The high and medium rows are cumulative. The three time caps isolate the horizon with other confidence filters off. Forward and reverse each retain baseline crossings. Both excludes interpolation. All includes interpolation and has no confidence or time cutoff. Tier-only rows partition the all row.

## Pleasant Hill, Rinehart and West Orange

### Crossing errors in frames

| Configuration | Count | MAE | Median | P95 |
|---|---:|---:|---:|---:|
| baseline | 152 / 250 | 1.46 | 0.78 | 4.43 |
| Original strict | 152 / 250 | 1.46 | 0.78 | 4.43 |
| high | 166 / 250 | 1.49 | 0.84 | 4.43 |
| medium | 198 / 250 | 1.85 | 1.12 | 5.73 |
| Time cap 0.45 | 213 / 250 | 1.81 | 1.14 | 5.61 |
| Time cap 1 | 236 / 250 | 2.19 | 1.31 | 6.85 |
| Time cap 2 | 242 / 250 | 2.25 | 1.32 | 6.87 |
| forward | 158 / 250 | 1.52 | 0.81 | 4.45 |
| reverse | 237 / 250 | 2.58 | 1.35 | 8.12 |
| both | 243 / 250 | 2.59 | 1.39 | 7.67 |
| all | 248 / 250 | 2.59 | 1.38 | 8.06 |
| Tier only · baseline | 152 / 250 | 1.46 | 0.78 | 4.43 |
| Tier only · high | 14 / 250 | 1.80 | 1.14 | 5.20 |
| Tier only · medium | 32 / 250 | 3.73 | 2.50 | 10.86 |
| Tier only · low | 50 / 250 | 5.50 | 3.10 | 21.04 |

### Speed errors in mph

| Configuration | Count | MAE | Median | P95 | Within 1 (%) | Within 2 (%) | Within 3 (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 34 / 124 | 0.62 | 0.45 | 1.81 | 79.41 | 94.12 | 100.00 |
| Original strict | 34 / 124 | 0.62 | 0.45 | 1.81 | 79.41 | 94.12 | 100.00 |
| high | 48 / 124 | 0.57 | 0.44 | 1.60 | 83.33 | 95.83 | 100.00 |
| medium | 76 / 124 | 0.75 | 0.51 | 2.39 | 75.00 | 92.11 | 96.05 |
| Time cap 0.45 | 90 / 124 | 0.74 | 0.54 | 2.27 | 75.56 | 91.11 | 98.89 |
| Time cap 1 | 112 / 124 | 0.86 | 0.58 | 2.67 | 72.32 | 88.39 | 96.43 |
| Time cap 2 | 117 / 124 | 0.86 | 0.59 | 2.63 | 72.65 | 88.89 | 96.58 |
| forward | 38 / 124 | 0.74 | 0.51 | 2.52 | 76.32 | 89.47 | 100.00 |
| reverse | 113 / 124 | 0.91 | 0.58 | 3.38 | 72.57 | 89.38 | 93.81 |
| both | 119 / 124 | 0.95 | 0.59 | 3.15 | 70.59 | 86.55 | 94.12 |
| all | 123 / 124 | 0.94 | 0.59 | 3.06 | 71.54 | 86.99 | 94.31 |
| Tier only · baseline | 34 / 124 | 0.62 | 0.45 | 1.81 | 79.41 | 94.12 | 100.00 |
| Tier only · high | 14 / 124 | 0.45 | 0.35 | 1.16 | 92.86 | 100.00 | 100.00 |
| Tier only · medium | 28 / 124 | 1.06 | 0.76 | 3.92 | 60.71 | 85.71 | 89.29 |
| Tier only · low | 47 / 124 | 1.25 | 0.70 | 3.99 | 65.96 | 78.72 | 91.49 |

## Baxter diagnostic

### Crossing errors in frames

| Configuration | Count | MAE | Median | P95 |
|---|---:|---:|---:|---:|
| baseline | 48 / 76 | 2.25 | 1.83 | 4.24 |
| Original strict | 48 / 76 | 2.25 | 1.83 | 4.24 |
| high | 49 / 76 | 2.21 | 1.78 | 4.24 |
| medium | 50 / 76 | 2.17 | 1.77 | 4.23 |
| Time cap 0.45 | 75 / 76 | 3.14 | 1.88 | 4.21 |
| Time cap 1 | 75 / 76 | 3.14 | 1.88 | 4.21 |
| Time cap 2 | 76 / 76 | 3.11 | 1.88 | 4.21 |
| forward | 74 / 76 | 3.16 | 1.88 | 4.22 |
| reverse | 50 / 76 | 2.21 | 1.83 | 4.23 |
| both | 76 / 76 | 3.11 | 1.88 | 4.21 |
| all | 76 / 76 | 3.11 | 1.88 | 4.21 |
| Tier only · baseline | 48 / 76 | 2.25 | 1.83 | 4.24 |
| Tier only · high | 1 / 76 | 0.39 | 0.39 | 0.39 |
| Tier only · medium | 1 / 76 | 0.23 | 0.23 | 0.23 |
| Tier only · low | 26 / 76 | 4.91 | 1.94 | 3.85 |

### Speed errors in mph

| Configuration | Count | MAE | Median | P95 | Within 1 (%) | Within 2 (%) | Within 3 (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 11 / 38 | 1.07 | 0.60 | 3.02 | 72.73 | 81.82 | 90.91 |
| Original strict | 11 / 38 | 1.07 | 0.60 | 3.02 | 72.73 | 81.82 | 90.91 |
| high | 12 / 38 | 1.27 | 0.63 | 3.21 | 66.67 | 75.00 | 83.33 |
| medium | 13 / 38 | 1.23 | 0.66 | 3.19 | 69.23 | 76.92 | 84.62 |
| Time cap 0.45 | 37 / 38 | 1.00 | 0.50 | 3.12 | 75.68 | 89.19 | 91.89 |
| Time cap 1 | 37 / 38 | 1.00 | 0.50 | 3.12 | 75.68 | 89.19 | 91.89 |
| Time cap 2 | 38 / 38 | 1.00 | 0.53 | 3.10 | 76.32 | 89.47 | 92.11 |
| forward | 36 / 38 | 0.93 | 0.50 | 3.00 | 77.78 | 91.67 | 94.44 |
| reverse | 12 / 38 | 1.27 | 0.63 | 3.21 | 66.67 | 75.00 | 83.33 |
| both | 38 / 38 | 1.00 | 0.53 | 3.10 | 76.32 | 89.47 | 92.11 |
| all | 38 / 38 | 1.00 | 0.53 | 3.10 | 76.32 | 89.47 | 92.11 |
| Tier only · baseline | 11 / 38 | 1.07 | 0.60 | 3.02 | 72.73 | 81.82 | 90.91 |
| Tier only · high | 1 / 38 | 3.42 | 3.42 | 3.42 | 0.00 | 0.00 | 0.00 |
| Tier only · medium | 1 / 38 | 0.78 | 0.78 | 0.78 | 100.00 | 100.00 | 100.00 |
| Tier only · low | 25 / 38 | 0.88 | 0.35 | 1.36 | 80.00 | 96.00 | 96.00 |

## Original crop at the gate

### Crossing errors in frames

| Configuration | Count | MAE | Median | P95 |
|---|---:|---:|---:|---:|
| baseline | 0 / 81 | — | — | — |
| Original strict | 42 / 81 | 1.11 | 0.92 | 3.41 |
| high | 44 / 81 | 1.10 | 0.93 | 3.37 |
| medium | 60 / 81 | 1.15 | 0.99 | 3.29 |
| Time cap 0.45 | 80 / 81 | 1.63 | 1.12 | 4.19 |
| Time cap 1 | 81 / 81 | 1.63 | 1.15 | 4.16 |
| Time cap 2 | 81 / 81 | 1.63 | 1.15 | 4.16 |
| forward | 80 / 81 | 1.60 | 1.12 | 4.19 |
| reverse | 0 / 81 | — | — | — |
| both | 80 / 81 | 1.60 | 1.12 | 4.19 |
| all | 81 / 81 | 1.63 | 1.15 | 4.16 |
| Tier only · baseline | 0 / 81 | — | — | — |
| Tier only · high | 44 / 81 | 1.10 | 0.93 | 3.37 |
| Tier only · medium | 16 / 81 | 1.28 | 1.20 | 2.88 |
| Tier only · low | 21 / 81 | 3.01 | 2.91 | 7.12 |

### Speed errors in mph

| Configuration | Count | MAE | Median | P95 | Within 1 (%) | Within 2 (%) | Within 3 (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 0 / 21 | — | — | — | — | — | — |
| Original strict | 9 / 21 | 0.23 | 0.11 | 0.63 | 100.00 | 100.00 | 100.00 |
| high | 9 / 21 | 0.23 | 0.11 | 0.63 | 100.00 | 100.00 | 100.00 |
| medium | 14 / 21 | 0.34 | 0.21 | 1.06 | 92.86 | 100.00 | 100.00 |
| Time cap 0.45 | 20 / 21 | 0.45 | 0.29 | 1.24 | 90.00 | 100.00 | 100.00 |
| Time cap 1 | 21 / 21 | 0.44 | 0.28 | 1.21 | 90.48 | 100.00 | 100.00 |
| Time cap 2 | 21 / 21 | 0.44 | 0.28 | 1.21 | 90.48 | 100.00 | 100.00 |
| forward | 20 / 21 | 0.42 | 0.27 | 1.24 | 90.00 | 100.00 | 100.00 |
| reverse | 0 / 21 | — | — | — | — | — | — |
| both | 20 / 21 | 0.42 | 0.27 | 1.24 | 90.00 | 100.00 | 100.00 |
| all | 21 / 21 | 0.44 | 0.28 | 1.21 | 90.48 | 100.00 | 100.00 |
| Tier only · baseline | 0 / 21 | — | — | — | — | — | — |
| Tier only · high | 9 / 21 | 0.23 | 0.11 | 0.63 | 100.00 | 100.00 | 100.00 |
| Tier only · medium | 5 / 21 | 0.55 | 0.26 | 1.54 | 80.00 | 100.00 | 100.00 |
| Tier only · low | 7 / 21 | 0.63 | 0.70 | 1.13 | 85.71 | 100.00 | 100.00 |

## Crop half a width earlier

### Crossing errors in frames

| Configuration | Count | MAE | Median | P95 |
|---|---:|---:|---:|---:|
| baseline | 0 / 83 | — | — | — |
| Original strict | 44 / 83 | 1.53 | 1.24 | 4.11 |
| high | 47 / 83 | 1.56 | 1.19 | 4.14 |
| medium | 71 / 83 | 1.77 | 1.32 | 4.69 |
| Time cap 0.45 | 77 / 83 | 1.85 | 1.45 | 4.68 |
| Time cap 1 | 83 / 83 | 2.28 | 1.47 | 5.12 |
| Time cap 2 | 83 / 83 | 2.28 | 1.47 | 5.12 |
| forward | 83 / 83 | 2.28 | 1.47 | 5.12 |
| reverse | 0 / 83 | — | — | — |
| both | 83 / 83 | 2.28 | 1.47 | 5.12 |
| all | 83 / 83 | 2.28 | 1.47 | 5.12 |
| Tier only · baseline | 0 / 83 | — | — | — |
| Tier only · high | 47 / 83 | 1.56 | 1.19 | 4.14 |
| Tier only · medium | 24 / 83 | 2.18 | 2.16 | 5.46 |
| Tier only · low | 12 / 83 | 5.30 | 3.92 | 15.40 |

### Speed errors in mph

| Configuration | Count | MAE | Median | P95 | Within 1 (%) | Within 2 (%) | Within 3 (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 0 / 23 | — | — | — | — | — | — |
| Original strict | 10 / 23 | 0.58 | 0.40 | 1.49 | 80.00 | 100.00 | 100.00 |
| high | 12 / 23 | 0.51 | 0.37 | 1.42 | 83.33 | 100.00 | 100.00 |
| medium | 21 / 23 | 0.53 | 0.33 | 1.81 | 85.71 | 95.24 | 100.00 |
| Time cap 0.45 | 22 / 23 | 0.58 | 0.37 | 1.78 | 86.36 | 95.45 | 100.00 |
| Time cap 1 | 23 / 23 | 0.56 | 0.35 | 1.74 | 86.96 | 95.65 | 100.00 |
| Time cap 2 | 23 / 23 | 0.56 | 0.35 | 1.74 | 86.96 | 95.65 | 100.00 |
| forward | 23 / 23 | 0.56 | 0.35 | 1.74 | 86.96 | 95.65 | 100.00 |
| reverse | 0 / 23 | — | — | — | — | — | — |
| both | 23 / 23 | 0.56 | 0.35 | 1.74 | 86.96 | 95.65 | 100.00 |
| all | 23 / 23 | 0.56 | 0.35 | 1.74 | 86.96 | 95.65 | 100.00 |
| Tier only · baseline | 0 / 23 | — | — | — | — | — | — |
| Tier only · high | 12 / 23 | 0.51 | 0.37 | 1.42 | 83.33 | 100.00 | 100.00 |
| Tier only · medium | 9 / 23 | 0.55 | 0.18 | 1.99 | 88.89 | 88.89 | 100.00 |
| Tier only · low | 2 / 23 | 0.88 | 0.88 | 0.99 | 100.00 | 100.00 | 100.00 |

## Interpretation and reproduction

The two simulated crops overlap. They withhold the exit and hold the other full-view Direction Shift estimate fixed. Only cases with an available counterpart enter simulated speed evaluation. Natural trials preserve all existing Phase 1 Direction Shift predictions. References are used for roster selection and scoring only. Predictions use playback timestamps where available.

The estimator fits recent unclipped bottom centers and shifts the contact proxy forward by 40% of median width. Reverse projection uses early positions with the physical front of the bike unchanged. A two-point fallback, interpolation, clipped-only fit or assisted-track fallback receives low confidence. No fitted crossing can leave the recording. Estimated pairs must follow horizontal travel order, exceed one frame in duration and yield a positive speed of at most 60 mph. The ceiling is an experimental sanity check. Extension beyond gate endpoints and long extrapolation remain possible and warrant review.

High requires at least six positions and at most 0.45 seconds. Medium requires at least four and at most one second. Both check span, gaps, size stability, residuals, gate extension, travel, incidence and estimated timing uncertainty. See candidates.py for numerical thresholds. The original strict algorithm additionally requires terminal clipping.

Run coverage_run.py dev, then coverage_run.py baxter and coverage_report.py from this directory with the CycleScope interpreter. The Baxter step verifies the development code fingerprint in results/coverage_freeze.txt. Baxter was reviewed previously and is diagnostic. The freeze covers the experiment scripts and Direction Shift settings. No model fitting or annotation edits occur. Physical indices 1 and 2 mean left and right within the recorded pair, independent of displayed line numbering.
