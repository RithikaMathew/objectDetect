"""Score only after prediction, with one common rider roster and timebase."""

from collections import defaultdict, Counter
import csv
import json
from pathlib import Path
from statistics import mean
import numpy as np
from evidence import WORK, ROOT, cohort, read, dev_guard
from cyclescope.service import location_results, speed_method_results
from replay import GEOMETRY, IMAGE

OUT = Path(__file__).resolve().parent / "results"
METHODS = GEOMETRY + IMAGE
LABELS = [
    "Original boxes",
    "Track path",
    "Direction Shift",
    "Direct Ridge",
    "Logistic",
    "Line strip",
    "Pose",
    "ResNet18",
]
NAMES = dict(zip(METHODS, LABELS))


def table(name, rows):
    with (OUT / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def clock(video):
    dev_guard.check(video, dev_guard.partition())
    folder = ROOT / "cyclescope/data/jobs" / video
    p = folder / "interaction_frame_times.json"
    if p.exists():
        d = read(p)
        if d.get("times") and np.all(np.diff(d["times"]) > 0):
            return d["times"]
    return read(folder / "state.json")["meta"].get("frame_timestamps_s") or []


def bootstrap(pairs):
    # Resample videos jointly to preserve before/after pairing and within-video correlation.
    groups = defaultdict(lambda: np.zeros(4))
    for r in pairs:
        for arm in (0, 1):
            v = r["after" if arm else "before"]
            if v is not None:
                groups[r["video"]][arm * 2 : arm * 2 + 2] += [
                    abs(v - r["reference"]),
                    1,
                ]
            else:
                groups[r["video"]] += 0
    g = np.array(list(groups.values()))
    totals = (
        np.random.default_rng(20261214).multinomial(
            len(g), np.ones(len(g)) / len(g), size=2000
        )
        @ g
    )
    a, b, c, d = totals[(totals[:, 1] > 0) & (totals[:, 3] > 0)].T
    return np.percentile(c / d - a / b, [2.5, 97.5]).tolist()


def score(rows, arm):
    errors = [abs(r[arm] - r["reference"]) for r in rows if r[arm] is not None]
    return len(errors), mean(errors) if errors else None, sum(e <= 2 for e in errors)


def number(n):
    return "—" if n is None else f"{n:.2f}"


def main():
    OUT.mkdir(exist_ok=True)
    records = cohort()
    results = {}
    for fold in range(3):
        for prefix in ("other", "cnn"):
            data = read(WORK / f"{prefix}-{fold}.json")
            assert set(map(int, data)) == {
                k for k, r in records.items() if r["fold"] == fold
            }
            for key, row in data.items():
                results.setdefault(int(key), row)["methods"].update(row["methods"])
    assert len(records) == 250 and all(
        set(r["methods"]) == set(METHODS) for r in results.values()
    )
    by_rider = defaultdict(list)
    crossing = []
    diagnostics = []
    for k, r in records.items():
        by_rider[r["video"], r["track"]].append(k)
        row = results[k]
        for m, s in row["methods"].items():
            after = s["retry"] or s["before"]
            crossing.append(
                dict(
                    video=r["video"],
                    site=r["site"],
                    track=r["track"],
                    line=r["line"] + 1,
                    fold=r["fold"],
                    method=m,
                    reference=r["human_frame"],
                    before=s["before"]["frame"],
                    after=after["frame"],
                )
            )
            for stage, run in s.items():
                if not run:
                    continue
                counts = row["base_counts" if stage == "before" else "expanded_counts"]
                for a in run["attempts"]:
                    diagnostics.append(
                        dict(
                            video=r["video"],
                            track=r["track"],
                            line=r["line"] + 1,
                            method=m,
                            stage=stage,
                            radius=a["radius"],
                            reason=a["reason"],
                            details=json.dumps(a),
                            pose_rejections_for_pass=json.dumps(run["support"]),
                            preprocessing_for_pass=json.dumps(counts),
                        )
                    )
    times = {v: clock(v) for v in sorted({video for video, _ in by_rider})}
    speeds = []
    for ref in speed_method_results.development_pairs():
        vid, tid = ref["video"], ref["track"]
        ids = by_rider.get((vid, tid), [])
        if not ids:
            continue
        assert len(ids) == 2 and len({records[k]["line"] for k in ids}) == 2
        a, b = ids
        r = records[a]
        assert r["distance_ft"] == records[b]["distance_ft"]
        fps = r["fps"]
        pts = times[vid] if ref["clock"] == "playback PTS" else []

        def velocity(frames):
            if None in frames:
                return None
            if pts and max(frames) < len(pts):
                stamps = np.interp(frames, np.arange(len(pts)), pts)
                dt = abs(stamps[1] - stamps[0])
            else:
                dt = abs(frames[1] - frames[0]) / fps
            return (
                float(r["distance_ft"] * 3600 / (5280 * dt)) if dt > 1 / fps else None
            )

        reference_check = velocity([records[k]["human_frame"] for k in ids])
        if reference_check is None or abs(reference_check - ref["reference"]) > 1e-3:
            raise ValueError(f"Reference clock mismatch for {vid}/{tid}")
        for m in METHODS:
            methods = [results[k]["methods"][m] for k in ids]
            before = velocity([s["before"]["frame"] for s in methods])
            after = velocity([(s["retry"] or s["before"])["frame"] for s in methods])
            speeds.append(
                dict(
                    video=vid,
                    site=r["site"],
                    track=tid,
                    method=m,
                    reference=ref["reference"],
                    before=before,
                    after=after,
                    clock="PTS" if pts else "FPS",
                )
            )
    assert len(speeds) == 124 * 8
    table("crossings.csv", crossing)
    table("speeds.csv", speeds)
    table("diagnostics.csv", diagnostics)
    facility = []
    summary = []
    workbook = {
        site: location_results.references(ROOT, site)[0]
        for site in sorted({r["site"] for r in speeds})
    }
    for m in METHODS:
        c = [r for r in crossing if r["method"] == m]
        p = [r for r in speeds if r["method"] == m]
        gains = [r for r in p if r["before"] is None and r["after"] is not None]
        for site, ref in workbook.items():
            for arm in ("before", "after"):
                vals = [r[arm] for r in p if r["site"] == site and r[arm] is not None]
                facility.append(
                    dict(
                        method=m,
                        site=site,
                        arm=arm,
                        workbook=ref["location"],
                        excel_n=ref["sample"],
                        excel_mph=ref["mean_mph"],
                        n=len(vals),
                        mean_mph=mean(vals) if vals else None,
                        difference_mph=mean(vals) - ref["mean_mph"] if vals else None,
                    )
                )
        low, high = bootstrap(p)
        seconds = 0
        for arm in ("before", "after"):
            stage = "before" if arm == "before" else "retry"
            seconds += sum(
                (r["methods"][m][stage] or {}).get("seconds", 0)
                for r in results.values()
            )
            nc, ec, ac = score(c, arm)
            nv, ev, av = score(p, arm)
            summary.append(
                dict(
                    method=m,
                    arm=arm,
                    crossings=nc,
                    frame_mae=ec,
                    within_2_frames=ac,
                    speeds=nv,
                    mph_mae=ev,
                    within_2_mph=av,
                    compute_seconds=seconds,
                    new_speed_mae=score(gains, "after")[1] if arm == "after" else None,
                    mae_delta_low=low if arm == "after" else None,
                    mae_delta_high=high if arm == "after" else None,
                )
            )
    table("facility.csv", facility)
    table("summary.csv", summary)
    (OUT / "predictions.json").write_text(json.dumps(results, allow_nan=False))
    stats = dict(
        split_sha256=dev_guard.SPLIT_SHA,
        checkpoints={p.name: dev_guard.sha(p) for p in sorted(WORK.glob("*.pt"))},
        decoded_frames_by_line=[
            sum(row[name]["decoded"] for row in results.values())
            for name in ("base_counts", "expanded_counts")
        ],
        requested_frames_by_line=[
            sum(row[name]["requested"] for row in results.values())
            for name in ("base_counts", "expanded_counts")
        ],
        preprocessing_seconds=[
            sum(r["preparation"][i] for r in results.values()) for i in (0, 1)
        ],
        videos=len(times),
        corrected_lines=sum(r["corrected"] for r in results.values()),
        lines_with_supplements=sum(
            r["supplemental_boxes"] > 0 for r in results.values()
        ),
        suppressed_neighbor_crops=sum(
            r["expanded_counts"].get("isolated", 0) for r in results.values()
        ),
        clocks=dict(Counter(r["clock"] for r in speeds if r["method"] == METHODS[0])),
    )
    (OUT / "run.json").write_text(json.dumps(stats, indent=2))
    print(stats)
    for a, b in zip(summary[::2], summary[1::2]):
        print(
            a["method"],
            *[f"{number(a[k])}/{number(b[k])}" for k in list(a)[2:9]],
            number(b["new_speed_mae"]),
        )


if __name__ == "__main__":
    main()
