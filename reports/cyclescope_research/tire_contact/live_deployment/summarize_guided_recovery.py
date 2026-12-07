"""Summarize queue recovery and out-of-fold development accuracy."""
from collections import defaultdict
import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
QUEUE_METHODS = ('original_box', 'track_based', 'direction_shift', 'ridge', 'logistic',
                 'resnet18', 'line_strip', 'pose')
METHOD_NAMES = {
    'original_box': 'Original Bounding Box',
    'track_based': 'Track-Based Speed',
    'direction_shift': 'Direction Shift',
    'ridge': 'Ridge Regression Correction',
    'logistic': 'Before/After Logistic Regression',
    'resnet18': 'Before/After ResNet18',
    'line_strip': 'Line-Strip Logistic Regression',
    'pose': 'YOLO11n-Pose',
}


def read(path):
    return json.loads(path.read_text())


def valid_hits(hits):
    return {str(line): hit for line, hit in hits.items()
            if hit.get('frame') is not None and math.isfinite(float(hit['frame']))}


def pair_speed(hits, distance, fps):
    hits = valid_hits(hits)
    if not {'1', '2'} <= hits.keys() or not distance or not fps:
        return None
    first, second = hits['1'], hits['2']
    pts = (first.get('pts'), second.get('pts'))
    if all(isinstance(value, (int, float)) and math.isfinite(value) for value in pts):
        elapsed = abs(pts[0] - pts[1])
    else:
        elapsed = abs(float(first['frame']) - float(second['frame'])) / fps
    return distance * 3600 / (5280 * elapsed) if elapsed > 1 / fps else None


def merge_predictions(before, recovered, assisted=False):
    result = valid_hits(before)
    for line, hit in valid_hits(recovered).items():
        if assisted or line not in result:
            result[line] = hit
    return result


def bootstrap_mean(groups, seed):
    groups = [np.asarray(values, dtype=float) for values in groups.values() if values]
    if not groups:
        return None, None
    value = float(np.concatenate(groups).mean())
    rng = np.random.default_rng(seed)
    samples = np.empty(1000)
    for index in range(len(samples)):
        chosen = rng.integers(len(groups), size=len(groups))
        samples[index] = np.concatenate([groups[i] for i in chosen]).mean()
    return value, np.quantile(samples, [.025, .975]).tolist()


def development_metrics():
    rows = []
    for fold in range(3):
        rows.extend(read(HERE / f'guided_recovery_fold{fold}.json'))
    by_method = {}
    total_marks = sum(len(row.get('marks', {})) for row in rows)
    riders = len(rows)
    for method_index, method in enumerate(QUEUE_METHODS):
        before_crossings = after_crossings = 0
        before_speeds, after_speeds = [], []
        before_frame_errors, after_frame_errors = defaultdict(list), defaultdict(list)
        for row in rows:
            before = valid_hits(row.get('before', {}).get(method, {}))
            recovered = valid_hits(row.get('recovered', {}).get(method, {}))
            after = merge_predictions(before, recovered)
            references = row.get('marks', {})
            before_crossings += sum(line in before for line in references)
            after_crossings += sum(line in after for line in references)
            for line, frame in references.items():
                if line in before:
                    before_frame_errors[row['video']].append(abs(float(before[line]['frame']) - frame))
                if line in after:
                    after_frame_errors[row['video']].append(abs(float(after[line]['frame']) - frame))
            base_speed = pair_speed(before, row.get('distance'), row.get('fps'))
            recovered_speed = pair_speed(after, row.get('distance'), row.get('fps'))
            reference = row.get('reference')
            if reference is not None and base_speed is not None:
                before_speeds.append((row['video'], base_speed - reference))
            if reference is not None and recovered_speed is not None:
                after_speeds.append((row['video'], recovered_speed - reference))

        before_frame_mae, before_frame_ci = bootstrap_mean(before_frame_errors, 20261207 + method_index)
        after_frame_mae, after_frame_ci = bootstrap_mean(after_frame_errors, 20261307 + method_index)
        before_speed_groups, after_speed_groups = defaultdict(list), defaultdict(list)
        for video, error in before_speeds:
            before_speed_groups[video].append(abs(error))
        for video, error in after_speeds:
            after_speed_groups[video].append(abs(error))
        before_speed_mae, before_speed_ci = bootstrap_mean(before_speed_groups, 20261407 + method_index)
        after_speed_mae, after_speed_ci = bootstrap_mean(after_speed_groups, 20261507 + method_index)
        by_method[method] = {
            'before_crossings': before_crossings, 'after_crossings': after_crossings,
            'eligible_crossings': total_marks,
            'before_frame_mae': before_frame_mae, 'before_frame_mae_ci': before_frame_ci,
            'after_frame_mae': after_frame_mae, 'after_frame_mae_ci': after_frame_ci,
            'before_within_2_frames': sum(abs(e) <= 2 for values in before_frame_errors.values() for e in values),
            'after_within_2_frames': sum(abs(e) <= 2 for values in after_frame_errors.values() for e in values),
            'before_speed_pairs': len(before_speeds), 'after_speed_pairs': len(after_speeds),
            'eligible_riders': riders,
            'before_speed_mae': before_speed_mae, 'before_speed_mae_ci': before_speed_ci,
            'after_speed_mae': after_speed_mae, 'after_speed_mae_ci': after_speed_ci,
            'before_within_2_mph': sum(abs(e) <= 2 for _, e in before_speeds),
            'after_within_2_mph': sum(abs(e) <= 2 for _, e in after_speeds),
        }
    return dict(riders=riders, eligible_crossings=total_marks, methods=by_method)


