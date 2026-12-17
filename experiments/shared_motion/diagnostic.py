"""Use only evidence-matched cache records when full diagnostic videos are unavailable."""

from evaluate import *
from cyclescope.service import speed_method_jobs as jobs


def cache_match(folder, state, t, g, current):
    matches = []
    for p in sorted((folder / "speed-method-cache").glob(f"{t['id']}-*.json")):
        c = json.loads(p.read_bytes())
        artifacts = c["artifacts"]
        if any(
            artifacts.get(k) != val
            for k, val in current.items()
            if not k.endswith(
                ("/speed_method_jobs.py", "/live_speed.py", "/atomic_speed.py")
            )
        ):
            continue
        # Check the current cache schema, then the prior schema which included
        # the clock but predated manual_display_frames, then the legacy schema.
        if jobs.key_and_path(folder, state, t, g, artifacts)[1] == p:
            rank = 0
        elif jobs.key_and_path(folder, state, t, g, artifacts, legacy=True)[1] == p:
            rank = 2
        else:
            m = state["meta"]
            identity = {
                k: t.get(k) for k in ("id", "source", "boxes", "keys", "observations")
            }
            peers = jobs._serialized_peers(folder, state)
            data = dict(
                video=m["input_video_sha256"],
                identity=identity,
                gate=gate_speed.pairs(g)[0],
                artifacts=artifacts,
                peers=peers,
                camera=state.get("camera_view_name"),
                fps=m.get("fps"),
                clock=m.get("frame_timestamps_s") or jobs.clock_identity(folder),
            )
            key = hashlib.sha256(jobs._evidence_json(data, peers, t["id"]).encode()).hexdigest()
            if p.stem != f"{t['id']}-{key}":
                continue
            rank = 1
        matches.append((rank, p.name, c))
    if not matches:
        return None, "unavailable"
    rank, name, c = min(matches)
    return c, "schema" + str(rank) + " " + name


def baxter():
    current = jobs.versions()
    roster = defaultdict(dict)
    with (OUT / "coverage_baxter_detail.csv").open() as f:
        for row in csv.DictReader(f):
            roster[row["video"]][int(row["track"])] = int(row["pair"])
    assert sum(map(len, roster.values())) == 38
    for v, ids in roster.items():
        folder = ROOT / "cyclescope/data/jobs" / v
        state = json.loads((folder / "state.json").read_bytes())
        m = state["meta"]
        gates = gate_speed.pairs(gate_speed.config(ROOT, state))
        times = clock(v, m)
        for t in state["tracks"]:
            if t["id"] not in ids:
                continue
            g = gates[ids[t["id"]] // 2]
            cache, source = cache_match(folder, state, t, g, current)
            clean = {
                k: t[k]
                for k in (
                    "id",
                    "source",
                    "boxes",
                    "observations",
                    "keys",
                    "manual_display_frames",
                )
                if k in t
            }
            aug = merge_display(state, t, clean, live_speed.display_path(state, t))

            def predictions(track):
                result = {name: {} for name in METHODS}
                for corrected, name in enumerate(("original_box", "track_based")):
                    h = live_speed.estimate(
                        track,
                        m,
                        g,
                        times,
                        allow_gap=bool(corrected),
                        corrections=bool(corrected),
                    )[0]
                    result[name] = {
                        str(physical_lines(g["lines"]).index(i) + 1): p["frame"]
                        for i, p in h.items()
                    }
                result["direction_shift"] = {
                    str(i): p["frame"]
                    for i, p in predict_track(
                        track, g["lines"], m, times, CONFIG
                    ).items()
                }
                if cache:
                    for name in METHODS[3:]:
                        result[name] = {
                            k: p["frame"] for k, p in cache["methods"][name].items()
                        }
                return result

            before, phase = predictions(clean), predictions(aug)
            contacts = gate_speed.pair_track(t, g)["speed_contacts"]
            ref = {
                str(k): contacts[f"{i}_crossing"]["frame"]
                for k, i in enumerate(physical_lines(g["lines"]), 1)
            }
            target = speed(list(ref.values()), m, g, times)
            yield from run_one(
                v,
                "Baxter",
                clean,
                aug,
                m,
                g,
                before,
                phase,
                {},
                ref,
                target,
                times,
                source,
            )
