"""Full image-to-website check using unmodified local videos and no saved predictions."""

from recovery_study import *
import tempfile, os, hashlib
from cyclescope.service import atomic_speed, speed_method_jobs as jobs


def run(stage):
    rows = read(DEST / (stage + "_detail.csv"))
    pairs = {
        (r["video"], r["track"]): int(r["pair"]) // 2
        for r in read(HERE.parent / "boundary_speed/results/coverage_baxter_detail.csv")
    }
    grouped = defaultdict(lambda: defaultdict(list))
    for r in rows:
        grouped[r["video"]][r["track"]].append(r)
    with tempfile.TemporaryDirectory() as d:
        os.environ.update(YOLO_CONFIG_DIR=d, MPLCONFIGDIR=d, YOLO_OFFLINE="true")
        sys.path.insert(0, str(jobs.DEPLOYMENT))
        import infer

        infer.torch.set_num_threads(4)
        infer.cv2.setNumThreads(1)
        checks = []
        scored = []
        for n, (v, riders) in enumerate(grouped.items(), 1):
            folder = ROOT / "cyclescope/data/jobs" / v
            state = json.loads((folder / "state.json").read_bytes())
            gates = gate_speed.pairs(gate_speed.config(ROOT, state))
            media = folder / "video.mp4"
            if not media.is_file():
                media = (
                    Path.home()
                    / ("cycle-dev-clips" if stage == "dev" else "cycle-baxter-clips")
                    / (v + ".mp4")
                )
            if not media.exists():
                raise FileNotFoundError(media)
            with media.open("rb") as stream:
                assert (
                    hashlib.file_digest(stream, "sha256").hexdigest()
                    == state["meta"]["input_video_sha256"]
                )
            pts = speed_methods.playback_pts(state["meta"], folder)
            for tid, records in riders.items():
                track = next(t for t in state["tracks"] if str(t["id"]) == tid)
                gate = gates[pairs.get((v, tid), 0)]
                assert jobs.can_run(state, track, gate)
                live = sr.infer_current(infer, state, track, gate, media, pts)
                # Match the worker's serialization of the method and evidence keys.
                live = json.loads(
                    json.dumps(live, default=lambda a: a.item(), allow_nan=False)
                )
                response = atomic_speed.comparison(state, track, gate, folder, live)
                table = {q["id"]: q for q in response["methods"]}
                if stage == "baxter":
                    clean, aug = sr.augmented(state, track)
                    ctx, _ = sr.context(clean, aug, state["meta"], gate, pts, False)
                    ev = live["recovery_evidence"]
                    original = live["methods"]
                    shared = ev.get("shared") or original
                    full = sr.apply(shared, {}, ev.get("signals", {}), ctx, 0, pts)
                    unguarded = sr.apply(
                        original, shared, ev.get("signals", {}), ctx, 0, pts
                    )
                for r in records:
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
                    if stage == "baxter":

                        def value(pred):
                            h = pred[r["method"]]
                            if r["unit"] == "frames":
                                return h.get(r["line"], {}).get("frame")
                            if len(h) != 2:
                                return None
                            a, b = h["1"]["frame"], h["2"]["frame"]
                            mph = speed([a, b], state["meta"], gate, pts)
                            if (
                                pred is full
                                and any(p.get("recovery") for p in h.values())
                                and mph
                                and (mph > 60 or (b - a) * ctx[7] <= 0)
                            ):
                                return None
                            return mph

                        scored.append(
                            dict(
                                site="Baxter",
                                video=v,
                                track=tid,
                                method=r["method"],
                                unit=r["unit"],
                                line=r["line"],
                                reference=float(r["reference"]),
                                original=value(original),
                                full=value(full),
                                unguarded=value(unguarded),
                                recovery=actual,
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
                            reference=r["reference"],
                        )
                    )
            print(n, v, len(checks), sum(not c["match"] for c in checks), flush=True)
            write(stage + "_fresh.csv", checks)
        if scored:
            write("baxter_fresh_detail.csv", scored)
            summary(scored, "baxter_fresh_summary.csv")


if __name__ == "__main__":
    run(sys.argv[1])
