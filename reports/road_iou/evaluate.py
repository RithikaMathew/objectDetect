"""Run from repo root with cyclescope/.venv/bin/python reports/road_iou/evaluate.py."""

import subprocess, base64, html
import csv, json, sys, hashlib, collections, re
from pathlib import Path
from unittest.mock import patch
import numpy as np
import cv2

out = Path(__file__).resolve().parent
root = out.parents[1]
sys.path.insert(0, str(root))
from cyclescope.service import (
    facility_drafts as fd,
    speed_methods,
    gate_speed,
    library,
    repository,
    location_results,
)

profile = root / "cyclescope/config/camera_regions.json"
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
before = digest(profile)
refs = {}
for r in json.loads(profile.read_bytes()):
    refs.setdefault(r["camera"]["location"], r)


def legacy_mask(mask, image):
    hsv = cv2.cvtColor(cv2.GaussianBlur(image, (9, 9), 0), cv2.COLOR_BGR2HSV)
    green = cv2.inRange(hsv, (16, 38, 23), (93, 255, 255))
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    green = cv2.morphologyEx(green, cv2.MORPH_CLOSE, np.ones((11, 61), np.uint8))
    m = mask.copy()
    m[(green > 0) & (m != 8)] = 9
    return m


def masks(rows, shape):
    d = collections.defaultdict(lambda: np.zeros(shape, np.uint8))
    for r in rows:
        label = re.sub(r"\s*\d+$", "", r["type"].lower())
        key = {
            "main road": "road",
            "road": "road",
            "travel lane": "road",
            "path": "path",
            "shared-use path": "path",
            "bike lane": "bike",
        }.get(label, label)
        cv2.fillPoly(d[key], [np.int32(r["points"])], 1)
    return d


def save(name, rows):
    with (out / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


rows = []
inventory = []
panels = []
standalone = root / "cyclescope/data/jobs/e1e789608c/video.mp4"
standalone_hash = digest(standalone.parent / "state.json")
for path in sorted((root / "cyclescope/data/jobs").glob("*/camera-still-v1.jpg")) + [
    standalone
]:
    v = path.parent.name
    if speed_methods.partition(v) == "test":
        continue
    state = json.loads((path.parent / "state.json").read_bytes())
    site = library.location(state)
    if path == standalone:
        site = "Colonial upload"
        refs[site] = dict(
            camera=dict(image_size=[720, 480]),
            regions=state["regions"],
            source_job_id=v,
            id="local",
        )
        content = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-ss",
                "1",
                "-i",
                str(path),
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "mjpeg",
                "-q:v",
                "3",
                "pipe:1",
            ]
        )
    else:
        content = path.read_bytes()
    if site not in refs or state.get("research_label_only"):
        continue
    item = refs[site]
    im = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
    shape = im.shape[:2]
    assert list(shape[::-1]) == item["camera"]["image_size"]
    gate = gate_speed.config(root, state)
    facilities = sorted(
        {
            f
            for group in location_results.references(root, site)
            for f in group["facilities"]
            if f and f != "Unknown"
        }
    )
    latest = fd.refine(fd.predict(content), site, gate, facilities, im)
    # Capture the same native-resolution argmax by bypassing terrain processing.
    with patch.object(fd, "classify_terrain", lambda m, im: m):
        raw = fd.predict.__wrapped__(content)
    newer = fd.classify_terrain(raw, im)
    labels = " ".join([site, *facilities]).lower()
    hint = (
        ["Path"]
        if "path" in labels or "trail" in labels
        else ["Bike lane"]
        if "bike lane" in labels
        else ["Shoulder"]
        if "shoulder" in labels
        else []
    )
    # Old label precedence and optional marking pass, same gate and vectorization.
    old = fd.refine(legacy_mask(raw, im), "", gate, hint)
    prev = fd.refine(newer, "", gate, hint, im if "bike lane" in labels else None)
    gt = masks(item["regions"], shape)
    primary = v == item["source_job_id"] or site == "Pleasant Hill Path"
    inventory.append(
        dict(
            site=site,
            video=v,
            primary=primary,
            reference=item["source_job_id"],
            revision=item["id"],
            excel="|".join(facilities),
            gate=bool(gate and gate.get("lines")),
            still_sha256=hashlib.sha256(content).hexdigest(),
            proposals="|".join(r["name"] for r in latest),
        )
    )
    panels.append(
        dict(
            site=site,
            video=v,
            primary=primary,
            jpeg=base64.b64encode(content).decode(),
            ref=item["regions"],
            latest=latest,
            legacy=old,
        )
    )
    if site == "Edgewater N":
        for ref in item["regions"]:
            print(
                ref["name"],
                "shared vertices",
                max(
                    len(set(map(tuple, ref["points"])) & set(map(tuple, r["points"])))
                    for r in latest
                ),
                "of",
                len(ref["points"]),
            )
    for method, preds in [
        ("legacy", old),
        ("previous", prev),
        ("latest", latest),
        ("no_gate", fd.refine(newer, site, None, facilities, im)),
        ("no_hints", fd.refine(newer, "", None, [])),
    ]:
        pm = masks(preds, shape)
        for k, a in gt.items():
            b = pm[k]
            inter = int((a & b).sum())
            union = int((a | b).sum())
            others = {
                c: round(float((a & p).sum() / a.sum()), 3)
                for c, p in pm.items()
                if c != k and (a & p).any()
            }
            rows.append(
                dict(
                    site=site,
                    video=v,
                    primary=primary,
                    method=method,
                    facility=k,
                    intersection=inter,
                    union=union,
                    ref_px=int(a.sum()),
                    pred_px=int(b.sum()),
                    iou=inter / union,
                    other_overlap=json.dumps(others),
                )
            )
