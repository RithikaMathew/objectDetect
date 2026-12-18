from inventory import D, json
from cyclescope.service.interval_tracking import iou
import cv2, collections, numpy as np, csv

inv = {
    (a["video"], a["track"]): a for a in json.loads((D / "inventory.json").read_text())
}
others = json.loads((D / "others.json").read_text())
rows = []


def add(v, t, f, b, kind, seed=None, **more):
    a = inv[v, t]
    key = f"{v}-{f}"
    other = [p for p in others[key] if p[0] != t]
    image = cv2.imread(str(D / "images" / (key + ".jpg")))
    lum = float(np.median(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)))
    box = [round(x, 2) for x in b] if b else None
    flags = []
    if lum < 60:
        flags.append("Dark frame")
    if b:
        if b[3] - b[1] < 40:
            flags.append("Small")
        if min(b[0], b[1], 720 - b[2], 480 - b[3]) <= 2:
            flags.append("Edge")
        if any(iou(b, x[2]) > 0.25 for x in other):
            flags.append("Overlap")
    row = dict(
        id=f"{v}-{t}-{f}-{seed}",
        v=v,
        t=t,
        f=f,
        b=box,
        kind=kind,
        seed=seed,
        site=a["site"],
        clock=a["time"],
        light="Day" if 8 <= int(a["time"][11:13]) < 18 else "Night",
        luma=lum,
        flags=flags,
        other=other,
        orig=a["orig"],
        cls=a["cls"],
        **more,
    )
    rows.append(row)
    return row


manual = collections.defaultdict(list)
for a in inv.values():
    for f, b in a["keys"].items():
        manual[a["video"], a["track"]].append((int(f), b))
for file in sorted((D / "sam").glob("*.json")):
    a = json.loads(file.read_text())
    v, t, f, b = [a[k] for k in ["video", "track", "frame", "box"]]
    add(v, t, f, b, "Manual", status="Human key")
    rev = json.loads((D / "return" / file.name).read_text())
    for r in a["rows"]:
        j = r["frame"]
        box = r["box"]
        rt = rev.get(str(j))
        agree = r["agreement"]
        x = add(
            v, t, j, box, "Propagated", seed=f, seedBox=b, agreement=agree, reverse=rt
        )
        if not box:
            reason = "No mask"
        elif j in inv[v, t]["keys"] or str(j) in inv[v, t]["keys"]:
            reason = "Human key exists"
        elif agree < 0.60:
            reason = "Flow disagreement"
        elif rt is None or rt < 0.60:
            reason = "Return disagreement"
        elif "Edge" in x["flags"]:
            reason = "Clipped"
        elif "Overlap" in x["flags"]:
            reason = "Identity check"
        elif (
            not 0.6
            <= ((box[2] - box[0]) * (box[3] - box[1])) / ((b[2] - b[0]) * (b[3] - b[1]))
            <= 1.6
        ):
            reason = "Size change"
        else:
            reason = "Candidate"
        x["status"] = reason
used = collections.defaultdict(list)
taken = set()
for x in sorted(
    [x for x in rows if x["status"] == "Candidate"],
    key=lambda x: -min(x["agreement"], x["reverse"]),
):
    k = x["v"], x["t"]
    side = (*k, x["f"] > x["seed"])
    if side in taken or any(
        abs(x["f"] - f) < 6 or (abs(x["f"] - f) <= 15 and iou(x["b"], b) > 0.55)
        for f, b in manual[k] + used[k]
    ):
        x["status"] = "Redundant"
    else:
        x["status"] = "Screened"
        used[k].append((x["f"], x["b"]))
        taken.add(side)
for r in json.loads((D / "examples.json").read_text()):
    add(
        r["video"],
        r["track"],
        r["frame"],
        r["box"],
        r["kind"],
        status="Check geometry" if r["kind"] == "Relabel" else "Check reason",
    )
(D / "preview.json").write_text(json.dumps(rows))
print(collections.Counter(x["status"] for x in rows))


def summary(a):
    return [
        len(a),
        len({(x["v"], x["f"]) for x in a}),
        len({(x["v"], x["t"]) for x in a}),
        len({x["v"] for x in a}),
        sum(x["light"] == "Day" for x in a),
        sum(x["light"] == "Night" for x in a),
        *[
            sum(k in x["flags"] for x in a)
            for k in ["Dark frame", "Small", "Edge", "Overlap"]
        ],
        sum(not x["other"] for x in a),
    ]


with (D / "coverage.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "location",
            "kind",
            "boxes_or_reviews",
            "unique_frames",
            "unique_tracks",
            "clips",
            "day",
            "night",
            "dark",
            "small",
            "edge",
            "overlap",
            "no_other_saved_tracks",
        ]
    )
    for site in ["All", *sorted({x["site"] for x in rows})]:
        a = [x for x in rows if site == "All" or site == x["site"]]
        for k in ["Manual", "Screened", "Pool", "Relabel", "Removal"]:
            w.writerow(
                [
                    site,
                    k,
                    *summary(
                        [
                            x
                            for x in a
                            if x["kind"] == k
                            or x["status"] == k
                            or (
                                k == "Pool" and x["status"] in ["Human key", "Screened"]
                            )
                        ]
                    ),
                ]
            )
