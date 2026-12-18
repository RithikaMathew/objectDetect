"""Start local development servers without duplicating already running instances."""
from pathlib import Path
import json
import os
import signal
import socket
import subprocess
import sys
import time
import webbrowser
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2]
# The authenticated public gateway forwards only to the Orange API on 8100.
API_PORT = 8100 if os.getenv('CYCLESCOPE_ORANGE') else 8000
WEB_PORT = 5174 if os.getenv('CYCLESCOPE_ORANGE') else 5173


def listening(port):
    try:
        with socket.create_connection(('localhost',port),timeout=1):return True
    except OSError:return False


def existing_api():
    try:
        with urlopen(f'http://127.0.0.1:{API_PORT}/openapi.json',timeout=2) as r:return json.load(r)['info']['title']=='CycleScope'
    except Exception:return False


def existing_frontend():
    try:
        with urlopen(f'http://localhost:{WEB_PORT}',timeout=2) as r:return 'CycleScope' in r.read().decode()
    except Exception:return False


def open_when_ready():
    url = f'http://localhost:{WEB_PORT}'
    for _ in range(60):
        if existing_api() and existing_frontend():
            try:
                if os.getenv('WSL_DISTRO_NAME'):
                    subprocess.Popen(['explorer.exe', url])
                else:
                    webbrowser.open(url)
            except (OSError, webbrowser.Error):
                print(f'Open {url} in your browser.', flush=True)
            return
        time.sleep(1)
    print(f'Still starting. Open {url} when ready.', flush=True)


def main():
    owned=[]
    try:
        for port,label,match,command,cwd in [
            (API_PORT,'API',existing_api,[sys.executable,'-m','uvicorn','cyclescope.service.main:app',
                '--reload','--port',str(API_PORT),'--timeout-graceful-shutdown','5'],ROOT),
            (WEB_PORT,'frontend',existing_frontend,['npm','run','dev','--','--host','localhost','--port',str(WEB_PORT),'--strictPort'],ROOT/'cyclescope/frontend')]:
            if listening(port):
                if not match():raise RuntimeError(f'Port {port} belongs to another service. Stop that service or change ports explicitly.')
                if label == 'frontend' and os.getenv('CYCLESCOPE_ORANGE'):
                    with urlopen(f'http://localhost:{WEB_PORT}/api/config',timeout=15) as response:
                        if not json.load(response).get('shared_storage'):
                            raise RuntimeError('The running frontend is not connected to Orange.')
                if label == 'API':
                    with urlopen(f'http://127.0.0.1:{API_PORT}/api/config', timeout=15) as response:
                        shared = json.load(response).get('shared_storage',False)
                    if shared:
                        profile=Path(os.environ.get('CYCLESCOPE_HPG_CONFIG',ROOT/'cyclescope/hipergator.local.json'))
                        with urlopen(f'http://127.0.0.1:{API_PORT}/api/config',timeout=15) as response:
                            user=json.load(response)['hipergator']['user']
                        if profile.exists() and json.loads(profile.read_bytes()).get('user')!=user:
                            raise RuntimeError('A different account is running this API. Stop it first.')
                    if shared != bool(os.getenv('CYCLESCOPE_ORANGE')):
                        raise RuntimeError('Stop the other CycleScope server before switching libraries.')
                print(f'Reusing existing CycleScope {label} on {port}.',flush=True)
            else:
                owned.append(subprocess.Popen(command,cwd=cwd,start_new_session=True))
                print(f'Starting CycleScope {label} on {port}.',flush=True)
        print(f'Open http://localhost:{WEB_PORT} . Press Ctrl+C to stop servers started by this launcher.',flush=True)
        if os.getenv('CYCLESCOPE_OPEN_BROWSER') == '1':
            open_when_ready()
        if not owned:return
        while all(p.poll() is None for p in owned):time.sleep(.5)
    except KeyboardInterrupt:pass
    except RuntimeError as exc:
        print(str(exc),file=sys.stderr)
        raise SystemExit(1)
    finally:
        for p in owned:
            if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
        for p in owned:
            try:p.wait(timeout=8)
            except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL)

if __name__=='__main__':main()
