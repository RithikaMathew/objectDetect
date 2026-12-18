"""Create a local HiPerGator profile once. Never replace an existing profile."""
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cyclescope.service.hipergator import settings


def configure(args):
    path = Path(os.environ['CYCLESCOPE_HPG_CONFIG'])
    if len(args) > 1:
        raise ValueError('Supply only your HiPerGator username.')
    saved = json.loads(path.read_text()) if path.exists() else {}
    user = args[0] if args else saved.get('user')
    if not isinstance(user, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', user):
        raise ValueError('Invalid HiPerGator username.')
    if path.exists() and 'user' not in saved:
        # A legacy time-only profile previously used the owner's defaults.
        if set(saved)-{'time'}:
            raise ValueError('Existing account settings have no username. Check the local profile.')
        backup=path.with_suffix('.json.before-team')
        if not backup.exists():
            with backup.open('xb') as out:
                out.write(path.read_bytes())
        saved['user']=user
        if user!='rmathew1':
            saved['remote_root']=f'/blue/xiangyan/{user}/cyclescope_jobs'
        tmp=path.with_suffix('.json.team.tmp')
        with tmp.open('x') as out:
            json.dump(saved,out,indent=2)
        tmp.replace(path)
    if path.exists():
        if saved.get('user') != user:
            raise ValueError('Existing HiPerGator profile differs. No changes made.')
    else:
        # Match start-xiangyan.sh while keeping each member's jobs separate.
        profile = dict(user=user, account='xiangyan', qos='xiangyan',
                       remote_root=f'/blue/xiangyan/{user}/cyclescope_jobs',
                       time='04:00:00')
        with path.open('x') as stream:
            json.dump(profile, stream, indent=2)
            stream.write('\n')
    cfg = settings()
    print(f"Using {cfg['user']} on {cfg['host']} with account {cfg['account']} and QOS {cfg['qos']}.")


if __name__ == '__main__':
    try:
        configure(sys.argv[1:])
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