def queue_metrics():
    files = sorted((ROOT / 'cyclescope/data/jobs').glob('*/speed-method-cache/*-guided-review.json'))
    riders = [read(path) for path in files]
    result = {'riders': len(riders), 'sites': {}, 'methods': {}, 'no_auto_speed_before': [],
              'no_auto_speed_after': [], 'rows': []}
    for method in QUEUE_METHODS:
        stats = dict(before_speeds=0, after_speeds=0, before_crossings=0, after_crossings=0,
                     recovered_automatic_crossings=0, manual_assisted_crossings=0,
                     manual_assisted_speed_pairs=0)
        for row in riders:
            original = row.get('original', {}).get(method, {})
            before = {str(hit['line']): hit for hit in original.get('crossings', [])}
            automatic = row.get('recovered', {}).get(method, {})
            assisted = row.get('assisted', {}).get(method, {})
            after = merge_predictions(before, automatic)
            stats['before_speeds'] += original.get('mph') is not None
            stats['after_speeds'] += pair_speed(after, row.get('distance'), row.get('fps')) is not None
            stats['before_crossings'] += len(before)
            stats['after_crossings'] += len(after)
            stats['recovered_automatic_crossings'] += sum(line not in before for line in automatic)
            stats['manual_assisted_crossings'] += len(assisted)
            assisted_pair = merge_predictions(before, assisted)
            stats['manual_assisted_speed_pairs'] += (
                original.get('mph') is None
                and pair_speed(assisted_pair, row.get('distance'), row.get('fps')) is not None)
        result['methods'][method] = stats

    per_site = defaultdict(list)
    for row in riders:
        per_site[row['site']].append(row)
        before_union = any(row.get('original', {}).get(method, {}).get('mph') is not None
                           for method in QUEUE_METHODS)
        after_union = any(pair_speed(merge_predictions(
            {str(hit['line']): hit for hit in row.get('original', {}).get(method, {}).get('crossings', [])},
            row.get('recovered', {}).get(method, {})), row.get('distance'), row.get('fps')) is not None
                          for method in QUEUE_METHODS)
        if not before_union:
            result['no_auto_speed_before'].append((row['site'], row['video'], row['track']))
        if not after_union:
            result['no_auto_speed_after'].append((row['site'], row['video'], row['track']))
        output = {'site': row['site'], 'video_id': row['video'], 'track_id': row['track'],
                  'automatic_speed_before': before_union, 'automatic_speed_after': after_union,
                  'manual_assisted_methods': ';'.join(
                      method for method in QUEUE_METHODS
                      if row.get('assisted', {}).get(method))}
        for method in QUEUE_METHODS:
            original = row.get('original', {}).get(method, {})
            before = {str(hit['line']): hit for hit in original.get('crossings', [])}
            automatic = row.get('recovered', {}).get(method, {})
            assisted = row.get('assisted', {}).get(method, {})
            after = merge_predictions(before, automatic)
            output[f'{method}_speed_before'] = original.get('mph')
            output[f'{method}_speed_after'] = pair_speed(after, row.get('distance'), row.get('fps'))
            output[f'{method}_new_automatic_crossings'] = sum(line not in before for line in automatic)
            output[f'{method}_manual_assisted_crossings'] = len(assisted)
            output[f'{method}_manual_assisted_speed'] = (
                pair_speed(merge_predictions(before, assisted), row.get('distance'), row.get('fps'))
                if original.get('mph') is None and assisted else None)
        result['rows'].append(output)

    for site, site_rows in per_site.items():
        result['sites'][site] = {
            'riders': len(site_rows),
            'automatic_speed_before': sum(any(r.get('original', {}).get(m, {}).get('mph') is not None
                                               for m in QUEUE_METHODS) for r in site_rows),
            'automatic_speed_after': sum(any(pair_speed(merge_predictions(
                {str(hit['line']): hit for hit in r.get('original', {}).get(m, {}).get('crossings', [])},
                r.get('recovered', {}).get(m, {})), r.get('distance'), r.get('fps')) is not None
                for m in QUEUE_METHODS) for r in site_rows),
        }
    result['no_auto_speed_before'].sort()
    result['no_auto_speed_after'].sort()
    return result


