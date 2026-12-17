"""Exercise the real API with a temporary private copy. No writes to the original job."""

from pathlib import Path
import os, shutil, tempfile, sys, hashlib, json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient

v = "64c1071e31"
tid = 467
src = ROOT / "cyclescope/data/jobs" / v / "state.json"
before = hashlib.sha256(src.read_bytes()).digest()
with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp) / "jobs" / v
    folder.mkdir(parents=True)
    shutil.copyfile(src, folder / "state.json")
    os.environ.pop("CYCLESCOPE_ORANGE", None)
    os.environ.update(
        DATA_DIR=str(folder.parent),
        MPLCONFIGDIR=temp,
        YOLO_CONFIG_DIR=temp,
        YOLO_OFFLINE="true",
    )
    from cyclescope.service import main, speed_method_jobs as jobs

    assert main.DATA == folder.parent
    client = TestClient(main.app)

    def run():
        s = main.load(v)
        t = main.get_track(s, tid)
        g = main.selected_timing_pair(s)
        versions = jobs.versions()
        k, p = jobs.key_and_path(folder, s, t, g, versions)
        assert not p.exists()
        jobs._run(k, p, folder, s, t, g, versions)
        assert p.exists(), jobs._errors
        response = client.get(f"/api/jobs/{v}/tracks/{tid}/speed-methods")
        assert response.status_code == 200
        data = response.json()
        assert data["live_inference"]["status"] == "ready"
        return k, {m["id"]: m for m in data["methods"]}

    key, first = run()
    response = client.post(
        f"/api/jobs/{v}/tracks/{tid}/keyframes",
        json=dict(frame=10685, box=[18, 293.6, 110, 373.8]),
    )
    assert response.status_code == 200, response.text[:200]
    key2, second = run()
    assert key != key2
    assert first["manual"]["crossings"] == second["manual"]["crossings"]
    assert len(second) == 9
    for name, m in second.items():
        if name == "manual":
            continue
        assert not m.get("historical")
        print(name, first[name]["mph"], m["mph"], m["assistance"])
    assert any(second[k]["mph"] != first[k]["mph"] for k in second if k != "manual")
assert hashlib.sha256(src.read_bytes()).digest() == before
