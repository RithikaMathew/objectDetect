"""Transport and run the hashed final evaluator exactly once on HiPerGator."""
import hashlib,json,shlex,sys,tarfile,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
REPO=HERE.parents[4]
sys.path[:0]=[str(REPO),str(ROOT.parent)]
from cyclescope.service import hipergator as h
from extract_ground_truth import timing

cfg=h.settings()
design_path=ROOT/'b2/final_evaluation_design.json'
design=json.loads(design_path.read_text())
ledger=HERE/'authorized_holdout_job.json'
marker=ROOT/'gate_c/final_holdout_started.json'
action=sys.argv[1]
q=shlex.quote


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


if action=='submit':
    if ledger.exists() or marker.exists():
        raise SystemExit('An authorized final run already exists.')
    for file,key in design['hashes'].items():
        if sha(REPO/file)!=key:
            raise ValueError(f'Frozen artifact hash mismatch: {file}')
    split=ROOT.parent/'split_manifest.json'
    if sha(split)!=design['split_sha256']:
        raise ValueError('Frozen split changed')
    videos=[v for v in json.loads(split.read_text())['videos'] if v['split']=='test']
    labels=[r for r in json.loads((ROOT.parent/'round2/physical_marks.json').read_text()) if r['split']=='test']
    assert len(videos)==31 and len(labels)==70
    remote=h.ssh(cfg,'mktemp -d "$HOME/cyclescope-final.XXXXXXXX"')
    checkpoint=design['support_upgrade']['checkpoint']
    files={REPO/file for file in design['hashes'] if file!=checkpoint}
    files.update([design_path,split,REPO/'cyclescope/config/timing_gates.json'])
    files.update((REPO/'cyclescope/service').glob('*.py'))
    files.update((REPO/'tools').glob('*.py'))
    files.update((REPO/'vision3/best/test_colonial/code').glob('*.py'))
    files={p for p in files if p.is_file()}
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        links=[]
        for v in videos:
            key=v['video_id']
            source=REPO/'cyclescope/data/jobs'/key
            target=folder/'cyclescope/data/jobs'/key
            target.mkdir(parents=True)
            old=json.loads((source/'state.json').read_text())
            # Project to the inference fields. Review timing annotations are
            # passed only through the separately read evaluation file.
            meta=dict(old['meta'])
            if not meta.get('frame_timestamps_s'):
                times,_=timing(meta,source,True)
                if times:
                    meta['frame_timestamps_s']=times
            state={k:old[k] for k in ('timing_gate','camera_view_id','remote_source') if k in old}
            state['meta']=meta
            state['tracks']=[{k:t[k] for k in ('id','cls','deleted','suppressed','boxes','keys','observations') if k in t}
                             for t in old['tracks']]
            (target/'state.json').write_text(json.dumps(state,separators=(',',':')))
            links.append((str(target.relative_to(folder)/'video.mp4'),v['remote_playback']))
        labels_file=folder/'approved_labels.json'
        labels_file.write_text(json.dumps(labels,separators=(',',':')))
        link_file=folder/'playback_links.json'
        link_file.write_text(json.dumps(links))
        script=folder/'prepare_remote.py'
        script.write_text("""import hashlib,json,os
from pathlib import Path
from final_evaluator import REPO
root=Path.cwd()
assert root==REPO
for path,origin in json.load(open('playback_links.json')):
 p=Path(origin)
 if not p.is_file():
  raise FileNotFoundError(origin)
 os.symlink(p,path)
design=json.load(open('reports/cyclescope_research/tire_contact/round3/b2/final_evaluation_design.json'))
for name,value in design['hashes'].items():
 if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=value:
  raise ValueError('Transferred frozen hash mismatch: '+name)
import cv2
for path,_ in json.load(open('playback_links.json')):
 meta=json.load(open(Path(path).with_name('state.json')))['meta']
 cap=cv2.VideoCapture(path)
 assert cap.isOpened(),path
 assert round(cap.get(cv2.CAP_PROP_FRAME_COUNT))==meta['frames'],path
 assert [round(cap.get(a)) for a in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT)]==[meta['width'],meta['height']],path
 cap.release()
""")
        bundle=folder/'stage.tar.gz'
        with tarfile.open(bundle,'w:gz') as t:
            for f in sorted(files):
                t.add(f,arcname=str(f.relative_to(REPO)))
            for f in (folder/'cyclescope',labels_file,link_file,script):
                t.add(f,arcname=str(f.relative_to(folder)))
        h.copy(cfg,bundle,remote+'/stage.tar.gz')
    evaluator='reports/cyclescope_research/tire_contact/round3/gate_c/final_evaluator.py'
    remote_checkpoint=q(cfg['weights'])
    subdir=q(str(Path(checkpoint).parent))
    python=q(cfg['python'])
    prep=(f'cd {q(remote)} && tar -xzf stage.tar.gz && mkdir -p {subdir} '
          f'&& ln -s {remote_checkpoint} {q(checkpoint)} '
          f'&& PYTHONPATH={q(str(Path(evaluator).parent))} {python} prepare_remote.py')
    h.ssh(cfg,prep,timeout=180)
    command=(f'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MPLCONFIGDIR="$PWD/matplotlib_cache" '
             f'YOLO_CONFIG_DIR="$PWD/yolo_config"; {python} -u {q(evaluator)} --annotations approved_labels.json --run-final-evaluation')
    j=h.ssh(cfg,f'cd {q(remote)} && sbatch --parsable --account=xilei.zhao --qos=xilei.zhao '
         '--partition=hpg-b200,hpg-rtx6000,hpg-turin --gres=gpu:1 --cpus-per-task=4 --mem=28G --time=00:35:00 '
         f'--job-name=cyclescope-final --wrap={q(command)}').split(';')[0]
    ledger.write_text(json.dumps(dict(job=j,remote=remote,design_sha256=sha(design_path),
                                     authorized_candidate=design['chosen_model']),indent=2)+'\n')
    print(j)
else:
    run=json.loads(ledger.read_text())
    j,remote=run['job'],run['remote']
    directory=remote+'/reports/cyclescope_research/tire_contact/round3/gate_c'
    if action=='status':
        print(h.ssh(cfg,f'squeue -j {j} -h -o "%i %T %R %M"; sacct -j {j} -n -X -P -o JobID,State,ElapsedRaw; tail -c 1800 {q(remote)}/slurm-{j}.out 2>/dev/null || true'))
    elif action=='fetch':
        for name in ('final_holdout_started.json','final_independent_predictions.json','final_holdout_results.json'):
            h.copy(cfg,directory+'/'+name,ROOT/'gate_c'/name,download=True)
        h.copy(cfg,f'{remote}/slurm-{j}.out',HERE/'authorized_holdout_slurm.log',download=True)