assert before == digest(profile) and standalone_hash == digest(
    standalone.parent / "state.json"
)
save("frames.csv", inventory)
save("scores.csv", rows)
print(before)
(out / "overlays.html").write_text(
    """<!doctype html><meta charset="utf-8"><title>CycleScope • Facility overlap</title>
<style>body{font:16px system-ui;background:#112633;color:#eee;max-width:980px;margin:3em auto;padding:0 2%}select,button{font:inherit;border-radius:6px;padding:7px;margin:5px}svg{display:block;width:100%;margin:1em auto;background:#111}label{margin-right:1em}</style>
<h1>Road segment review</h1>
<select id="site"></select><select id="kind"></select><select id="method"><option value="latest">Current</option><option value="legacy">Original rules</option></select>
<p><label style="color:#00ffff"><input type="checkbox" id="ref" checked>Saved reference</label><label style="color:#ffbc49"><input type="checkbox" id="pred" checked>Automatic</label><b id="score"></b></p>
<svg id="pic" viewBox="0 0 720 480"></svg>
<p>Only labeled classes are scored. Additional frames reuse the camera polygons. Check for camera movement. Edgewater may contain edited suggestions. Pleasant Hill uses alternate development frames.</p>
<script>
const panels="""
    + json.dumps(panels).replace("</", "<\\/")
    + """, scores="""
    + json.dumps(rows)
    + """;
const el=id=>document.getElementById(id);
panels.forEach((p,i)=>el('site').add(new Option(p.site+' • '+p.video+(p.primary?'':' • extra'),i)));
function draw(){
const p=panels[el('site').value],k=el('kind').value,m=el('method').value;
const layer=(a,c)=>a.filter(r=>r.type.toLowerCase().replace(/ *[0-9]+$/,'').replace(/^(main road|travel lane)$/,'road').replace('shared-use path','path').replace('bike lane','bike')===k).map(r=>'<polygon points="'+r.points.map(x=>x.join(',')).join(' ')+'" stroke="'+c+'" stroke-width="2" fill="'+c+'" fill-opacity="0.12"/>').join('');
el('pic').innerHTML='<image width="720" height="480" href="data:image/jpeg;base64,'+p.jpeg+'"/>'+(el('pred').checked?layer(p[m],'#ffbc49'):'')+(el('ref').checked?layer(p.ref,'cyan'):'');
el('score').textContent='IoU '+(100*scores.find(x=>x.video===p.video&&x.method===m&&x.facility===k).iou).toFixed(1)+'%';
}
function change(){el('kind').replaceChildren();scores.filter(x=>x.video===panels[el('site').value].video&&x.method==='latest').forEach(x=>el('kind').add(new Option(x.facility,x.facility)));draw()}
el('site').onchange=change;['kind','method','pred','ref'].forEach(id=>el(id).onchange=draw);change()</script>"""
)
