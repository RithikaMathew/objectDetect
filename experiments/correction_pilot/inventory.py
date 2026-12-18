from pathlib import Path
import sys, json

D = Path(__file__).resolve().parent
root = D.parents[1]
sys.path.insert(0, str(root))
from cyclescope.service import video_cache, library, model_evidence

manifest = json.loads(
    (root / "reports/cyclescope_research/tire_contact/split_manifest.json").read_bytes()
)["videos"]
reserved = [r for r in manifest if r["split"] == "test"]
blocked = {
    r["video_id"]
    for r in manifest
    if any(
        r["archive_recording"] == t["archive_recording"]
        or r["input_video_sha256"] == t["input_video_sha256"]
        for t in reserved
    )
}


def state(v):
    if v in blocked:
        raise ValueError("protected")
    folder = root / "cyclescope/data/jobs" / v
    s = json.loads((folder / "state.json").read_bytes())
    if any(
        s["remote_source"]["path"] == t["archive_recording"]
        or s["meta"].get("input_video_sha256") == t["input_video_sha256"]
        for t in reserved
    ):
        raise ValueError("protected")
    return s


def clip(v, s):
    d = root / "cyclescope/data/jobs" / v
    return (
        d / "video.mp4" if (d / "video.mp4").is_file() else video_cache.local_clip(d, s)
    )


if __name__ == "__main__":
    items = []
    for p in sorted((root / "cyclescope/data/library-summary-cache").glob("*.json")):
        v = p.stem
        if v in blocked:
            continue
        q = json.loads(p.read_bytes())["summary"]
        if (
            q["location"]
            not in (
                "Pleasant Hill Path",
                "Rinehart Path",
                "West Orange Path",
                "Aloma Path",
            )
            or q["status"] != "ready"
            or q.get("research_label_only")
        ):
            continue
        if not q["review_complete"] and v != "9a9d80f650":
            continue
        s = state(v)
        src = s["remote_source"]
        ev = model_evidence.for_state(root, s)
        for t in s["tracks"]:
            if t.get("merged_into") or t.get("suppressed"):
                continue
            active = not t.get("deleted")
            change = active and t.get("orig_cls") and t["orig_cls"] != t["cls"]
            deleted = not active and t["source"] == "repository"
            keys = t.get("keys", {}) if active else {}
            marked = (
                active
                and t["cls"] == "cyclist"
                and (len(t.get("speed_contacts", {})) >= 2 or keys)
            )
            if not (
                change
                or marked
                or deleted
                or keys
                or (active and t.get("review_method") == "explicit_confirmation")
            ):
                continue
            member = (ev[str(t["id"])]["members"] or [{}])[0]
            items.append(
                dict(
                    video=v,
                    site=library.location(s),
                    time=q["recording_clock"],
                    track=t["id"],
                    source=src["path"].split("/")[-1],
                    cls=t["cls"],
                    orig=t.get("orig_cls"),
                    changed=bool(change),
                    deleted=deleted,
                    keys=keys,
                    positive=bool(marked),
                    review=t.get("review_method"),
                    n=len(t["boxes"]),
                    **{
                        k: member.get(k)
                        for k in (
                            "detector_label",
                            "xclip_bicyclist",
                            "xclip_pedestrian",
                            "detector_mean_confidence",
                        )
                    },
                )
            )
    (D / "inventory.json").write_text(json.dumps(items))
    print(len(blocked), len(items), sum(len(x["keys"]) for x in items))
