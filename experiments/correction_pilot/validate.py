"""Verify the preview and classification cohorts without opening reserved recordings."""

from inventory import D, blocked, reserved, json
import csv
from collections import Counter


def load(name):
    return json.loads((D / name).read_bytes())


inventory = load("inventory.json")
assert len(reserved) == 31 and len(blocked) == 66
allowed = {(r["video"], r["track"]): r for r in inventory}
assert len(allowed) == len(inventory)
for r in inventory:
    assert r["video"] not in blocked and r["site"] != "Baxter"
    assert all(t["archive_recording"].split("/")[-1] != r["source"] for t in reserved)
rows = load("preview.json")
assert len(rows) == len({x["id"] for x in rows}) == 411
for x in rows:
    r = allowed[x["v"], x["t"]]
    if x["seed"] is not None:
        assert r["keys"][str(x["seed"])] == x["seedBox"]
    if x["status"] == "Screened":
        assert min(x["agreement"], x["reverse"]) >= 0.6 and str(x["f"]) not in r["keys"]
        assert not {"Edge", "Overlap"} & set(x["flags"])
assert {p.stem for p in (D / "images").glob("*.jpg")} == {
    f"{r['v']}-{r['f']}" for r in rows
}
pooled = [x for x in rows if x["status"] in ("Screened", "Human key")]
keys = {f"{r['v']}-{r['f']}" for r in pooled}
assert len(keys) == 50 and keys == set(load("completeness.json"))
assert len({(x["v"], x["t"]) for x in pooled}) == 27
assert (
    len(
        {
            (x["v"], x["f"])
            for x in pooled
            if not x["other"] and not load("completeness.json")[f"{x['v']}-{x['f']}"]
        }
    )
    == 13
)
pred = load("predictions.json")
for r in pred:
    assert allowed[r["video"], r["track"]]["cls"] == r["label"]
for row in csv.DictReader((D / "classification.csv").open()):
    cohort = [
        x
        for x in pred
        if x["sample"] == row["sample"] and row["site"] in ("Combined", x["site"])
    ]
    assert len(cohort) == int(row["n"])
    outcomes = Counter(
        (x["label"] == "cyclist", x[row["method"]] >= 0.5) for x in cohort
    )
    for k, pair in zip(
        ("tp", "tn", "fp", "fn"),
        [(True, True), (False, False), (False, True), (True, False)],
    ):
        assert outcomes[pair] == int(row[k])
print(
    "Verified exclusions, manual anchors, frame counts and all classification tables."
)