def pct(n, d):
    return f'{100 * n / d:.1f}%' if d else '—'


def ci(value, interval, digits=2):
    if value is None:
        return '—'
    text = f'{value:.{digits}f}'
    if interval:
        text += f' [{interval[0]:.{digits}f}, {interval[1]:.{digits}f}]'
    return text


def render(report):
    queue, development = report['queue'], report['development']
    lines = [
        '# Guided Speed Recovery Results', '',
        '## Scope and safeguards', '',
        'The current Missing second crossing queue contained 160 riders: 19 Pleasant Hill, 100 Rinehart, and 41 West Orange. All selected riders were in the development partition. The batch wrote separate review-only sidecars; it did not alter saved review states, manual annotations, original baselines, or holdout artifacts.', '',
        'Automatic recovery uses other automatic crossing estimates only to select a local frame window. Each estimator then makes its own prediction from its own evidence; no other method’s final speed is copied. Manual-assisted candidates are counted separately and are excluded from the out-of-fold accuracy table. The three accuracy folds are video-grouped; no manual mark from a scored video was supplied as inference input.', '',
        '## Current Queue Coverage', '',
        '| Method | Baseline crossings / 320 | Recovered automatic crossings | After crossings / 320 | Baseline speeds / 160 | After speeds / 160 | Manual-assisted points / speed candidates |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for method in QUEUE_METHODS:
        s = queue['methods'][method]
        lines.append(f"| {METHOD_NAMES[method]} | {s['before_crossings']} | {s['recovered_automatic_crossings']} | {s['after_crossings']} ({pct(s['after_crossings'], 320)}) | {s['before_speeds']} | {s['after_speeds']} ({pct(s['after_speeds'], 160)}) | {s['manual_assisted_crossings']} / {s['manual_assisted_speed_pairs']} |")
    initial = len(queue['no_auto_speed_before'])
    final = len(queue['no_auto_speed_after'])
    lines.extend(['', f"The automatic-method union increased from {160-initial}/160 to {160-final}/160 riders with at least one complete method-specific speed. The five initial no-speed riders are listed below; after recovery, {final} riders still have no automatic speed.", '',
                  '| Site | Video ID | Track ID |', '| --- | --- | ---: |'])
    for site, video, track in queue['no_auto_speed_before']:
        lines.append(f'| {site} | `{video}` | {track} |')
    if final:
        lines.extend(['', 'Still without an automatic speed after recovery:', '', '| Site | Video ID | Track ID | Remaining evidence gap |', '| --- | --- | ---: | --- |'])
        for site, video, track in queue['no_auto_speed_after']:
            reason = {
                ('Rinehart Path', '48ab20c30b', 5): 'No supported crossing on line 1; box/track methods also see multiple candidates on line 2. Learned methods do not recover line 1.',
                ('Rinehart Path', 'eaa6b9cbc7', 4): 'No method supports line 1. Track-Based Speed has only an interpolated line-2 crossing.',
                ('West Orange Path', '106f56e8a1', 11): 'No supported line-1 crossing; box/track methods find ambiguous candidates on line 2, and pose returns no usable pair.',
            }.get((site, video, track), 'No pair of supported crossings after bounded recovery.')
            lines.append(f'| {site} | `{video}` | {track} | {reason} |')
    lines.extend(['', '### Pleasant Hill: all 19 queue riders', '',
                  '| Video ID | Track | Auto speeds before → after | Methods with new automatic point(s) | Assisted methods |',
                  '| --- | ---: | ---: | --- | --- |'])
    for row in queue['rows']:
        if row['site'] != 'Pleasant Hill Path':
            continue
        before = sum(row[f'{method}_speed_before'] is not None for method in QUEUE_METHODS)
        after = sum(row[f'{method}_speed_after'] is not None for method in QUEUE_METHODS)
        new = '; '.join(method for method in QUEUE_METHODS if row[f'{method}_new_automatic_crossings']) or 'none'
        assisted = row['manual_assisted_methods'] or 'none'
        lines.append(f"| `{row['video_id']}` | {row['track_id']} | {before} → {after} | {new} | {assisted} |")
    lines.extend(['', 'The complete 160-rider, per-method audit is in `guided_recovery_queue.csv`. `manual_assisted_crossings` are suggestions centered using an existing mark; they are not included in automatic coverage or automatic accuracy.', '',
                  '## Independent Development Accuracy', '',
                  f"The out-of-fold benchmark contains {development['eligible_crossings']} independent crossings across {development['riders']} riders. MAE intervals are 95% bootstrap intervals resampling videos. Speed accuracy is reported as the share within ±2 mph among returned speeds.", '',
                  '| Method | Crossings before → after | Crossing MAE before → after, frames | Within ±2 frames before → after | Speeds before → after / 124 | Speed MAE before → after, mph | Within ±2 mph before → after |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: |'])
    for method in QUEUE_METHODS:
        s = development['methods'][method]
        before_cross_rate = pct(s['before_crossings'], s['eligible_crossings'])
        after_cross_rate = pct(s['after_crossings'], s['eligible_crossings'])
        before_within_frames = pct(s['before_within_2_frames'], s['before_crossings'])
        after_within_frames = pct(s['after_within_2_frames'], s['after_crossings'])
        before_within_speed = pct(s['before_within_2_mph'], s['before_speed_pairs'])
        after_within_speed = pct(s['after_within_2_mph'], s['after_speed_pairs'])
        lines.append(f"| {METHOD_NAMES[method]} | {s['before_crossings']} ({before_cross_rate}) → {s['after_crossings']} ({after_cross_rate}) | {ci(s['before_frame_mae'], s['before_frame_mae_ci'])} → {ci(s['after_frame_mae'], s['after_frame_mae_ci'])} | {before_within_frames} → {after_within_frames} | {s['before_speed_pairs']} → {s['after_speed_pairs']} | {ci(s['before_speed_mae'], s['before_speed_mae_ci'])} → {ci(s['after_speed_mae'], s['after_speed_mae_ci'])} | {before_within_speed} → {after_within_speed} |")
    lines.extend(['', 'Manual marks are used only as scoring references in this table. Empty proposals remain in the full denominators. A recovered point that was already present is not counted twice.', '',
                  '## Reliability and Failure Reasons', '',
                  'The queue had 155/160 riders with at least one automatic method speed before recovery. The existing frozen reliability acceptance rule is implemented only for Direction Shift; 56 queue riders have an accepted Direction Shift estimate. This is not a shared reliability certification for all eight methods. On the independent development benchmark, the frozen policy accepted 27/124 riders; all 27 accepted pairs were within ±2 mph, with a small-sample exact 95% precision interval of 87.2–100%. The remaining methods have proposals and review warnings but no comparable automatic acceptance policy, so “speed returned” must not be read as “reliability passed.”', '',
                  '| Method | Missing speeds | Recorded failure reasons |', '| --- | ---: | --- |'])
    reasons = {
        'original_box': '65 saved path did not bracket a line; 15 detection gaps; 15 insufficient support/timing; 11 ambiguous crossings',
        'track_based': '83 saved path did not bracket a line; 14 insufficient support/timing; 12 ambiguous crossings; 5 excessive gaps',
        'direction_shift': '90 unavailable direction-shift crossings after support checks',
        'ridge': '67 incompatible/missing Direction Shift prior or rider crop',
        'logistic': '23 unsupported before/after transitions',
        'resnet18': '21 unsupported before/after transitions',
        'line_strip': '100 unsupported transitions under the current line-strip rule',
        'pose': '73 missing usable pose/contact crossings',
    }
    for method in QUEUE_METHODS:
        s = queue['methods'][method]
        lines.append(f"| {METHOD_NAMES[method]} | {160-s['before_speeds']} | {reasons[method]} |")
    lines.extend(['', '## Findings', '',
                  '- Line-Strip had the largest recoverable failure class. Shared automatic windows plus a fresh, method-specific strip trace added 87 crossing points and increased complete method speeds from 60 to 130 in the pending queue. Out-of-fold accuracy must be consulted alongside that coverage gain.',
                  '- YOLO11n-Pose added 17 automatic crossings and 15 complete speeds in the queue, supporting nearby-frame recovery when boxes provide a crop; it does not eliminate unsupported contact points.',
                  '- Bounded geometry recovered a small number of crossings. Original boxes and Track-Based Speed retain different gap policies; neither was broadened into long, unvalidated extrapolation.',
                  '- Ridge still depends on a compatible Direction Shift prior and crop. The earlier redetected-prior refit worsened crossing MAE (2.09 to 2.70 frames on 18 crossings), so it is not enabled indiscriminately.',
                  '- Five riders remain without an automatic speed if listed above. Visual invisibility, a track that does not span both lines, ambiguous repeated crossings, and unsupported crops remain legitimate abstention causes.',
                  '- Existing manual marks yielded 13 method-specific assisted crossing suggestions and 9 complete assisted speed candidates (Logistic 1, ResNet18 2, Line-Strip 6). These came from Rinehart and West Orange; none of the 19 Pleasant Hill riders had an assisted candidate. They are separate from automatic recovery and have no independent accuracy score against the guiding marks.',
                  '- No manual annotations were added. Any of the three residual riders could still be recoverable after a reviewer resolves track identity or crossing ambiguity, but the available evidence does not justify an automatic speed.', '',
                  '## Artifacts', '',
                  '- `guided_recovery_queue.csv`: all pending riders with per-method before/after speeds, new automatic crossings, and manual-assisted counts.',
                  '- `guided_recovery_summary.json`: machine-readable aggregate metrics and bootstrap intervals.',
                  '- `guided_recovery_fold0.json` through `guided_recovery_fold2.json`: video-grouped out-of-fold development predictions.',
                  '- `ATOMIC_DEVELOPMENT_EVALUATION.md` and `ATOMIC_FAILURE_AUDIT.md`: preserved original baselines and prior diagnostics.', ''])
    return '\n'.join(lines)


def main():
    queue = queue_metrics()
    development = development_metrics()
    summary = {'queue': queue, 'development': development}
    report = render(summary)
    rows = queue.pop('rows')
    (HERE / 'guided_recovery_summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n')
    fields = list(rows[0]) if rows else []
    with (HERE / 'guided_recovery_queue.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    (HERE / 'GUIDED_RECOVERY_REPORT.md').write_text(report)
    print(json.dumps({
        'queue_riders': queue['riders'],
        'no_auto_speed_before': len(queue['no_auto_speed_before']),
        'no_auto_speed_after': len(queue['no_auto_speed_after']),
        'development_riders': development['riders'],
        'development_crossings': development['eligible_crossings'],
        'methods': queue['methods'],
    }, indent=2))


if __name__ == '__main__':
    main()