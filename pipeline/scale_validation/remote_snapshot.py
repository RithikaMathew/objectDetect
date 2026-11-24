"""Read existing cluster evidence into a new, bounded snapshot. No inference."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import zipfile


def snapshot(root,out,keys):
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True)
    batch=root/'exp_results/ADAPTIVE_SPEED_manualmatch_20261026_233356'
    pack=root/'exp_results/MANUAL_BICYCLE_REVIEW_47586267'
    manifest=json.loads((batch/'manifest.json').read_text())
    files={};clips=[];missing=[]
    for task in manifest['tasks']:
        camera=task['key'];cal=batch/camera/'calibration/calibration.json'
        if cal.exists():files['calibrations/'+camera+'.json']=cal
        for interval in task.get('manual_intervals',[]):
            key=interval['key']
            if key not in keys:continue
            window=batch/camera/'windows'/('w%02d'%interval['segment'])
            video=pack/(key+'.mp4')
            source=Path(task['source']['video'])
            clips.append(dict(clip_key=key,review_video_path=str(video),review_exists=video.is_file(),source_video_path=str(source),source_exists=source.is_file(),
                camera=camera,window=str(window),reference_site=task['reference_site']))
            for name,dest in [('run_log.json','run_log.json'),('pipeline_task.json','pipeline_task.json'),('result.json','result.json'),
                              (key+'_tracks.csv','tracks.csv'),(key+'_trajectories.csv','trajectories.csv')]:
                path=window/name
                if path.exists():files['windows/'+key+'/'+dest]=path
                else:missing.append(dict(clip_key=key,missing=str(path)))
    if set(keys)!={r['clip_key'] for r in clips}:raise ValueError('Selected clip identities did not reconcile with completed run manifest')
    evidence=dict(clips=clips,missing=missing,source_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()},
        original_manifest=str(batch/'manifest.json'),original_manifest_sha256=hashlib.sha256((batch/'manifest.json').read_bytes()).hexdigest())
    (out/'snapshot.json').write_text(json.dumps(evidence,indent=2)+'\n')
    archive=out/'evidence.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        z.write(out/'snapshot.json','snapshot.json')
        for name,path in files.items():z.write(path,name)
    print(archive)

if __name__=='__main__':snapshot(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(sys.argv[3]))
