"""Seed a new shared review directory, or connect to an existing one."""

from pathlib import Path
import hashlib
import json
import os
import shutil
import sys
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from cyclescope.service.shared_storage import MARKER, workspace

LOCAL = ROOT / "cyclescope/data/jobs"
PROFILE = ROOT / "cyclescope/orange.local.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_verified(source, target):
    fingerprint = digest(source)
    if target.exists():
        if digest(target) != fingerprint:
            raise RuntimeError(f"{target} differs. Use a new empty destination.")
    else:
        tmp = target.with_name(uuid.uuid4().hex + ".part")
        try:
            shutil.copyfile(source, tmp)
            if digest(tmp) != fingerprint:
                raise RuntimeError(f"Copy failed verification for {source}")
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
    return fingerprint


def seed(source, root):
    root.mkdir(exist_ok=True)
    if (root / "READY").exists():
        raise RuntimeError("Already initialized. Refusing to overwrite the library.")
    lock = root / ".initializing"
    lock.mkdir()
    try:
        jobs = root / "jobs"
        jobs.mkdir(exist_ok=True)
        manifest = {}
        for state in sorted(source.glob("*/state.json")):
            if state.is_symlink() or state.parent.is_symlink():
                raise ValueError(state)
            jid = state.parent.name
            record = json.loads(state.read_bytes())
            if record.get("status") != "ready":
                continue
            if record["id"] != jid or len(jid) != 10 or not jid.isalnum():
                raise ValueError(jid)
            folder = jobs / jid
            folder.mkdir(exist_ok=True)
            files = {}
            for name in (
                "state.json",
                "video.mp4",
                "interaction_frame_times.json",
                "review-playback.mp4",
                "review-playback.json",
            ):
                path = state.parent / name
                if path.is_symlink():
                    raise ValueError(path)
                if path.is_file():
                    files[name] = copy_verified(path, folder / name)
            manifest[jid] = files
            print(f"{len(manifest)} ready jobs copied and checked", flush=True)
        if not manifest or set(p.name for p in jobs.iterdir() if p.is_dir()) != set(
            manifest
        ):
            raise RuntimeError("Unexpected or empty job set. No workspace activated.")
        for jid, files in manifest.items():
            if digest(source / jid / "state.json") != files["state.json"]:
                raise RuntimeError(
                    f"{jid} changed during transfer. Pause editing before retrying."
                )
        (root / "initial.json").write_text(json.dumps(manifest, indent=2))
        (root / "READY").write_text(MARKER)
    finally:
        lock.rmdir()


def verify_mount(group):
    if group.name != "xiangyan":
        raise RuntimeError("Specify the xiangyan folder on Orange.")
    if sys.platform == "darwin":
        mounts = subprocess.check_output(["mount", "-t", "smbfs"], text=True)
        for line in mounts.splitlines():
            source, _, destination = line.partition(" on ")
            endpoint = source.split("@")[-1].lstrip("/").lower()
            mounted = Path(destination.split(" (")[0])
            server, _, share = endpoint.partition("/")
            if server not in ("smb.rc.ufl.edu", "exasmb.rc.ufl.edu"):
                continue
            if (share == "orange" and group == mounted / "xiangyan") or (
                share == "orange/xiangyan" and group == mounted
            ):
                return
        raise RuntimeError(
            "Connect to UF Orange in Finder and select the mounted xiangyan folder."
        )
    if not any(os.path.ismount(p) for p in (group, group.parent) if p != Path("/")):
        raise RuntimeError("Mount the UF Orange share and specify its xiangyan folder.")


def main():
    action = sys.argv[1]
    if action == "path":
        if PROFILE.exists():
            root = Path(json.loads(PROFILE.read_text())["root"])
            verify_mount(root.parent)
            workspace(root)
            print(root)
        return
    if action not in ("seed", "join") or len(sys.argv) != 3:
        raise ValueError("Expected seed or join and the mounted xiangyan directory.")
    group = Path(sys.argv[2]).resolve(strict=True)
    verify_mount(group)
    root = group / "cyclescope-review-v1"
    if PROFILE.exists() and json.loads(PROFILE.read_text())["root"] != str(root):
        raise RuntimeError("A different shared directory is configured.")
    if root.is_symlink():
        raise RuntimeError("Refusing a symbolic link as the workspace.")
    if action == "seed":
        if (LOCAL.parent.parent / ".share/share.pid").exists():
            pid = int((LOCAL.parent.parent / ".share/share.pid").read_text())
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                pass
            else:
                raise RuntimeError(
                    "Pause the existing sharing terminal before the one-time copy."
                )
        seed(LOCAL, root)
    workspace(root)
    probe = root / "jobs" / (".probe-" + uuid.uuid4().hex)
    probe.mkdir()
    probe.rmdir()
    if not PROFILE.exists():
        with PROFILE.open("x") as stream:
            json.dump({"root": str(root)}, stream)
    print("Shared review configured. Restart with bash cyclescope/start-team.sh")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError) as exc:
        sys.exit(f"Orange storage setup stopped: {exc}")
