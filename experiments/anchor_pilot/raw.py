import json, zipfile, csv, io
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
J = ROOT / "cyclescope/data/jobs"
manifest = json.load(
    open(ROOT / "reports/cyclescope_research/tire_contact/split_manifest.json")
)["videos"]
sealed = [r for r in manifest if r["split"] == "test"]


def check(v):
    assert v in json.loads((D / "videos.json").read_text())
    assert v not in {r["video_id"] for r in sealed}
    s = json.loads((J / v / "state.json").read_bytes())
    assert all(
        s["remote_source"]["path"] != r["archive_recording"]
        and s["meta"]["input_video_sha256"] != r["input_video_sha256"]
        for r in sealed
    )
    return s["meta"], s["remote_source"]["path"]


def raw(v):
    check(v)
    with zipfile.ZipFile(J / v / "remote-evidence.zip") as z:

        def get(name):
            return z.open(next(p for p in z.namelist() if p.endswith("/" + name)))

        det = {}
        for line in get("raw_detections.jsonl"):
            r = json.loads(line)
            for b in r["detections"]:
                if b["cls"] in ("cyclist", "person"):
                    det.setdefault(r["frame"], []).append(b)
        tracks = {}
        for a in csv.DictReader(io.TextIOWrapper(get("video_trajectories.csv"))):
            if int(a["coasted"]):
                continue
            x, y, w, h = [float(a[k]) for k in ["box_cx", "box_cy", "box_w", "box_h"]]
            tracks.setdefault(a["track_id"], {})[int(a["frame"]) - 1] = [
                x - w / 2,
                y - h / 2,
                x + w / 2,
                y + h / 2,
            ]
    return det, tracks


if __name__ == "__main__":
    for v in json.load(open(D / "videos.json")):
        d, t = raw(v)
        fs = [f for f in d if any(b["cls"] == "cyclist" for b in d[f])]
        print(
            v,
            len(t),
            len(fs),
            sum(i == 0 or f - fs[i - 1] > 30 for i, f in enumerate(fs)),
            sum(
                max(x["score"] for x in d[f] if x["cls"] == "cyclist") >= 0.5
                for f in fs
            ),
        )
        (D / (v + ".json")).write_text(json.dumps([d, t]))
