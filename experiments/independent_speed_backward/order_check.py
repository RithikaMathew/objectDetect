"""Post-hoc review flag. Never modify the primary table or use reference times to flag."""

import csv
import json
from collections import defaultdict
from statistics import mean
from score_independent import OUT, cohort, table
from replay import load


def disagrees(anchors, frames):
    return (anchors[0] - anchors[1]) * (frames[0] - frames[1]) < 0


def main():
    anchors = {}
    for k, r in cohort().items():
        anchors[r["video"], str(r["track"]), r["line"] + 1] = load(k, False)[0][
            "anchor"
        ]
    grouped = defaultdict(dict)
    with (OUT / "crossings.csv").open() as f:
        for r in csv.DictReader(f):
            grouped[r["video"], r["track"], r["method"]][int(r["line"])] = r
    with (OUT / "speeds.csv").open() as f:
        items = list(csv.DictReader(f))
    flags = []
    for r in items:
        r["review_order"] = False
        if r["before"] or not r["after"]:
            continue
        v, t, m = r["video"], r["track"], r["method"]
        a = [anchors[v, t, i] for i in (1, 2)]
        p = [float(grouped[v, t, m][i]["after"]) for i in (1, 2)]
        if disagrees(a, p):
            r["review_order"] = True
            flags.append(
                dict(video=v, track=t, method=m, anchor_frames=a, proposed_frames=p)
            )
    table("order_sensitivity.csv", items)
    metrics = {}
    for method in sorted({r["method"] for r in items}):
        rows = [
            r
            for r in items
            if r["method"] == method and r["after"] and not r["review_order"]
        ]
        metrics[method] = dict(
            speeds=len(rows),
            mae=mean(abs(float(r["after"]) - float(r["reference"])) for r in rows)
            if rows
            else None,
        )
    result = dict(exploratory=True, flags=flags, metrics=metrics)
    (OUT / "order_sensitivity.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    main()
