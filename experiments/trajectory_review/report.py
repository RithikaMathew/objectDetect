from score import D, summary, missing, methods, key, saved, fmt
from contextlib import redirect_stdout

with (D / "README.md").open("w") as out, redirect_stdout(out):
    print("""# Independent homography · 39 rejected cyclists

**Recommendation.** Use full evidence and strict segment selection as the primary experimental result. Show shorter fits separately for review. Preserve the frozen study. Improvements on the matched sample do not establish accuracy on difficult newly recovered cyclists.

The original study returned 123 of 162 speeds. The same predictions were reproduced to within 0.0000001 mph. Every method here uses the same full-width strip between the two longitudinal gates. The speed reference is used only for scoring. Development covers three paths. Baxter is diagnostic. These are exploratory comparisons without a formal equivalence test. No reserved test videos entered extraction.

## Why the original fit failed

The first failing check was fewer than 12 continuous samples for 12 cyclists, excessive residual for 9, duration below 0.60 seconds for 8, displacement below 12 feet for 5, fewer than three unclipped positions within the gates for 3, fewer than three input positions for 1, and excessive half-to-half velocity variation for 1. Failure counts are mutually exclusive. Fixing one failure may expose another.

All 14 explicit manual keyframes among the missing cyclists were present in the frozen input. That input admitted tracker boxes only when they coincided with a support frame and were absent from the display estimate map. A saved tracker frame could therefore disappear even when its motion was usable. The replay also omitted display interpolation. Restoring verified detector and tracker evidence recovered four missing riders. Adding supported interpolation to the longest-segment fit recovered ten in total but lost three previously accepted riders. Segment search recovered all three.

### Why the two previous reports differed

- **Pleasant Hill 54b848d73d #26.** The rectangle returned 6.830 mph against 6.722 manual. Widening the strip expanded the selected segment from 50 samples over 2.20 seconds to 65 over 2.87 seconds. Its 90th percentile absolute distance residual rose above the 1.20 ft cap to 1.422 ft. The strict full-evidence search returned 6.801 mph. Rinehart ca55ae466b #3 also went from an accepted rectangle fit to a failed 1.316 ft residual. The wider area can change the fitted motion even when it adds valid positions.
- **Baxter.** The earlier 36/38 used the Evidence Audit trajectory. The 33/38 replay used frozen support. With the same width and original reliability tests, restoring tracker evidence reproduces the three extra speeds. For 14d0230408 #4 the selected sample grows from 8 to 35, for 49f2107574 #2 from 14 to 46, and for c842626de9 #7 from 11 to 42 after removing 188 stalled positions. The other two failures were unstable fits. Searching supported windows recovered them, but ba1184962b #113 returned 23.40 versus 19.23 mph. Flag this short-window estimate for review.

## Experiments

Coverage counts returned speeds. MAE uses all returned speeds in mph. Matched values use the intersection with the frozen full-width baseline for that row. New MAE uses only the original missing cyclists recovered by that variant. Comparisons are pooled by rider. See [all predictions](all.csv), [39 failures](missing.csv) and [summary](summary.csv).

- **edge** is the frozen replay. **audit** is the earlier saved Evidence Audit edge-strip result. **window_only** and **threshold_only** change only segment selection or minimum support on the frozen path.
- **anchors** uses explicit human corrections first, then verified detector observations aligned to recorded box geometry within two pixels, then saved tracker samples. Counts are unique frames after precedence. No tracker or detector was retrained or rerun. Raw coasts without observation or tracker support and unbounded predicted continuations are excluded. Terminal boundary stalls are screened by the existing stagnant-motion guard. Manual keyframes are protected from stall removal.
- **complete** also uses bracketed display and manual-path interpolation. Endpoints must be at most 0.50 seconds apart, with overlapping boxes beyond 0.25 seconds. Use saved geometry within 15% of the interpolated width (10 px minimum scale), otherwise interpolate by timestamp. No gap filling at removed stalls. Frames touching the one-pixel image margin, malformed boxes and positions beyond the two gates are screened. Split time gaps above 0.25 seconds or nonincreasing timestamps. Sample up to 90 points per fit. Interpolated fits need at least half the minimum sample count in anchors (minimum four), spanning 70% of the fit, with anchor velocity within 10%.
- **segments** tries the longest continuous interval first, then other intervals and their first, middle and last 85%, 70% and 55% windows, longest first. First valid window wins. Strict requirements are 12 samples, 0.60 s, 12 ft, speed 2–40 mph, P90 residual at most the smaller of 1.2 ft and 8% displacement, half-slope deviation at most 25%, and speed change at most 5% under two-pixel calibration perturbations.
- **smooth** tests a three-sample median on detrended residuals, keeping manual points fixed and limiting speed change to 5%. **short** uses 8 positions, 0.4 s and 8 ft. **loose** uses 6 positions, 0.3 s and 6 ft, 1.5 times the residual cap and 40% half-slope deviation. All retain direction-independent speed bounds and endpoint sensitivity.
- **tiered** takes strict segments first, then short, then loose. The last two tiers are review candidates. **recovery** and **review** preserve every original returned speed, filling gaps only through short and loose respectively, including the smoothing trial. All variants remain isolated.
""")
    for site in dict.fromkeys(r["site"] for r in summary):
        print(
            f"### {site}\n\n|Variant|Coverage|MAE|Matched n|Matched before → after|New n|New MAE|\n|---|---:|---:|---:|---:|---:|---:|"
        )
        for m in summary:
            if m["site"] == site:
                print(
                    f"|{m['variant']}|{m['n']}/{m['total']}|{fmt(m['mae'])}|{m['matched']}|{fmt(m['before'])} → {fmt(m['after'])}|{m['gain']}|{fmt(m['new_mae'])}|"
                )
        print()
    print("""## Individual rejection ledger

D/M/T gives available detector, manual and tracker positions after resolving overlaps, before reliability screening. Frozen D/M/T shows what entered the previous replay. Outside counts all frozen positions beyond the longitudinal gates. Clip counts additional invalid or clipped boxes inside. Usable → fit gives eligible positions and the selected continuous sample. Feet and seconds describe that original fit even if too short to estimate speed. Added counts bracketed positions before spatial filtering. The last column gives the experimental speed in mph and tier or the remaining first failure on the longest interval after all attempted windows failed.

Other methods use recovery-only speeds without homography. DS = Direction Shift, TB = Track-Based, P = Pose, B = Original Bounding Box, R = Ridge, L = Logistic, N = ResNet18, S = Line-Strip. A dash means none. Exact predictions for all eight are in missing.csv.
""")
    for site in dict.fromkeys(r["site"] for r in missing):
        print(
            f"### {site}\n\n|Video · ID|D/M/T|Frozen D/M/T|Outside|Clip|Usable → fit|ft|s|First failure|Other speeds|Added|Candidate or remaining issue|\n|---|---|---|---:|---:|---|---:|---:|---|---|---:|---|"
        )
        for r in missing:
            if r["site"] != site:
                continue
            a = r["edge"]

            def counts(k):
                return "/".join(
                    str(r[k].get(s, 0)) for s in ["detector", "manual", "tracker"]
                )

            others = (
                " ".join(
                    v
                    for k, v in zip(methods, "DS TB P B R L N S".split())
                    if saved[key(r)][k]["mph"]
                )
                or "—"
            )
            candidate = r["tiered"]
            result = (
                fmt(candidate["mph"]) + " " + candidate["tier"]
                if candidate["mph"]
                else r["loose"]["reason"]
            )
            print(
                f"|{r['video']} · {r['track']}|{counts('counts')}|{counts('base_counts')}|{a['outside']}|{a['clipped']}|{a['usable']} → {a['n']}|{fmt(a['feet'])}|{fmt(a['seconds'])}|{a['reason']}|{others}|{sum(r['interpolation'].values())}|{result}|"
            )
        print()
