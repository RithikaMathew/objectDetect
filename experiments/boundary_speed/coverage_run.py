"""Local coverage study. The prediction functions receive no manual contacts."""

import sys, json, hashlib, csv
from pathlib import Path
import numpy as np
from phase1 import (
    OUT,
    ROOT,
    TIRE,
    inputs,
    roster,
    merge_display,
    gate_speed,
    live_speed,
)
from phase2 import physical, reliable
from candidates import predict
from stress import mask
from score import references, speed, write

sys.path.insert(0, str(TIRE / "round3/gate_c"))
from candidate_model import predict_track, physical_lines

DESIGN = TIRE / "round3/b2/final_evaluation_design.json"
CONFIG = json.loads(DESIGN.read_bytes())["settings"]
MODES = [
    "baseline",
    "legacy",
    "high",
    "medium",
    "cap0.45",
    "cap1",
    "cap2",
    "forward",
    "reverse",
    "both",
    "all",
]
TIERS = ["baseline", "high", "medium", "low"]


def clock(v, m):
    path = ROOT / "cyclescope/data/jobs" / v / "interaction_frame_times.json"
    pts = json.loads(path.read_bytes()).get("times") if path.exists() else []
    if not pts or not np.all(np.diff(pts) > 0):
        pts = m.get("frame_timestamps_s") or []
    return pts or list(np.arange(m["frames"]) / m["fps"])


