"""Save pictures of pilot failures and compare the Baxter track pairs. Read-only.

Run from the repository root. Manual frames choose which picture to save only.
"""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, 'experiments/independent_speed')
import backward_detect as b
import cv2
import numpy as np
import pandas as pd
from candidate_model import physical_lines
from trajectory_b0b import observed
from frozen_supplement import bounds, decode
from cyclescope.service import gate_speed

OUT = Path.home() / 'cs_frames'


def load(video):
    return json.loads((b.ROOT / 'cyclescope/data/jobs' / video / 'state.json').read_text())


def playback(video):
    path = b.ROOT / 'cyclescope/data/jobs' / video / 'video.mp4'
    if not path.is_file() and os.environ.get('CYCLE_DEV_DIR'):
        path = Path(os.environ['CYCLE_DEV_DIR']) / f'{video}.mp4'
    return path


def save(name, video, state, panels):
    """panels: list of (frame, label, box or None)."""
    lines = gate_speed.config(b.ROOT, state)['lines']
    cap = cv2.VideoCapture(str(playback(video)))
    try:
        images = {int(f): im.copy() for f, im, _ in decode(cap, {p[0] for p in panels})}
    finally:
        cap.release()
    out = []
    for frame, label, box in panels:
        image = images[frame].copy()
        for number, slot in enumerate(physical_lines(lines), 1):
            p, q = [tuple(int(round(v)) for v in point) for point in lines[slot]]
            cv2.line(image, p, q, (0, 255, 255), 2)
            cv2.putText(image, f'L{number}', p, 0, 1, (0, 255, 255), 2)
        if box is not None:
            x, y, u, v = [int(round(n)) for n in box]
            cv2.rectangle(image, (x, y), (u, v), (0, 255, 0), 2)
            cv2.circle(image, ((x + u) // 2, v), 5, (0, 0, 255), -1)
        cv2.putText(image, f'{label} frame {frame}', (20, 40), 0, 1.2, (255, 255, 255), 3)
        out.append(cv2.resize(image, (960, round(image.shape[0] * 960 / image.shape[1]))))
    if not cv2.imwrite(str(OUT / name), np.hstack(out)):
        raise OSError(f'Could not write {name}')


def main():
    OUT.mkdir(exist_ok=True)
    results = b.EXPERIMENT / 'results'
    cross = pd.read_csv(results / 'crossings.csv', dtype={'video': str})
    for r in json.loads((results / 'backward_boxes_pilot.json').read_text()):
        video, tid = r['video'], r['track']
        state = load(video)
        frames, coords = observed({t['id']: t for t in state['tracks']}[tid])
        boxes = {int(f): bounds(c) for f, c in zip(frames, coords)}
        boxes.update({int(f): v for f, v in r['boxes'].items()})
        ref = int(round(cross[(cross.video == video) & (cross.track == tid)
                              & (cross.line == 1)].reference.iloc[0]))
        first = min(boxes)
        save(f'{video}_{tid}.jpg', video, state,
             [(ref, 'manual mark', boxes.get(ref)), (first, 'earliest box', boxes[first])])

    print('Baxter saved boxes (includes manual edits)')
    state = load('14d0230408')
    tracks = {t['id']: t for t in state['tracks']}
    for i, j in [(3, 4), (289, 290)]:
        x, y = [{int(row[0]): row[1:5] for row in tracks[t]['boxes']} for t in (i, j)]
        for tid, boxes in ((i, x), (j, y)):
            print(f'  id {tid}: boxes={len(boxes)} span={(min(boxes), max(boxes)) if boxes else None}')
        shared = sorted(set(x) & set(y))
        gaps = [abs((x[f][0] + x[f][2]) - (y[f][0] + y[f][2])) / 2 for f in shared]
        print(f'  {i} vs {j}: shared_frames={len(shared)} '
              f'median_center_gap_px={round(float(np.median(gaps))) if gaps else None}')
        if not playback('14d0230408').is_file():
            print('  no Baxter playback on this machine, no picture saved')
            continue
        for tid, boxes in ((i, x), (j, y)):
            if boxes:
                mid = sorted(boxes)[len(boxes) // 2]
                save(f'baxter_{tid}.jpg', '14d0230408', state, [(mid, f'id {tid}', boxes[mid])])
    print('Pictures in', OUT)


if __name__ == '__main__':
    main()
