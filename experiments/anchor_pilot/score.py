"""Only this final stage opens the human reference boxes."""

from recover import *
from collections import Counter
from scipy.optimize import linear_sum_assignment

refs = [
    r
    for r in json.load(open(D.parent / "correction_pilot/preview.json"))
    if r["kind"] == "Manual"
]
R = ROOT / "reports/anchor_pilot"
R.mkdir(exist_ok=True)


def table(name, rows):
    with open(R / name, "w") as stream:
        wr = csv.DictWriter(stream, fieldnames=rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)


def hit(b, boxes):
    return max((iou(b, a) for a in boxes), default=0) >= 0.5


def match(rows, boxes):
    if not boxes:
        return set()
    scores = np.array([[iou(r["b"], b) for b in boxes] for r in rows])
    return {
        i
        for i, j in zip(*linear_sum_assignment(-(scores + 100 * (scores >= 0.5))))
        if scores[i, j] >= 0.5
    }


records = []
tests = []
counts = Counter()
for v in json.load(open(D / "videos.json")):

    def load(prefix):
        return json.load(open(D / (prefix + v + ".json")))

    d, t = load("")
    f, r, sam = load("sam-")
    verify = load("verify-")
    flow = load("flow-")

    def cyc(i):
        return [b["box"] for b in d.get(i, []) if b["cls"] == "cyclist"]

    frames = [int(i) for i in d if cyc(i)]
    k = max(t, key=lambda k: iou(r["box"], t[k].get(str(f), [0] * 4)), default=None)
    track = t.get(k, {})
    if not hit(r["box"], [track.get(str(f), [0] * 4)]):
        track = {}
    test = dict(
        video=v, anchors=sum(len(cyc(i)) for i in d), seed=f, score=round(r["score"], 3)
    )
    for sign, side in [(-1, "back"), (1, "forward")]:
        ix = [str(f + sign * j) for j in range(3, 91, 3)]
        available = [i for i in ix if i in track]
        test[side] = sum(i in sam for i in ix)
        test[side + "_ref"] = len(available)
        test[side + "_match"] = sum(
            i in sam and hit(sam[i], [track[i]]) for i in available
        )
    test["checks"] = len(verify)
    test["confirmed"] = sum(
        hit(sam[i], [a[:4] for a in boxes]) for i, boxes in verify.items()
    )
    test["additional"] = sum(
        hit(sam[i], [a[:4] for a in boxes]) and not hit(sam[i], cyc(i))
        for i, boxes in verify.items()
    )
    tests.append(test)
    for i, l in flow["out"].items():
        for key, seed, b in l:
            if hit(b, cyc(i)):
                continue
            counts["forward" if seed < int(i) else "backward"] += 1
            if seed < int(i) and any(
                h == key and g > int(i) and hit(b, [a]) for h, g, a in l
            ):
                counts["bridged"] += 1
    for frame in sorted({r["f"] for r in refs if r["v"] == v}):
        rows = [r for r in refs if r["v"] == v and r["f"] == frame]
        i = str(frame)
        base = cyc(i)
        boxes = [b for k, g, b in flow["out"].get(i, [])]
        aug = base + boxes + ([sam[i]] if i in sam else [])
        supported = []
        for key, seed, b in flow["out"].get(i, []):
            if (i in sam and hit(b, [sam[i]])) or any(
                h == key and (g - frame) * (seed - frame) < 0 and hit(b, [a])
                for h, g, a in flow["out"][i]
            ):
                supported.append(b)
        unique = []
        for b in aug:
            if not hit(b, unique):
                unique.append(b)
        matches = {
            name: match(rows, l)
            for name, l in [
                ("raw", base),
                ("any_class_person_or_cyclist", [x["box"] for x in d.get(i, [])]),
                ("tracked", [fs[i] for fs in t.values() if i in fs]),
                ("raw_flow", base + boxes),
                ("raw_sam", base + ([sam[i]] if i in sam else [])),
                ("union", aug),
                (
                    "raw_forward",
                    base + [b for k, g, b in flow["out"].get(i, []) if g < frame],
                ),
                (
                    "raw_backward",
                    base + [b for k, g, b in flow["out"].get(i, []) if g > frame],
                ),
                ("deduplicated", unique),
                ("raw_agreement", base + supported),
                (
                    "all_person_and_proposals",
                    aug + [x["box"] for x in d.get(i, []) if x["cls"] == "person"],
                ),
            ]
        }
        for j, row in enumerate(rows):
            records.append(
                dict(
                    site=row["site"],
                    video=v,
                    track=row["t"],
                    frame=frame,
                    nearest_any_cyclist_frames=min(abs(frame - g) for g in frames),
                    **{name: int(j in m) for name, m in matches.items()}
                )
            )
assert len(records) == len(refs) == 33
table("keys.csv", records)
table("seeds.csv", tests)
print(counts)
for site in sorted({r["site"] for r in records}) + ["all"]:
    rows = [r for r in records if site in ("all", r["site"])]
    print(
        site,
        len(rows),
        sum(r["nearest_any_cyclist_frames"] > 150 for r in rows),
        [sum(r[k] for r in rows) for k in matches],
    )
print({k: sum(t[k] for t in tests) for k in list(tests[0])[4:]})
