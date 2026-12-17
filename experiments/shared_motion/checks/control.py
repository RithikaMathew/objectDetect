"""Apply the same no-new-pixels restriction to image-dependent development methods."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluate import *
from run import fingerprint

assert fingerprint() == (DEST / "frozen.sha256").read_text()


def control():
    refs = defaultdict(dict)
    for r in references("crossings"):
        refs[r["video"], r["track"]][r["line"]] = float(r["reference"])
    pairs = {(r["video"], r["track"]): r for r in references("speeds")}
    ids, allowed = roster()
    for v in ids:
        replay = json.loads((OUT / "phase1" / (v + ".json")).read_bytes())
        for t, aug, m, g in inputs(v, ids[v]):
            tid = str(t["id"])
            r = replay["riders"][tid]
            phase = {
                name: r["before" if name in METHODS[3:] else "after"][name]
                for name in METHODS
            }
            p = pairs.get((v, tid))
            yield from run_one(
                v,
                allowed[v]["site"],
                t,
                aug,
                m,
                g,
                r["before"],
                phase,
                {},
                refs[v, tid],
                float(p["reference"]) if p else None,
                clock(v, m) if p and p["clock"] == "PTS" else [],
                "no new pixels",
            )


rows = list(control())
save("no_pixels_summary", list(summarize(rows)))
