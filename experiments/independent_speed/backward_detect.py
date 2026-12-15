"""Track each development rider backward from its first observed box.

Run from the repository root. Seeds, motion and stopping use track boxes only.
Reference frames are read after tracking, to score the result.
"""
import argparse
import json
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path.cwd()
TIRE = ROOT / 'reports/cyclescope_research/tire_contact'
R3 = TIRE / 'round3'
EXPERIMENT = ROOT / 'experiments/independent_speed'
sys.path[:0] = [str(ROOT), str(EXPERIMENT), str(R3 / 'support'), str(R3), str(TIRE), str(TIRE / 'round2'),
                str(R3 / 'gate_c')]

LOOKBACK = 150   # frames; chosen from development failures, so development-tuned
MAX_MISS = 20    # consecutive unmatched frames before giving up
FIT = 8          # boxes used to estimate motion at the backward frontier


def predict(known, frame):
    """Linear motion fitted to the earliest known boxes."""
    frames = sorted(known)[:FIT]
    if len(frames) < 2:
        return list(known[frames[0]])
    values = np.array([known[f] for f in frames])
    return [float(np.polyval(np.polyfit(frames, values[:, i], 1), frame)) for i in range(4)]


def track_back(track_id, observed_boxes, detected, other, associate):
    known = dict(observed_boxes)
    task = dict(mark=(str(track_id), 0), track=track_id)
    found, misses, wrong = {}, 0, 0
    first = min(observed_boxes)
    for frame in range(first - 1, max(-1, first - LOOKBACK - 1), -1):
        expected = predict(known, frame)
        matched, qa = associate([(task, expected)], detected[frame], other.get(str(frame), []),
                                {task['mark']: []}, 'lower_confidence', frame)
        wrong += qa['wrong_track']
        if task['mark'] in matched:
            known[frame] = found[frame] = matched[task['mark']]
            misses = 0
        else:
            misses += 1
            if misses >= MAX_MISS:
                break
    return found, wrong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--only-missing', action='store_true', help='pilot on riders with no speed')
    parser.add_argument('--device', default='cpu')
    args = parser.parse_args()

    import cv2
    from ultralytics import RTDETR
    import dev_guard
    from frozen_supplement import bounds, decode, reference_boxes
    from worker import associate, detect
    from trajectory_b0b import observed
    from candidate_model import physical_lines
    from cyclescope.service import gate_speed
    from rules import geometry

    results = EXPERIMENT / 'results'
    speeds = pd.read_csv(results / 'speeds.csv', dtype={'video': str})
    crossings = pd.read_csv(results / 'crossings.csv', dtype={'video': str})
    counts = speeds.groupby(['video', 'track']).after.apply(lambda x: x.notna().sum())
    # Full runs cover every rider with a reference crossing, including unpaired ones.
    if args.only_missing:
        riders = [key for key, n in counts.items() if n == 0]
    else:
        riders = sorted(set(zip(crossings.video, crossings.track)))

    allowed = dev_guard.partition()
    paths = {}
    for video in sorted({v for v, _ in riders}):
        dev_guard.check(video, allowed)
        path = ROOT / 'cyclescope/data/jobs' / video / 'video.mp4'
        if not path.is_file() and os.environ.get('CYCLE_DEV_DIR'):
            path = Path(os.environ['CYCLE_DEV_DIR']) / f'{video}.mp4'
        paths[video] = path
    absent = [v for v, p in paths.items() if not p.is_file()]
    if absent:
        raise FileNotFoundError(f'No playback for {absent}. Set CYCLE_DEV_DIR to the clip folder.')

    config = json.loads((R3 / 'b2/final_evaluation_design.json').read_text())['support_upgrade']
    detector = RTDETR(str(ROOT / config['checkpoint']))
    output = []
    for video, tid in riders:
        tid = int(tid)
        state = json.loads((ROOT / 'cyclescope/data/jobs' / video / 'state.json').read_text())
        meta = state['meta']
        tracks = {t['id']: t for t in state['tracks']}
        frames, coords = observed(tracks[tid])
        seed = {int(f): bounds(b) for f, b in zip(frames, coords)}
        if not seed:
            print(video, tid, 'SKIPPED no observed boxes')
            # Recorded explicitly so the replay knows this rider gained no boxes.
            output.append(dict(video=video, track=tid, status='no_observed_boxes', boxes={},
                               first_observed=None, line1_frame=None,
                               lookback=LOOKBACK, max_miss=MAX_MISS))
            continue
        first = min(seed)
        wanted = set(range(max(0, first - LOOKBACK), first))

        cap = cv2.VideoCapture(str(paths[video]))
        try:
            if not cap.isOpened() or round(cap.get(cv2.CAP_PROP_FRAME_COUNT)) != meta['frames']:
                raise ValueError(f'Playback frame count mismatch {video}')
            images = {int(f): im for f, im, _ in decode(cap, wanted)} if wanted else {}
        finally:
            cap.release()
        if set(images) != wanted:
            raise ValueError(f'{video}: decoded {len(images)} of {len(wanted)} frames')
        order = sorted(images)
        boxes = detect(detector, [images[f] for f in order], args.device, config['detector_confidence'])
        other = reference_boxes([t for t in state['tracks'] if not t.get('deleted')], wanted, exclude_track=tid)
        found, wrong = track_back(tid, seed, dict(zip(order, boxes)), other, associate)

        # Box-only line 1 crossing, using the experiment's Track-Based rule.
        lines = gate_speed.config(ROOT, state)['lines']
        line = lines[physical_lines(lines)[0]]
        local = {f: b for f, b in {**found, **seed}.items() if f <= first + 36}
        crossing, note = geometry(local, line, meta['fps'], 'track_based')

        # Cyclist tracks ending just before this one that never coexist with it.
        splits = []
        for other_id, t in tracks.items():
            if other_id == tid or t['cls'] != 'cyclist' or t.get('deleted'):
                continue
            theirs = {int(f) for f in observed(t)[0]}
            if any(first - 5 <= f < first for f in theirs) and not theirs & set(seed):
                splits.append(other_id)

        reference = crossings[(crossings.video == video) & (crossings.track == tid)
                              & (crossings.line == 1)].reference
        error = None
        if crossing is not None and len(reference):
            error = round(float(crossing - reference.iloc[0]), 1)
        print(video, tid, f'recovered={len(found)}', f'earliest={min(found) if found else None}',
              f'wrong_track={wrong}', f'line1={None if crossing is None else round(float(crossing), 1)}',
              f'error_frames={error}', f"note={note.get('reason')}", f'split_candidates={splits}')
        output.append(dict(video=video, track=tid, first_observed=first, boxes=found,
                           line1_frame=None if crossing is None else float(crossing),
                           lookback=LOOKBACK, max_miss=MAX_MISS))

    name = 'backward_boxes_pilot.json' if args.only_missing else 'backward_boxes.json'
    (results / name).write_text(json.dumps(output, allow_nan=False) + '\n')
    print('line 1 found for', sum(r['line1_frame'] is not None for r in output), 'of', len(output))


if __name__ == '__main__':
    main()
