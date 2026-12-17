"""Score saved width predictions against references after replay."""

import csv, json
from pathlib import Path
from statistics import mean
from collections import defaultdict

D = Path(__file__).resolve().parent
rows = []


def number(v):
    return float(v) if v else None


def avg(xs):
    return mean(xs) if xs else None


def write(name, data):
    with (D / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=data[0], lineterminator="\n")
        w.writeheader()
        w.writerows(data)


for stage in ("dev", "baxter"):
    refs = defaultdict(dict)
    with (D.parent / f"recovery_only/results/{stage}_detail.csv").open() as f:
        for r in csv.DictReader(f):
            refs[r["video"], r["track"], r["method"]][r["line"]] = r
    for width in (0, "edge"):
        for r in json.loads(
            (
                (D if width else D.parent / "assisted_width") / f"{stage}{width}.json"
            ).read_text()
        ):
            v, t = r["video"], r["track"]
            for k in r["status"]:
                solo = k == "homography"
                ref = refs[v, t, "pose" if solo else k]
                assert set(ref) == {"", "1", "2"}
                for c in (
                    ["original", "recovery"] if not width and not solo else []
                ) + [f"h{width}"]:
                    h = c.startswith("h")
                    speed = (
                        r["predictions"][k if solo else k + "_H"]
                        if h
                        else number(ref[""][c])
                    )
                    hits = {
                        i: None if solo else number(ref[i]["recovery" if h else c])
                        for i in ("1", "2")
                    }
                    if h:
                        hits.update(r["frames"][k])
                    rows.append(
                        dict(
                            site=r["site"],
                            video=v,
                            track=t,
                            method=k,
                            config=c,
                            manual=float(ref[""]["reference"]),
                            mph=speed,
                            status=r["status"][k] if h else c,
                            **{f"frame{i}": x for i, x in hits.items()},
                            **{f"truth{i}": float(ref[i]["reference"]) for i in hits},
                        )
                    )
summary = []
for site in ["Combined", "Development", *sorted({r["site"] for r in rows})]:
    for k in dict.fromkeys(r["method"] for r in rows):
        solo = k == "homography"
        group = [
            r
            for r in rows
            if r["method"] == k
            and (
                site == "Combined"
                or site == r["site"]
                or site == "Development"
                and r["site"] != "Baxter"
            )
        ]
        for base in ("recovery", "original"):
            configs = ([] if solo else [base]) + ["h0", "hedge"]
            errors = {}
            times = {}
            used = {}
            for c in configs:
                sample = {
                    (r["video"], r["track"]): r for r in group if r["config"] == c
                }
                total = len(sample)
                errors[c] = {
                    i: r["mph"] - r["manual"]
                    for i, r in sample.items()
                    if r["mph"] is not None
                }
                times[c] = {
                    (i, j): abs(r["frame" + j] - r["truth" + j])
                    for i, r in sample.items()
                    for j in "12"
                    if r["frame" + j] is not None
                }
                used[c] = sum(r["status"] == "projected" for r in sample.values())
            common = set.intersection(*(set(e) for e in errors.values()))
            lines = {
                p
                for p in set.intersection(*(set(e) for e in times.values()))
                if p[0] in common
            }
            for c in configs:
                e = errors[c]
                m = [e[i] for i in sorted(common)]
                delta = [abs(e[i]) - abs(errors[configs[0]][i]) for i in common]
                summary.append(
                    dict(
                        site=site,
                        method=k,
                        baseline=base,
                        config=c,
                        total=total,
                        n=len(e),
                        mae=avg(list(map(abs, e.values()))),
                        bias=avg(list(e.values())),
                        lines=len(times[c]),
                        frames=avg(list(times[c].values())),
                        projected=used[c],
                        matched=len(m),
                        matched_mae=avg(list(map(abs, m))),
                        matched_bias=avg(m),
                        matched_lines=len(lines),
                        matched_frames=avg([times[c][i] for i in sorted(lines)]),
                        better=sum(x < -1e-8 for x in delta),
                        worse=sum(x > 1e-8 for x in delta),
                    )
                )
write("riders.csv", rows)
write("summary.csv", summary)
(D / "summary.json").write_text(json.dumps(summary, allow_nan=False) + "\n")
