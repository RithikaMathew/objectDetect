"""Score only after candidate selection. The historical 151 estimates stay fixed."""

import csv, json
from pathlib import Path
from statistics import mean

D = Path(__file__).resolve().parent


def key(r):
    return r["video"], r["track"]


def write(file, rows):
    with (D / file).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


original = {
    key(r): r for r in csv.DictReader((D.parent / "trajectory_review/all.csv").open())
}
proposals = json.loads((D / "proposals.json").read_bytes())
assert {key(r) for r in proposals} == {
    k for k, r in original.items() if not r["tiered_mph"]
}
new = []
for r in proposals:
    a = original[key(r)]
    fit = r["results"][r["selected"]]
    manual = float(a["manual"])
    pred = fit["mph"]
    new.append(
        dict(
            site=a["site"],
            video=r["video"],
            track=r["track"],
            method=r["selected"],
            flag=r["confidence"],
            manual=manual,
            mph=pred,
            error=abs(pred - manual),
            first=fit["start"],
            last=fit["end"],
            **{
                k: r["results"].get(k, {}).get("mph")
                for k in (
                    "backward",
                    "forward",
                    "flow",
                    "sam",
                    "detector",
                    "combined",
                    "wheel",
                    "4565",
                    "4566",
                )
            },
        )
    )
write("errors.csv", new)
rows = []
for site in ["Combined", *sorted({r["site"] for r in original.values()})]:
    cohort = [r for r in original.values() if site in ("Combined", r["site"])]
    baseline = [
        abs(float(r["tiered_mph"]) - float(r["manual"]))
        for r in cohort
        if r["tiered_mph"]
    ]
    for label, flags in [
        ("before", []),
        ("corroborated", ["strict"]),
        ("active", ["strict", "motion review", "review"]),
        (
            "with_possible_match",
            ["strict", "motion review", "review", "identity review"],
        ),
    ]:
        add = [
            r["error"]
            for r in new
            if site in ("Combined", r["site"]) and r["flag"] in flags
        ]
        rows.append(
            dict(
                site=site,
                scenario=label,
                total=len(cohort),
                n=len(baseline + add),
                mae=mean(baseline + add),
                additional=len(add),
                additional_mae=mean(add) if add else None,
            )
        )
write("summary.csv", rows)
