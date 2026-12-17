"""GET-only comparison of the running website against diagnostic Baxter records."""

from recovery_study import *
from urllib.request import urlopen
from urllib.parse import urlencode


def check():
    pairs = {
        (r["video"], r["track"]): int(r["pair"]) // 2
        for r in read(HERE.parent / "boundary_speed/results/coverage_baxter_detail.csv")
    }
    grouped = defaultdict(list)
    for r in read(DEST / "baxter_detail.csv"):
        grouped[r["video"], r["track"]].append(r)
    checks = []
    for (v, tid), records in grouped.items():
        state = json.loads(
            (ROOT / "cyclescope/data/jobs" / v / "state.json").read_bytes()
        )
        gate = gate_speed.pairs(gate_speed.config(ROOT, state))[pairs[v, tid]]
        print(v, tid, flush=True)
        query = urlencode(dict(pair_id=gate.get("pair_id", "")))
        with urlopen(
            f"http://localhost:5173/api/jobs/{v}/tracks/{tid}/speed-methods?{query}",
            timeout=45,
        ) as response:
            methods = {r["id"]: r for r in json.load(response)["methods"]}
        for r in records:
            m = methods[r["method"]]
            value = (
                m["mph"]
                if r["unit"] == "mph"
                else next(
                    (p["frame"] for p in m["crossings"] if p["line"] == int(r["line"])),
                    None,
                )
            )
            expected = float(r["recovery"]) if r["recovery"] else None
            ok = value == expected or (
                value is not None
                and expected is not None
                and abs(value - expected) < 1e-5
            )
            checks.append(
                dict(
                    video=v,
                    track=tid,
                    method=r["method"],
                    line=r["line"],
                    actual=value,
                    expected=expected,
                    match=ok,
                )
            )
    write("baxter_http.csv", checks)
    print(len(checks), sum(c["match"] for c in checks))


if __name__ == "__main__":
    check()
