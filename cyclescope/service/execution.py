"""Cooperative worker cancellation with owned subprocess groups."""
from contextlib import contextmanager
import os
import signal
import subprocess
import threading

class Cancelled(Exception):pass

class Control:
    def __init__(self):
        self.stop=threading.Event()
        self.done=threading.Event()
        self.future=None

controls={}
registry_lock=threading.Lock()
local=threading.local()

def register(jid):
    with registry_lock:
        if jid not in controls or controls[jid].done.is_set():controls[jid]=Control()
        return controls[jid]

@contextmanager
def scope(control):
    local.control=control
    try:yield
    finally:local.control=None;control.done.set()

def checkpoint():
    if getattr(local,'control',None) and local.control.stop.is_set():raise Cancelled()

def run(args, **kwargs):
    control=getattr(local,'control',None)
    if control is None:return subprocess.run(args,**kwargs)
    checkpoint()
    check=kwargs.pop('check',False)
    capture=kwargs.pop('capture_output',False)
    timeout=kwargs.pop('timeout',None)
    if capture:kwargs.update(stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    import time
    start=time.monotonic()
    process=subprocess.Popen(args,start_new_session=True,**kwargs)
    try:
        while True:
            checkpoint()
            try:
                stdout,stderr=process.communicate(timeout=.2)
                checkpoint()
                if check and process.returncode:raise subprocess.CalledProcessError(process.returncode,args,stdout,stderr)
                return subprocess.CompletedProcess(args,process.returncode,stdout,stderr)
            except subprocess.TimeoutExpired:
                if timeout and time.monotonic()-start>=timeout:raise subprocess.TimeoutExpired(args,timeout)
    except BaseException:
        if process.poll() is None:
            os.killpg(process.pid,signal.SIGTERM)
            try:process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL);process.communicate()
        raise


def stop_legacy(directory):
    """Recover pre-cancellation orphan workers, matching their exact input paths."""
    import shlex
    import time
    from pathlib import Path
    rows=subprocess.check_output(['ps','-axo','pid=,ppid=,args='],text=True)
    processes={}
    roots=[]
    inputs={str(Path(directory)/'upload'),str(Path(directory)/'video.mp4')}
    for row in rows.splitlines():
        fields=row.strip().split(None,2)
        if len(fields)<3:continue
        try:args=shlex.split(fields[2])
        except ValueError:continue
        pid,parent=int(fields[0]),int(fields[1]);processes[pid]=parent
        pipeline=any(Path(a).name=='xclip_overlay_v19_colonial.py' for a in args)
        ffmpeg=bool(args) and Path(args[0]).name in ('ffmpeg','ffprobe')
        if (pipeline or ffmpeg) and any(a in inputs for a in args):roots.append(pid)
    targets=set(roots)
    while True:
        extra={pid for pid,parent in processes.items() if parent in targets}-targets
        if not extra:break
        targets.update(extra)
    for sig in (signal.SIGTERM,signal.SIGKILL):
        for pid in targets:
            try:os.kill(pid,sig)
            except ProcessLookupError:pass
        if targets and sig==signal.SIGTERM:time.sleep(.3)


def wait(seconds, shutdown):
    import time
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        checkpoint()
        if shutdown.wait(min(.2,max(0,deadline-time.monotonic()))):return True
    checkpoint()
    return False
