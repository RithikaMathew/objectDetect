import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from cyclescope.service import shared_storage as storage
from cyclescope.scripts.orange import seed, verify_mount


@patch("cyclescope.scripts.orange.sys.platform", "darwin")
@patch("cyclescope.scripts.orange.subprocess.check_output")
def test_orange_mount_layouts(mount):
    for server in ("smb.rc.ufl.edu", "exasmb.rc.ufl.edu"):
        for share, volume in (("orange", "orange"), ("orange/xiangyan", "xiangyan")):
            mount.return_value = f"//user@{server}/{share} on /Volumes/{volume} (smbfs)"
            verify_mount(Path(f"/Volumes/{volume}/xiangyan" if volume == "orange" else "/Volumes/xiangyan"))
    for endpoint in ("other.example/orange/xiangyan", "smb.rc.ufl.edu/orange/other"):
        mount.return_value = f"//user@{endpoint} on /Volumes/xiangyan (smbfs)"
        with unittest.TestCase().assertRaises(RuntimeError):
            verify_mount(Path("/Volumes/xiangyan"))


class OrangeTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.src = Path(td.name) / "original"
        self.root = Path(td.name) / "team"
        self.jid = "1234567890"
        for jid, status in ((self.jid, "ready"), ("0000000000", "queued")):
            folder = self.src / jid
            folder.mkdir(parents=True)
            (folder / "state.json").write_text(
                json.dumps(dict(id=jid, status=status, tracks=[]))
            )
        (self.src / self.jid / "video.mp4").write_bytes(b"video")
        seed(self.src, self.root)
        self.path = storage.workspace(self.root) / self.jid / "state.json"

    def read(self):
        raw = self.path.read_bytes()
        return storage.loaded(json.loads(raw), raw)

    def test_seed(self):
        self.assertFalse((self.root / "jobs/0000000000").exists())
        self.assertEqual((self.path.parent / "video.mp4").read_bytes(), b"video")
        with self.assertRaises(RuntimeError):
            seed(self.src, self.root)

    def test_atomic(self):
        first, second = self.read(), self.read()
        first["edits"] = 1
        storage.store(self.path, first)
        with self.assertRaises(HTTPException):
            storage.store(self.path, second)
        self.assertEqual(self.read()["edits"], 1)
        with gzip.open(next((self.root / "history").glob("*/*.gz"))) as f:
            self.assertEqual(
                f.read(), (self.src / self.jid / "state.json").read_bytes()
            )
        (self.path.parent / ".editing").mkdir()
        with self.assertRaises(HTTPException):
            storage.store(self.path, first)

    def test_two_clients(self):
        app = FastAPI()
        storage.protect(app, self.root)
        url = "/api/jobs/" + self.jid

        @app.get(url)
        def read():
            return self.read()

        @app.post(url + "/tracks")
        def edit():
            state = self.read()
            state["tracks"].append({"id": 1})
            storage.store(self.path, state)
            return state

        key = "X-CycleScope-Version"
        with TestClient(app) as client:
            headers = {key: client.get(url).headers[key]}
            saved = client.post(url + "/tracks", headers=headers)
            self.assertEqual(saved.status_code, 200)
            self.assertNotEqual(saved.headers[key], headers[key])
            self.assertEqual(
                client.post(url + "/tracks", headers=headers).status_code, 409
            )
            self.assertEqual(client.post(url + "/tracks").status_code, 409)
            self.assertEqual(client.delete(url).status_code, 403)
            self.assertEqual(len(client.get(url).json()["tracks"]), 1)
            (self.root / "READY").unlink()
            self.assertEqual(client.get(url).status_code, 503)
