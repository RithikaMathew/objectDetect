"""Verify the website comparison response using the frozen, unrounded evidence."""

from recovery_study import *
from cyclescope.service import atomic_speed
from cyclescope.service.speed_registry import ATOMIC


def verify(stage):
    rows = read(DEST / (stage + "_detail.csv"))
    raw = read(SRC / (stage + "_detail.csv"))
    assert len(rows) == len(raw)
    pairs = {
        (r["video"], r["track"]): int(r["pair"]) // 2
        for r in read(HERE.parent / "boundary_speed/results/coverage_baxter_detail.csv")
    }
    grouped = defaultdict(lambda: defaultdict(list))
    for r, a in zip(rows, raw):
        assert all(r[k] == a[k] for k in ["video", "track", "line", "unit", "method"])
        grouped[r["video"]][r["track"]].append((r, a))
    checks = []
    for v, riders in grouped.items():
        folder = ROOT / "cyclescope/data/jobs" / v
        state = json.loads((folder / "state.json").read_bytes())
        gates = gate_speed.pairs(gate_speed.config(ROOT, state))
        signals = (
            json.loads((SRC / "signals" / (v + ".json")).read_bytes())
            if stage == "dev"
            else {}
        )
        pts = speed_methods.playback_pts(state["meta"], folder)
        for tid, records in riders.items():
            track = next(t for t in state["tracks"] if str(t["id"]) == tid)
            gate = gates[pairs.get((v, tid), 0)]

            def values(col):
                return {
                    k: {
                        r["line"]: dict(
                            frame=float(a[col]),
                            pts=float(
                                np.interp(float(a[col]), np.arange(len(pts)), pts)
                            )
                            if pts
                            else None,
                        )
                        for r, a in records
                        if r["method"] == k and r["unit"] == "frames" and a[col]
                    }
                    for k in ATOMIC
                }

            live = dict(
                methods=values("before"),
                recovery_evidence=dict(
                    shared=values("shared"), signals=signals.get(tid, {})
                ),
            )
            response = atomic_speed.comparison(state, track, gate, folder, live)
            table = {q["id"]: q for q in response["methods"]}
            for r, a in records:
                method = table[r["method"]]
                actual = (
                    method["mph"]
                    if r["unit"] == "mph"
                    else next(
                        (
                            p["frame"]
                            for p in method["crossings"]
                            if p["line"] == int(r["line"])
                        ),
                        None,
                    )
                )
                expected = float(r["recovery"]) if r["recovery"] else None
                ok = actual == expected or (
                    actual != None
                    and expected != None
                    and abs(actual - expected) < 1e-5
                )
                checks.append(
                    dict(
                        video=v,
                        track=tid,
                        method=r["method"],
                        unit=r["unit"],
                        line=r["line"],
                        actual=actual,
                        expected=expected,
                        match=ok,
                        source=method["provenance"],
                    )
                )
    write(stage + "_parity.csv", checks)
    print(stage, len(checks), sum(q["match"] for q in checks), flush=True)


if __name__ == "__main__":
    verify("dev")
    verify("baxter")
