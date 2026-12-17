"""Read-only review index for the eleven unresolved development tracks."""

import csv, json, sys
from pathlib import Path

D = Path(__file__).resolve().parent
root = D.parents[1]
sys.path.insert(0, str(root))
from cyclescope.service import speed_methods, gate_speed

notes = {
    (
        "16f2efafd3",
        "4562",
    ): "Deleted study track with one manual box at 72361. Active tracks #4565 and #4566 overlap here. The upper rider #4566 is a possible match. Confirm identity before considering any edits.",
    (
        "48ab20c30b",
        "5",
    ): "The light-shirted cyclist is visible at 19656. Detection begins at 19706, only seven frames before the second crossing. Check the earlier approach.",
    (
        "64c1071e31",
        "1",
    ): "There are no detector anchors between 2551 and 2578. Check the bright rider at 2577, then follow the bicycle through the pole shadow toward 2607.",
    (
        "8d8a7f7ee1",
        "3",
    ): "The first detection at 10201 comes after both crossings. The bright rider is visible at 10182. Check the approach and middle before the rider reaches the right edge.",
    (
        "9dca3bbe47",
        "3",
    ): "Two riders travel left. Verify the lower, light-shirted rider against the saved boxes. The display bridges 16742–16767 without intermediate detections.",
    (
        "b13b4a833d",
        "4",
    ): "The detector jumps from 10029 to 10061. Compare the inferred box at 10046 with the purple rider and keep the long shadow outside the box.",
    (
        "eaa6b9cbc7",
        "4",
    ): "The rider is visible at 20116 but detections begin at 20144. Check earlier positions through the tree shadows. The fit falls just 0.168 ft short.",
    (
        "106f56e8a1",
        "11",
    ): "The bicycle tows a trailer. Check the rider at 22205 before detection begins at 22250. Inspect whether the box alternately includes the trailer, shifting the bottom center. Avoid boxing the trailer as the cyclist.",
    (
        "16f958a74b",
        "4",
    ): "The light-shirted rider is visible at 19650 before detection starts at 19665. Check the bicycle outline separately from the long shadow.",
    (
        "bfbd4f0f1e",
        "1",
    ): "The light-shirted rider is visible at 3805. Detections start at 3821, near the second crossing. Check earlier positions away from the right edge.",
    (
        "bfbd4f0f1e",
        "4",
    ): "The dark rider is visible at 15416. Detection starts at 15438, five frames before the second crossing. Check earlier positions in the dim area.",
}
rows = []
raw = {(r["video"], r["track"]): r for r in json.loads((D / "dev.json").read_text())}
for r in csv.DictReader((D / "missing.csv").open()):
    if r["tiered_mph"]:
        continue
    v, t = r["video"], r["track"]
    assert speed_methods.partition(v) != "test"
    s = json.loads((root / "cyclescope/data/jobs" / v / "state.json").read_bytes())
    tr = next(a for a in s["tracks"] if str(a["id"]) == t)
    active = not tr.get("deleted") and not tr.get("suppressed")
    print(v, t, active, tr.get("deleted"), tr.get("suppressed"), tr.get("cls"))
    a = raw[v, t]
    lines = gate_speed.pairs(gate_speed.config(root, s))[0]["lines"]
    contacts = [tr["speed_contacts"][f"{i}_crossing"]["frame"] for i in (0, 1)]
    start, end = sorted(contacts)
    boxes = {
        f: [a["labels"][f] if int(f) not in a["stalled"] else "stalled", *b]
        for f, b in a["anchors"].items()
    }
    for f, b in a["display"].items():
        boxes.setdefault(f, ["inferred", *b])
    compare = {
        str(a["id"]): {b[0]: b[1:] for b in a["boxes"]}
        for a in s["tracks"]
        if not active and a["id"] in (4565, 4566) and not a.get("deleted")
    }
    rows.append(
        dict(
            compare=compare,
            active=active,
            site=r["site"],
            video=v,
            track=t,
            title=s["name"],
            fps=s["meta"]["fps"],
            contacts=contacts,
            mid=(start + end) // 2,
            lines=lines,
            boxes=boxes,
            begin=int(r["complete_start"]),
            last=int(r["complete_end"]),
            n=int(r["complete_n"]),
            seconds=round(float(r["complete_seconds"]), 3),
            feet=round(float(r["complete_feet"]), 3),
            reason=r["loose_reason"],
            note=notes[v, t],
        )
    )
assert len(rows) == len(notes)
(D / "unresolved.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=1) + "\n"
)
with (D / "unresolved.md").open("w") as f:
    print(
        """# Eleven cyclists without a full-width homography estimate

The review uses the saved experiment and sampled frames from ten recordings. All eleven have both manual crossing marks. These marks guide visual inspection only. No extra boxes have been drawn. The visible midpoints provide places to check identity and tracking. They do not establish that a new box is necessary or sufficient.

The most permissive fit still requires six positions, 0.30 seconds, six feet of travel and stable motion. The table shows the longest usable interval and its first failed check. Shorter windows were also unsuccessful. Frame numbers follow the CycleScope player. Open the location’s Homography Review tab beside Speed Analysis to inspect each recording.

|Location and recording|Cyclist|Crossings in time order|Usable frames|Positions|Travel and time|Failed check|What to inspect|
|---|---|---|---|---:|---|---|---|""",
        file=f,
    )
    for x in rows:
        print(
            f"|{x['title']} · {x['video']}|{x['track']}|{min(x['contacts'])}–{max(x['contacts'])}|{x['begin']}–{x['last']}|{x['n']}|{x['feet']} ft · {x['seconds']} s|{x['reason']}|{x['note']}|",
            file=f,
        )
