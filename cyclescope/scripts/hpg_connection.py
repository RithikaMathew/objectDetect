"""Interactive UF login stays in the terminal; credentials never enter the app."""
from pathlib import Path
import os
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from cyclescope.service.hipergator import settings, CONTROL

cfg=settings()
sshdir=Path.home()/'.ssh';sshdir.mkdir(mode=0o700,exist_ok=True)
common=['-o',f'ControlPath={CONTROL}']
target=f"{cfg['user']}@{cfg['host']}"
if subprocess.run(['ssh',*common,'-O','check',target],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
    print('CycleScope SSH session already connected.')
else:
    print('Complete your UF login/Duo below. This opens a reusable SSH connection for CycleScope.',flush=True)
    subprocess.run(['ssh',*common,'-o','ControlMaster=yes','-o','ControlPersist=8h',
                    '-o','ServerAliveInterval=30','-o','ServerAliveCountMax=3','-fN',target],check=True)
print('Return to Analyze → HiPerGator GPU → Check connection.')