def trial(v, t, aug, m, g, base, site, stress=False):
    boxes = reliable(t, aug)
    times = clock(v, m)
    lines = physical(g["lines"])
    bounds = [0, 0, m["width"], m["height"]]

    def make(dataset, base, boxes, bounds, keys):
        guesses = {
            k: predict(boxes, times, bounds, lines[int(k) - 1])
            for k in keys
            if k not in base
        }
        assisted = False
        if len(boxes) < 2 and dataset in ("dev", "Baxter"):
            # A single key can seed a moving visually tracked sequence.
            used = {f for f, _ in live_speed.anchors(aug)}
            path = {
                f: b
                for f, *b in aug["boxes"]
                if f in used and f not in aug["_display_speed"]
            }
            path.update(boxes)
            if len(path) >= 2:
                boxes = path
                assisted = True
                for k in guesses:
                    c = predict(path, times, bounds, lines[int(k) - 1])
                    c.update(
                        strict=None,
                        first_check=guesses[k]["first_check"],
                        assisted=True,
                    )
                    if "frame" in c:
                        c["tier"] = "low"
                    guesses[k] = c
        order = 0
        if len(boxes) >= 2:
            coords = np.array([boxes[f] for f in sorted(boxes)])
            x = coords[:, [0, 2]].mean(axis=1)
            n = max(1, min(8, len(x) // 3))
            order = np.sign(np.median(x[-n:]) - np.median(x[:n]))
        return dict(
            order=order,
            dataset=dataset,
            site=site,
            video=v,
            track=str(t["id"]),
            pair=g.get("line_offset", 0),
            base=base,
            guesses=guesses,
            keys=keys,
            m=m,
            g=g,
            times=times,
        )

    yield make("dev" if stress else "Baxter", base, boxes, bounds, ["1", "2"])
    if stress and len(boxes) >= 7:
        sign = 1 if boxes[max(boxes)][0] > boxes[min(boxes)][0] else -1
        k = "2" if sign == 1 else "1"
        if k in base:
            for offset in (0, 0.5):
                crop = mask(boxes, bounds, lines[int(k) - 1], sign, offset)
                if crop:
                    visible, region = crop
                    yield make(
                        "crop" + str(offset),
                        {i: f for i, f in base.items() if i != k},
                        visible,
                        region,
                        [k],
                    )


def development():
    trials = []
    ids, allowed = roster()
    for v in ids:
        replay = json.loads((OUT / "phase1" / (v + ".json")).read_bytes())["riders"]
        for t, aug, m, g in inputs(v, ids[v]):
            base = replay[str(t["id"])]["after"]["direction_shift"]
            trials.extend(trial(v, t, aug, m, g, base, allowed[v]["site"], True))
    refs = {
        (r["video"], r["track"], r["line"]): float(r["reference"])
        for r in references("crossings")
    }
    pairs = {(r["video"], r["track"]): r for r in references("speeds")}
    for r in trials:
        key = r["video"], r["track"]
        r["ref"] = {k: refs[key + (k,)] for k in r["keys"] if key + (k,) in refs}
        pair = pairs.get(key)
        r["target"] = (
            float(pair["reference"])
            if pair and (r["dataset"] == "dev" or r["base"])
            else None
        )
        if pair and pair["clock"] != "PTS":
            r["times"] = []
    return trials


def baxter():
    trials = []
    for path in sorted((ROOT / "cyclescope/data/jobs").glob("*/state.json")):
        state = json.loads(path.read_bytes())
        g = gate_speed.config(ROOT, state)
        name = (
            (state.get("remote_source") or {}).get("path")
            or state.get("name")
            or state["id"]
        )
        if (
            not g
            or "baxter"
            not in str((name, state.get("camera_view_name"), g.get("name"))).lower()
        ):
            continue
        m = state["meta"]
        v = state["id"]
        for t in state["tracks"]:
            if t.get("cls") != "cyclist" or t.get("deleted") or t.get("suppressed"):
                continue
            for pair in gate_speed.pairs(g):
                contacts = gate_speed.pair_track(t, pair).get("speed_contacts") or {}
                if not all(contacts.get(f"{i}_crossing") for i in (0, 1)):
                    continue
                clean = {
                    k: t[k]
                    for k in (
                        "id",
                        "source",
                        "boxes",
                        "observations",
                        "keys",
                        "manual_display_frames",
                    )
                    if k in t
                }
                aug = merge_display(state, t, clean, live_speed.display_path(state, t))
                base = {
                    str(k): p["frame"]
                    for k, p in predict_track(
                        aug, pair["lines"], m, clock(v, m), CONFIG
                    ).items()
                }
                (r,) = trial(v, clean, aug, m, pair, base, "Baxter")
                r["ref"] = {
                    str(k): contacts[f"{i}_crossing"]["frame"]
                    for k, i in enumerate(physical_lines(pair["lines"]), 1)
                }
                r["target"] = speed(list(r["ref"].values()), m, pair, r["times"])
                assert r["target"]
                trials.append(r)
    assert len(trials) == 38, len(trials)
    return trials


def select(c, mode):
    if mode == "legacy":
        return c["strict"]
    if "frame" not in c or mode == "baseline":
        return None
    if mode in ("high", "medium") and TIERS.index(c["tier"]) > TIERS.index(mode):
        return None
    if mode.startswith("cap") and c["seconds"] > float(mode[3:]):
        return None
    if mode in ("forward", "reverse") and c["kind"] != mode:
        return None
    if mode == "both" and c["kind"] == "interpolation":
        return None
    return c["frame"]


def evaluate(trials):
    rows = []
    audit = []
    for r in trials:
        common = {k: r[k] for k in ("dataset", "site", "video", "track", "pair")}
        for k, c in r["guesses"].items():
            audit.append(dict(**common, line=k, **c))
        for mode in MODES:
            hits = dict(r["base"])
            labels = {k: "baseline" for k in hits}
            for k, c in r["guesses"].items():
                f = select(c, mode)
                if f is not None:
                    hits[k] = f
                    labels[k] = "high" if mode == "legacy" else c["tier"]

            def add(unit, line, target, pred, tier):
                rows.append(
                    dict(
                        **common,
                        mode=mode,
                        unit=unit,
                        line=line,
                        target=target,
                        prediction=pred,
                        tier=tier,
                        error=None if pred is None else abs(pred - target),
                    )
                )

            for k, target in r["ref"].items():
                add("frames", k, target, hits.get(k), labels.get(k, "unsupported"))
            if r["target"] is not None:
                result = speed(
                    [hits.get(k) for k in ("1", "2")], r["m"], r["g"], r["times"]
                )
                if (
                    result
                    and len(r["base"]) < 2
                    and (hits["2"] - hits["1"]) * r["order"] <= 0
                ):
                    result = None
                if result and not 0 < result <= 60:
                    result = None
                add(
                    "mph",
                    "",
                    r["target"],
                    result,
                    max(labels.values(), key=TIERS.index) if result else "unsupported",
                )
    return rows, audit


def summarize(rows):
    output = []
    for dataset in sorted({r["dataset"] for r in rows}):
        for unit in ("frames", "mph"):
            for mode in MODES:
                subset = [
                    r
                    for r in rows
                    if r["dataset"] == dataset
                    and r["unit"] == unit
                    and r["mode"] == mode
                ]
                if not subset:
                    continue
                output.append(stats(dataset, unit, mode, subset))
                if mode == "all":
                    for tier in TIERS:
                        output.append(
                            stats(
                                dataset,
                                unit,
                                "only_" + tier,
                                [r for r in subset if r["tier"] == tier],
                            )
                        )

    return output


def stats(dataset, unit, mode, subset):
    e = np.array([r["error"] for r in subset if r["error"] is not None])
    d = dict(dataset=dataset, unit=unit, mode=mode, total=len(subset), count=len(e))
    for key, value in zip(
        ["mae", "median", "p95", "within1", "within2", "within3"],
        [
            np.mean(e),
            np.median(e),
            np.percentile(e, 95),
            *[100 * np.mean(e <= i) for i in (1, 2, 3)],
        ]
        if len(e)
        else [None] * 6,
    ):
        d[key] = round(value, 4) if value is not None else None
    return d


def digest():
    h = hashlib.sha256()
    for p in [
        Path(__file__),
        Path("candidates.py"),
        Path("boundary.py"),
        Path("phase1.py"),
        Path("phase2.py"),
        Path("score.py"),
        Path("stress.py"),
        DESIGN,
    ]:
        h.update(p.read_bytes())
    return h.hexdigest()


if __name__ == "__main__":
    stage = sys.argv[1]
    freeze = OUT / "coverage_freeze.txt"
    if stage == "dev":
        trials = development()
    elif stage == "baxter":
        assert freeze.read_text().strip() == digest()
        trials = baxter()
    else:
        raise ValueError(stage)
    rows, audit = evaluate(trials)
    prefix = "coverage_" + stage
    write(prefix + "_detail", rows)
    write(prefix + "_summary", summarize(rows))
    fields = dict.fromkeys(k for r in audit for k in r)
    write(prefix + "_audit", [fields | r for r in audit])
    if stage == "dev":
        freeze.write_text(digest() + "\n")
