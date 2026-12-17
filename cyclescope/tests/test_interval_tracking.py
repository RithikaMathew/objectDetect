import json
from pathlib import Path
from fastapi.testclient import TestClient
from cyclescope.service import interval_tracking as ir, main


def test_restricted_cases(monkeypatch):
    client = TestClient(main.app)
    monkeypatch.setattr(ir.speed_methods, "partition", lambda v: "test")
    assert client.get("/api/jobs/16f2efafd3/interval-recovery/4562").status_code == 403
    monkeypatch.setattr(ir.speed_methods, "partition", lambda v: "dev")
    assert client.get("/api/jobs/16f2efafd3/interval-recovery/999").status_code == 404


def test_refresh(tmp_path, monkeypatch):
    monkeypatch.setattr(ir, "_preview", {})
    case = {"video": "0123456789", "track": "3"}
    path = tmp_path / "state.json"
    path.write_text('{"revision":1}')
    calls = []

    def calculate(state, *args):
        calls.append(state["revision"])
        return dict(value=state["revision"])

    monkeypatch.setattr(ir, "recover", calculate)
    for _ in range(2):
        assert ir.preview(tmp_path, case, False)["value"] == 1
    path.write_text('{"revision":2}')
    assert ir.preview(tmp_path, case, False)["value"] == 2
    ir.preview(tmp_path, case, True)
    assert calls == [1, 2, 2]


def test_saved_proposals():
    rows = json.loads((ir.D / "proposals.json").read_bytes())
    assert len(rows) == 11
    for r in rows:
        assert ir.speed_methods.partition(r["video"]) != "test"
        if r["overlaps"]:
            assert r["selected"] == "4566" and r["confidence"] == "identity review"
        else:
            assert r["results"][r["selected"]]["mph"] > 0


def test_manual_override(tmp_path, monkeypatch):
    import pytest

    case = next(r for r in ir.cases() if r["video"] == "48ab20c30b")
    folder = ir.repository.ROOT / "cyclescope/data/jobs" / case["video"]
    clip = Path.home() / "cycle-dev-clips" / f"{case['video']}.mp4"
    if not (clip.exists() and (folder / "state.json").exists()):
        pytest.skip("development footage unavailable")
    state = json.loads((folder / "state.json").read_bytes())
    monkeypatch.setattr(ir.video_cache, "ensure", lambda *_: clip)
    monkeypatch.setattr(ir, "_preview", {})
    tmp = tmp_path / "state.json"
    tmp.write_text(json.dumps(state))
    before = ir.preview(tmp_path, case, False)
    rider = next(t for t in state["tracks"] if str(t["id"]) == case["track"])
    f = case["mid"]
    b = [180, 300, 298, 408]
    rider.setdefault("keys", {})[str(f)] = b
    tmp.write_text(json.dumps(state))
    after = ir.preview(tmp_path, case, False)
    assert after["version"] != before["version"]
    for path in after["paths"].values():
        assert path[f] == b
    assert after["results"]["combined"] != before["results"]["combined"]
    assert tmp.read_text() == json.dumps(state)
