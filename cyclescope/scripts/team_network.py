"""Connect the teammate's installed Tailscale client without starting a public share."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def client():
    if os.getenv('WSL_DISTRO_NAME'):
        return shutil.which('tailscale.exe') or '/mnt/c/Program Files/Tailscale/tailscale.exe'
    if sys.platform == 'darwin':
        app = Path('/Applications/Tailscale.app/Contents/MacOS/Tailscale')
        if app.is_file():
            subprocess.run(['open', '-g', '-a', 'Tailscale'], check=True)
            return str(app)
    return shutil.which('tailscale') or 'tailscale'


def connect():
    cli = client()
    requested = False
    for _ in range(30):
        status = subprocess.run([cli, 'status', '--json'], capture_output=True,
                                text=True, timeout=10)
        try:
            state = json.loads(status.stdout)
        except ValueError:
            state = {}
        backend = state.get('BackendState')
        if backend == 'Running':
            network = (state.get('CurrentTailnet') or {}).get('Name', 'connected')
            print(f'Tailscale network: {network}', flush=True)
            return
        if backend in ('Stopped', 'NeedsLogin') and not requested:
            print('Connecting Tailscale. Complete sign-in if prompted.', flush=True)
            subprocess.run([cli, 'up'], check=True, timeout=180)
            requested = True
        time.sleep(1)
    raise RuntimeError('Open Tailscale, connect to the team network and run the same command again.')


if __name__ == '__main__':
    try:
        connect()
    except (OSError, subprocess.SubprocessError, RuntimeError) as exc:
        sys.exit(f'Tailscale could not connect. Check Step 1 in the guide. {exc}')
