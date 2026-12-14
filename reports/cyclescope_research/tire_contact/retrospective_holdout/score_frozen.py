"""Score completed blind predictions against the sealed holdout references."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

from audit_saved import HERE, TIRE, SITES, load, read_csv, excel_reference, summarize


def write_csv(path, rows):
    import csv
    with path.open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def video_keys(items, site):
    return [key for key in items if site == 'Overall' or key[0] == site]


def predicted_speed(first, second, distance, fps):
    if first is None or second is None:
        return None
    if first.get('pts') is not None and second.get('pts') is not None:
        elapsed = abs(first['pts'] - second['pts'])
    else:
        elapsed = abs(first['frame'] - second['frame']) / fps
    return distance * 3600 / (5280 * elapsed) if elapsed > 1 / fps else None


def score(predictions, output):
    freeze = load(HERE / 'freeze.json')
    by_id = {r['id']: r for r in freeze['videos']}
    names = load(HERE.parents[3] / 'cyclescope/config/speed_methodologies.json')
    methods = freeze['inference']['methods']
    files = sorted(predictions.glob('*.json'))
    reports = {p.stem: load(p) for p in files}
    if set(reports) != set(by_id):
        raise ValueError(f'Missing or unexpected video results: {set(reports) ^ set(by_id)}')
    track_results = {}
    timing = defaultdict(list)
    for vid, report in reports.items():
        frozen = by_id[vid]
        if (report['video'] != vid or report['site'] != frozen['site']
                or report['sha256'] != frozen['input_sha256']):
            raise ValueError(f'Result identity does not match the freeze for {vid}')
        for rider, result in report['tracks'].items():
            if set(result['methods']) != set(methods):
                raise ValueError(f'Incomplete method record for {vid}/{rider}')
            track_results[frozen['site'], vid, int(rider)] = result['methods']
            timing[frozen['site'], 'Bundle per cyclist'].append(result['elapsed_s'])
            for k, v in result['components'].items():
                timing[frozen['site'], k].append(v)
        timing[frozen['site'], 'Bundle per video'].append(report['elapsed_s'])

    rows = [r for r in load(TIRE / 'round2/physical_marks.json')
            if r['split'] == 'test' and r['line'] is not None and not r['duplicate_line']]
    marks = {(r['site'], r['video'], r['track'], r['line'] + 1): r['human_frame'] for r in rows}
    eligible = {(r['site'], r['video'], int(r['track']))
                for r in read_csv(TIRE / 'round2/final_rider_pairs.csv')}
    assert len(marks) == 70 and len(eligible) == 34
    metadata = {(r['site'], r['video'], r['track']): r for r in rows}
    matches = {(r['site'], r['video_id'], int(r['track_id'])): int(r['original_track_id'])
               for r in read_csv(TIRE / 'track_matches.csv')
               if r['video_id'] in by_id and r['original_track_id'] and r['original_class'] == 'cyclist'}
    matched_results = {key: track_results[key[:2] + (original,)] for key, original in matches.items()
                       if key[:2] + (original,) in track_results}
    errors = {m: {} for m in methods}
    speeds = {m: {} for m in methods}
    for key, expected in marks.items():
        hits = matched_results.get(key[:3], {})
        for method in methods:
            hit = hits.get(method, {}).get(str(key[3]))
            if hit is not None:
                errors[method][key] = hit['frame'] - expected
    for key in eligible:
        for method, hits in matched_results.get(key, {}).items():
            ref = metadata[key]
            gate_distance = by_id[key[1]]['gate']['distance_feet']
            if gate_distance != ref['distance_ft']:
                raise ValueError(f'Distance differs from the frozen reference for {key}')
            v = predicted_speed(hits.get('1'), hits.get('2'), gate_distance, ref['fps'])
            if v is not None:
                speeds[method][key] = v
    common_marks = set.intersection(*(set(data) for data in errors.values()))
    common_riders = set.intersection(*(set(data) for data in speeds.values()))

    excel = excel_reference()
    crossing_rows, speed_rows = [], []
    for scope, crossing_keys, speed_keys in [('all', sorted(marks), sorted(eligible)),
                                              ('common_eight', sorted(common_marks), sorted(common_riders))]:
        for site in [*SITES, 'Overall']:
            ck = video_keys(crossing_keys, site)
            sk = video_keys(speed_keys, site)
            for method in methods:
                label = dict(scope=scope, site=site, method=names[method]['name'])
                crossing_rows.append(label | summarize(ck, errors[method], 'crossing'))
                if site != 'Overall':
                    speed_rows.append(label | summarize(sk, speeds[method], 'speed', excel[site]))
                else:
                    # Overall coverage is meaningful. A pooled speed mean describes
                    # the returned group, but the facility mix is method-dependent.
                    pooled = summarize(sk, speeds[method], 'speed', np.concatenate(list(excel.values())))
                    for k in pooled:
                        if k.startswith(('excel', 'signed_difference', 'absolute_difference',
                                         'absolute_percent_error')):
                            pooled[k] = None
                    speed_rows.append(label | pooled)

    time_rows = []
    components = sorted({stage for _, stage in timing})
    for site in [*SITES, 'Overall']:
        for stage in components:
            values = timing[site, stage] if site != 'Overall' else [
                v for s in SITES for v in timing[s, stage]]
            if values:
                q1, median, q3 = np.quantile(values, [.25, .5, .75])
                time_rows.append(dict(site=site, stage=stage, n=len(values), median_s=median,
                                      q1_s=q1, q3_s=q3, total_s=sum(values)))
    output.mkdir(exist_ok=False)
    write_csv(output / 'crossings.csv', crossing_rows)
    write_csv(output / 'excel_speeds.csv', speed_rows)
    write_csv(output / 'inference_time.csv', time_rows)
    audit = dict(eligible_crossings=len(marks), eligible_speeds=len(eligible),
                 common_crossings=len(common_marks), common_speeds=len(common_riders),
                 unmatched_crossing_references=sum(key[:3] not in matched_results for key in marks),
                 unmatched_speed_references=sum(key not in matched_results for key in eligible),
                 media_receipts=[{k: v for k, v in report.items() if k != 'tracks'}
                                 for report in reports.values()])
    (output / 'audit.json').write_text(json.dumps(audit, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('predictions', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    score(args.predictions, args.output)
