"""Tabulate archived predictions and replay development thresholds without inference."""
import csv
import json
from pathlib import Path
import re
import sys

import numpy as np
from scipy.ndimage import median_filter
from scipy.special import expit

HERE = Path(__file__).resolve().parent
TIRE = HERE.parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(TIRE), str(ROOT / 'vision3/best/test_colonial/code')]

from cyclescope.service import invalid_marks
from study_tables import read_xlsx
from extract_ground_truth import frame_pts, timing

SEED = 20261208
DRAWS = 10000
SITES = {'Pleasant Hill Path': 'Pleasant Hill', 'Rinehart Path': 'Rinehart/CST',
         'West Orange Path': 'West Orange/Park'}
METHODS = dict(box='Original Bounding Box', direction_shift='Direction Shift',
               classifier_a='Rider-crop Logistic Regression', pose_b='YOLO11n-Pose')


def load(path):
    return json.loads(path.read_text())


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def write_csv(name, rows):
    with (HERE / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def threshold_replay():
    marks = [row for row in load(TIRE / 'round3/physical_marks.json')
             if row['split'] == 'development' and row['line'] is not None
             and not row['duplicate_line']
             and not invalid_marks.reference_exposure(row['video'], {'id': row['track']})]
    assert len(marks) == 250
    traces = load(TIRE / 'round3/b1_probability.json')['logits_by_mark']
    prepared = []
    for row in marks:
        trace = traces.get(str(row['id']), [])
        if len(trace) < 5:
            continue
        frames, logits = np.array(sorted(trace)).T
        probabilities = median_filter(expit(logits), size=3, mode='nearest')
        if np.median(probabilities[-3:]) > np.median(probabilities[:3]):
            prepared.append((row['human_frame'], frames, probabilities))
    rows = []
    for step in range(1, 20):
        threshold = step / 20
        errors = []
        for expected, frames, p in prepared:
            gap = np.diff(frames)
            brackets = np.flatnonzero((gap > 0) & (gap <= 3)
                                      & (p[:-1] <= threshold) & (p[1:] > threshold))
            if len(brackets) == 1:
                i = brackets[0]
                estimate = frames[i] + gap[i] * (threshold - p[i]) / (p[i + 1] - p[i])
                errors.append(estimate - expected)
        absolute = np.abs(errors)
        n, eligible = len(errors), len(marks)
        rows.append(dict(threshold=threshold, eligible=eligible, returned=n, missing=eligible-n,
                         coverage=n/eligible, mae=np.mean(absolute),
                         rmse=np.sqrt(np.mean(np.square(errors))), bias=np.mean(errors),
                         within_2=np.mean(absolute <= 2),
                         penalized_loss=(np.minimum(absolute, 24).sum() + 24*(eligible-n))/eligible))
    write_csv('development_threshold_sweep.csv', rows)


def excel_reference():
    path = ROOT / 'Bike Lane Study Counts/bicyclist speeds.xlsx'
    records = {site: [] for site in SITES}
    for row in read_xlsx(path)['Path']:
        cells = {re.sub(r'\d', '', key): value for key, value in row.items()}
        for site, alias in SITES.items():
            if cells.get('B') == alias and cells.get('D') == 'Path':
                records[site].append(float(cells['I']))
    assert [len(x) for x in records.values()] == [41, 25, 25]
    return {site: np.asarray(values) for site, values in records.items()}


def video_draws(keys):
    """Shared cluster-resampling weights, stratified by site."""
    rng = np.random.default_rng(SEED)
    weights = np.zeros((DRAWS, len(keys)))
    for site in SITES:
        idx = np.flatnonzero([key[0] == site for key in keys])
        if len(idx):
            weights[:, idx] = rng.multinomial(len(idx), np.full(len(idx), 1/len(idx)), DRAWS)
    return weights


def summarize(keys, outcome, kind, reference=None):
    """Each row is keyed by site, video and rider or physical crossing."""
    videos = sorted({key[:2] for key in keys})
    values = np.array([outcome.get(key, np.nan) for key in keys])
    valid = np.isfinite(values)
    total = len(keys)
    n = int(valid.sum())
    res = dict(eligible=total, returned=n, coverage=n/total if total else None)
    if kind == 'crossing':
        transforms = dict(mae=np.abs(values), rmse=values**2, bias=values,
                          within_2=np.where(valid, np.abs(values) <= 2, np.nan))
    else:
        transforms = dict(mean_predicted=values)
    transforms['coverage'] = valid.astype(float)
    draws = video_draws(videos)
    for metric, observed in transforms.items():
        sums, counts = [], []
        for video in videos:
            items = observed[[key[:2] == video for key in keys]]
            sums.append(np.nansum(items))
            counts.append(np.isfinite(items).sum())
        bootstrap = np.full(DRAWS, np.nan)
        if sum(counts):
            denominator = draws @ counts
            np.divide(draws @ sums, denominator, out=bootstrap, where=denominator > 0)
        value = float(np.nanmean(observed)) if sum(counts) else None
        if metric == 'rmse' and value is not None:
            value, bootstrap = np.sqrt(value), np.sqrt(bootstrap)
        res[metric] = value
        save_interval(res, metric, bootstrap, sum(c > 0 for c in counts))
        if metric == 'mean_predicted':
            rng = np.random.default_rng(SEED)
            excel_draws = rng.choice(reference, size=(DRAWS, len(reference))).mean(axis=1)
            excel_mean = reference.mean()
            res.update(excel_n=len(reference), excel_mean=excel_mean)
            save_interval(res, 'excel_mean', excel_draws, len(reference))
            for name, transform in (
                ('signed_difference', lambda estimate, excel: estimate-excel),
                ('absolute_difference', lambda estimate, excel: np.abs(estimate-excel)),
                ('absolute_percent_error', lambda estimate, excel: 100*np.abs(estimate-excel)/excel),
            ):
                res[name] = transform(value, excel_mean) if value is not None else None
                save_interval(res, name, transform(bootstrap, excel_draws), sum(c > 0 for c in counts))
    return res


def save_interval(result, metric, samples, contributing_videos):
    usable = samples[np.isfinite(samples)]
    low = high = None
    if contributing_videos > 1 and len(usable) and np.ptp(usable) > 0:
        low, high = np.quantile(usable, [.025, .975])
        if low == high:
            low = high = None
    result.update({f'{metric}_ci_low': low, f'{metric}_ci_high': high,
                   f'{metric}_bootstrap_valid': len(usable),
                   f'{metric}_contributing_units': contributing_videos})


def archival_results():
    reference = excel_reference()
    marks = {(r['site'], r['video'], int(r['track']), int(r['line'])): r
             for r in read_csv(TIRE / 'round2/final_crossings.csv') if r['method'] == 'box'}
    metadata = {(r['site'], r['video'], r['track']): r
                for r in load(TIRE / 'round2/physical_marks.json') if r['split'] == 'test'}
    eligible = sorted((r['site'], r['video'], int(r['track']))
                      for r in read_csv(TIRE / 'round2/final_rider_pairs.csv'))
    assert len(marks) == 70 and len(eligible) == 34
    frames = {method: {} for method in METHODS}
    for r in read_csv(TIRE / 'round2/final_crossings.csv'):
        if r['method'] in frames and r['predicted_frame']:
            frames[r['method']][r['site'], r['video'], int(r['track']), int(r['line'])] = float(r['predicted_frame'])
    errors = {method: {key: f - int(marks[key]['human_frame']) for key, f in hits.items()}
              for method, hits in frames.items()}
    clocks = {}
    for _, video, _ in eligible:
        if video not in clocks:
            folder = ROOT / 'cyclescope/data/jobs' / video
            meta = load(folder / 'state.json')['meta']
            clocks[video] = timing(meta, folder, True)
    speeds = {method: {} for method in METHODS}
    for method, hits in frames.items():
        for key in eligible:
            a, b = hits.get((*key, 1)), hits.get((*key, 2))
            if a is None or b is None:
                continue
            row = metadata[key]
            times, _ = clocks[key[1]]
            start, end = frame_pts(a, times), frame_pts(b, times)
            duration = abs(start-end) if start is not None and end is not None else abs(a-b)/row['fps']
            if duration > 1/row['fps']:
                speeds[method][key] = row['distance_ft'] * 3600 / (5280 * duration)
    common_crossings = sorted(set.intersection(*(set(x) for x in errors.values())))
    common_speeds = sorted(set.intersection(*(set(x) for x in speeds.values())))
    crossings, speed_rows = [], []
    for scope, crossing_keys, speed_keys in [('all', sorted(marks), eligible),
                                               ('common_four', common_crossings, common_speeds)]:
        for site in [*SITES, 'Overall']:
            ck = [key for key in crossing_keys if site == 'Overall' or key[0] == site]
            sk = [key for key in speed_keys if key[0] == site]
            for method, label in METHODS.items():
                crossings.append(dict(scope=scope, site=site, method=label,
                                      **summarize(ck, errors[method], 'crossing')))
                if site != 'Overall':
                    speed_rows.append(dict(scope=scope, site=site, method=label,
                                           **summarize(sk, speeds[method], 'speed', reference[site])))
    write_csv('archived_round2_crossings.csv', crossings)
    write_csv('archived_round2_excel.csv', speed_rows)


if __name__ == '__main__':
    threshold_replay()
    archival_results()
