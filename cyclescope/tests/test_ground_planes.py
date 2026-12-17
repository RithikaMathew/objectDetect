import json
from fastapi.testclient import TestClient
from cyclescope.service import main, speed_methods


def test_shared_approval(tmp_path, monkeypatch):
    jid = "abcdefghij"
    data = tmp_path / "jobs"
    (data / jid).mkdir(parents=True)
    monkeypatch.setattr(main, "DATA", data)
    monkeypatch.setattr(speed_methods, "partition", lambda jid: "development")
    client = TestClient(main.app)
    path = data / jid / "state.json"
    s = dict(id=jid, meta=dict(width=720, height=480))
    path.write_text(json.dumps(s))
    url = f"/api/jobs/{jid}/ground-planes"
    q = [[10, 20], [10, 200], [300, 20], [300, 200]]
    a = dict(
        mode="measured",
        surface="Road",
        length=50,
        width=12,
        corners=q,
        pair=0,
        revision="",
    )
    assert client.post(url, json=a).status_code == 200
    assert client.post(url, json=a).status_code == 409
    saved = TestClient(main.app).get(url).json()
    assert saved["areas"]["0/Road"]["width"] == 12
    assert path.read_text() == json.dumps(s)
    a.update(revision=saved["revision"], mode="automatic", width=None)
    assert client.post(url, json=a).status_code == 409
    gate = dict(lines=[q[:2], q[2:]], distance_feet=50)
    monkeypatch.setattr(main.gate_speed, "config", lambda *_: gate)
    assert client.post(url, json=a).status_code == 200
    assert len(list((tmp_path / "ground-planes").glob("*/*.json"))) == 2
    assert path.read_text() == json.dumps(s)
    monkeypatch.setattr(speed_methods, "partition", lambda jid: "test")
    assert client.post(url, json=a).status_code == 403
