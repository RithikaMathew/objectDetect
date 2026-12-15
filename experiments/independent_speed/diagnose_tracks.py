"""Read-only diagnosis of missing crossings. Run from the repository root.

Manual reference frames are used to label failures, never to create boxes.
"""
import json
import sys

sys.path.insert(0, 'experiments/independent_speed')
import backward_detect as b
import numpy as np
import pandas as pd
from trajectory_b0b import observed
from frozen_supplement import bounds

NEAR = 2  # frames: an observation this close on both sides counts as covered


def classify(frames, ref):
    """Where the observed detections are relative to one reference crossing."""
    if not frames:
        return 'no_observed_detections'
    if ref < frames[0] - NEAR:
        return 'late_start'
    if ref > frames[-1] + NEAR:
        return 'early_end'
    before = any(ref - NEAR <= f <= ref for f in frames)
    after = any(ref <= f <= ref + NEAR for f in frames)
    return 'covered' if before and after else 'gap_at_crossing'


def load(video):
    return json.loads((b.ROOT / 'cyclescope/data/jobs' / video / 'state.json').read_text())


def observed_boxes(track):
    frames, coords = observed(track)
    return {int(f): bounds(c) for f, c in zip(frames, coords)}


def iou(a, c):
    w = max(0, min(a[2], c[2]) - max(a[0], c[0]))
    h = max(0, min(a[3], c[3]) - max(a[1], c[1]))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (c[2] - c[0]) * (c[3] - c[1]) - w * h
    return w * h / union if union > 0 else 0.0


def main():
    results = b.EXPERIMENT / 'results'
    cross = pd.read_csv(results / 'crossings.csv', dtype={'video': str})
    cache, rows = {}, []
    for r in cross.itertuples():
        if r.video not in cache:
            cache[r.video] = {t['id']: t for t in load(r.video)['tracks']}
        frames = sorted(observed_boxes(cache[r.video][int(r.track)]))
        rows.append(dict(video=r.video, track=r.track, line=r.line, method=r.method,
                         cause=classify(frames, r.reference), found=pd.notna(r.after)))
    d = pd.DataFrame(rows)
    d.to_csv(results / 'track_diagnosis.csv', index=False)

    one = d.drop_duplicates(['video', 'track', 'line'])
    print('Crossings by cause and line\n', one.groupby(['cause', 'line']).size().unstack(fill_value=0))
    print('\nMissed crossings by method and cause\n',
          d[~d.found].groupby(['method', 'cause']).size().unstack(fill_value=0).to_string())

    print('\nBaxter duplicate check (14d0230408)')
    tracks = {t['id']: t for t in load('14d0230408')['tracks']}
    for i, j in [(3, 4), (289, 290)]:
        x, y = observed_boxes(tracks[i]), observed_boxes(tracks[j])
        for tid, boxes in ((i, x), (j, y)):
            span = (min(boxes), max(boxes)) if boxes else None
            print(f'  id {tid}: observed={len(boxes)} span={span} '
                  f'manual_keys={len(tracks[tid].get("keys", {}))}')
        shared = sorted(set(x) & set(y))
        overlap = [iou(x[f], y[f]) for f in shared]
        print(f'  {i} vs {j}: shared_frames={len(shared)} '
              f'median_iou={round(float(np.median(overlap)), 2) if overlap else None}')


if __name__ == '__main__':
    main()
