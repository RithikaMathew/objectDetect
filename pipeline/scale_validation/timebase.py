"""Decoded PTS and sampled image differences; duplicates are diagnostics, not truth."""
import json
from pathlib import Path
import subprocess
import numpy as np
import cv2


def audit(path, duplicate_threshold=1.0, sample_stride=30):
    result=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
        '-show_entries','frame=best_effort_timestamp_time,pkt_duration_time','-of','json',str(path)],check=True,capture_output=True,text=True)
    frames=json.loads(result.stdout)['frames']
    pts=np.asarray([float(f['best_effort_timestamp_time']) for f in frames if 'best_effort_timestamp_time' in f])
    if len(pts)<2:raise ValueError('Fewer than two decoded presentation timestamps')
    delta=np.diff(pts);positive=delta[delta>0]
    if not len(positive):raise ValueError('No positive timestamp intervals')
    step=float(np.median(positive));cap=cv2.VideoCapture(str(path));old=None;similar=0;compared=0;index=0
    while True:
        ok,frame=cap.read()
        if not ok:break
        if index%sample_stride==0:
            gray=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(160,120)).astype(float)
            if old is not None:similar+=np.abs(gray-old).mean()<duplicate_threshold;compared+=1
            old=gray
        index+=1
    cap.release()
    return dict(path=str(path),machine='current_host',status='ok',timestamp_basis='decoded_best_effort_pts',
        frames=len(frames),pts_count=len(pts),decoded_image_frames=index,median_step_s=step,estimated_fps=1/step,
        max_pts_gap_s=float(delta.max()),nonpositive_pts_intervals=int((delta<=0).sum()),
        irregular_gap_fraction=float((np.abs(delta-step)>.05*step).mean()),
        sampled_near_duplicate_fraction=similar/compared if compared else None,sampled_frame_pairs=compared,
        duplicate_threshold_mean_abs_gray=duplicate_threshold,sample_stride_frames=sample_stride,
        duplicate_note='Sampled image similarity can reflect a static scene. It is not proof of duplicated video frames.',burned_in_clock='not_reviewed')


def main():
    import argparse
    from concurrent.futures import ThreadPoolExecutor
    import csv
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--index',type=int);p.add_argument('--workers',type=int,default=1);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    rows=list(csv.DictReader(a.manifest.open()))
    if a.index is not None:rows=[rows[a.index]]
    a.out.mkdir(parents=True,exist_ok=True)
    def one(row):
        try:
            result=audit(row['review_video_path']);result['clip_key']=row['clip_key']
            result['machine']='HiPerGator' if __import__('os').getenv('SLURM_JOB_ID') else 'current_host'
        except Exception as exc:result=dict(clip_key=row['clip_key'],status='failed',reason=str(exc))
        (a.out/(row['clip_key']+'.json')).write_text(json.dumps(result,indent=2)+'\n')
        print(row['clip_key']+': '+result['status'],flush=True)
        return result
    with ThreadPoolExecutor(max_workers=min(max(a.workers,1),4)) as pool:results=list(pool.map(one,rows))
    if any(r['status']!='ok' for r in results):raise SystemExit(1)

if __name__=='__main__':main()
