"""One-terminal shared review; Ctrl+C stops public access."""
import json
import os
from pathlib import Path
import secrets
import signal
import shlex
import shutil
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]
PRIVATE=ROOT/'cyclescope/.share'


def listening(port):
    with socket.socket() as connection:return connection.connect_ex(('127.0.0.1',port))==0


def main():
    PRIVATE.mkdir(exist_ok=True,mode=0o700);PRIVATE.chmod(0o700)
    tailscale=shutil.which('tailscale');daemon=shutil.which('tailscaled')
    if not tailscale or not daemon:raise RuntimeError('First install the sharing tool: brew install tailscale')
    if not (ROOT/'cyclescope/frontend/node_modules').is_dir():
        subprocess.run(['npm','ci','--prefix','cyclescope/frontend'],cwd=ROOT,check=True)
    subprocess.run(['npm','run','build','--prefix','cyclescope/frontend'],cwd=ROOT,check=True)
    try:
        with urlopen('http://127.0.0.1:8100/api/config',timeout=10) as response:
            if not json.load(response).get('shared_storage'):raise RuntimeError('Orange review required')
    except OSError:raise RuntimeError('First start CycleScope in another terminal: bash cyclescope/start-team.sh')
    if listening(8765):raise RuntimeError('Port 8765 is already in use. Stop the previous sharing terminal first.')
    credentials=PRIVATE/'orange-reviewer.json'
    if not credentials.exists():
        with open(credentials,'x',opener=lambda path,flags:os.open(path,flags,0o600)) as stream:
            json.dump(dict(username='reviewer',password=secrets.token_urlsafe(24)),stream)
    login=json.loads(credentials.read_text())
    cmd=[tailscale,'--socket='+str(PRIVATE/'tailscaled.sock')]
    status=subprocess.run(cmd+['status','--json'],capture_output=True,text=True)
    if status.returncode and not status.stdout.lstrip().startswith('{'):
        (PRIVATE/'tailscaled.sock').unlink(missing_ok=True)
        with (PRIVATE/'tailscaled.log').open('ab') as log:
            subprocess.Popen([daemon,'--tun=userspace-networking','--socket='+str(PRIVATE/'tailscaled.sock'),
                '--state='+str(PRIVATE/'tailscaled.state'),'--statedir='+str(PRIVATE)],stdout=log,stderr=log,start_new_session=True)
        for _ in range(50):
            if (PRIVATE/'tailscaled.sock').exists():break
            time.sleep(.1)
    (PRIVATE/'share.pid').write_text(str(os.getpid()))
    print('Complete the Tailscale login in your browser if prompted.',flush=True)
    subprocess.run(cmd+['up','--hostname=cyclescope-review','--accept-dns=false'],check=True)
    env={**os.environ,'CYCLESCOPE_PUBLIC':'1','CYCLESCOPE_ACCESS_USER':login['username'],
         'CYCLESCOPE_ACCESS_PASSWORD':login['password'],
         'CYCLESCOPE_ACCESS_MIN_LENGTH':str(login.get('minimum_length',16)),
         'CYCLESCOPE_PUBLIC_EDITS':'1' if login.get('public_edits') is True else '0',
         'CYCLESCOPE_SHARE_ANONYMOUS':'0' if login.get('login_required',True) else '1'}
    gateway=subprocess.Popen([sys.executable,'-m','uvicorn','cyclescope.service.share_gateway:create_app',
        '--factory','--host','127.0.0.1','--port','8765'],cwd=ROOT,env=env)
    funnel=None;awake=None
    try:
        for _ in range(100):
            if gateway.poll() is not None:raise RuntimeError('Sharing entrance failed to start')
            if listening(8765):break
            time.sleep(.1)
        else:raise RuntimeError('Sharing entrance did not become ready')
        if sys.platform=='darwin':awake=subprocess.Popen(['caffeinate','-i','-w',str(gateway.pid)])
        print('Share the HTTPS link below privately with authorized reviewers.',flush=True)
        if not login.get('login_required',True):
            print('No sign-in. Public editing enabled.' if login.get('public_edits') else 'No sign-in. Public viewing only.',flush=True)
        elif os.getenv('CYCLESCOPE_SHARE_QUIET_CREDENTIALS')=='1':
            print('Reviewer login is stored privately in cyclescope/.share/orange-reviewer.json',flush=True)
        else:
            print('Username: '+login['username']+'\nPassword: '+login['password'],flush=True)
        print('Keep this terminal open and Mac connected to power. Ctrl+C stops sharing.',flush=True)
        funnel=subprocess.Popen(cmd+['funnel','8765'])
        while gateway.poll() is None and funnel.poll() is None:time.sleep(.5)
        if gateway.poll() is not None:raise RuntimeError('Sharing entrance stopped')
    finally:
        for process in (funnel,gateway,awake):
            if process is not None and process.poll() is None:
                process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:process.kill();process.wait()


def stop():
    pidfile=PRIVATE/'share.pid'
    if not pidfile.exists():print('No sharing session recorded.');return
    pid=int(pidfile.read_text())
    row=subprocess.run(['ps','-p',str(pid),'-o','args='],capture_output=True,text=True).stdout
    if any(arg.endswith('/scripts/share.py') for arg in shlex.split(row)):
        os.kill(pid,signal.SIGINT);print('Stopping public sharing; the local website and GPU jobs stay running.')
    else:print('The previous sharing session has already stopped.')


if __name__=='__main__':
    try:
        if sys.argv[1:]==['login']:
            login=json.loads((PRIVATE/'orange-reviewer.json').read_text())
            if login.get('login_required',True):print('Username: '+login['username']+'\nPassword: '+login['password'])
            else:print('Login is disabled. Open the website directly.')
        elif sys.argv[1:]==['stop']:stop()
        elif not sys.argv[1:]:main()
        else:raise RuntimeError('Usage: bash cyclescope/share.sh [login|stop]')
    except KeyboardInterrupt:pass
    except (RuntimeError,subprocess.CalledProcessError) as exc:
        print(str(exc),file=sys.stderr);sys.exit(1)
