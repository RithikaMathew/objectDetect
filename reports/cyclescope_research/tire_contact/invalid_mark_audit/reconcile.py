"""Rebuild development reference tables using existing snapshots and predictions."""
import csv
import json
from pathlib import Path
from statistics import mean, median
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parents[2]
sys.path[:0] = [str(REPO), str(ROOT), str(ROOT/'round3')]
from cyclescope.service import current_speed_comparison, invalid_marks, library
from dev_guard import load, partition
from evaluate_experiment import frame_summary, speed_rows


def read_development(filename, universe):
    with (ROOT/filename).open() as stream:
        return [row for row in csv.DictReader(stream) if row['video_id'] in universe]


def write_csv(name, rows):
    with (HERE/name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def group_speed(rows):
    values = [float(r['human_mph']) for r in rows if r['human_mph']]
    return dict(n=len(values), mean_mph=mean(values) if values else None,
                median_mph=median(values) if values else None)


def main():
    allowed = partition()
    ledger = read_development('ground_truth.csv', allowed)
    tracks = read_development('track_matches.csv', allowed)
    before_phase0 = group_speed(tracks)
    sites = sorted({r['site'] for r in tracks})
    sites_before = {site:group_speed([r for r in tracks if r['site']==site]) for site in sites}
    excluded = set()
    for row in ledger:
        invalid = invalid_marks.ledger_entry(row)
        row['invalid_mark_id'] = invalid['id'] if invalid else ''
        if invalid:
            if row['role']=='current':
                excluded.add((row['video_id'], row['track_id']))
            row.update(role='excluded',usable_mark='False')
    for row in tracks:
        if (row['video_id'], row['track_id']) in excluded:
            for field in ('human_frame_1','human_frame_2','human_mph','human_time_basis','opposite_order','current_speed_source'):
                row[field]=''
            row.update(human_order='unavailable',two_usable_human_marks='False')
    write_csv('development_ground_truth.csv', ledger)
    write_csv('development_rider_tracks.csv', tracks)
    _, raw = load()
    eligible = [r for r in raw if not r['duplicate_line'] and r['line'] is not None]
    models = json.loads((ROOT/'round3/b1_predictions.json').read_text())
    estimates = []
    paired = []
    reference = speed_rows(eligible, {})
    for method, observations in models.items():
        predictions = {int(k):v for k,v in observations.items()}
        scores = frame_summary(eligible,predictions)
        pairs = speed_rows(eligible,predictions)
        estimated = [p for p in pairs if p['automatic'] is not None]
        estimates.append(dict(method=method,predicted=scores['n'],eligible=len(eligible),
            frame_mae=scores['mae'],within_two_frames=scores['within_2'],
            paired_speeds=len(estimated),reference_riders=len(reference),
            speed_mae_mph=mean(abs(p['automatic']-p['human']) for p in estimated)))
        paired.extend(dict(method=method,**p) for p in pairs)
    write_csv('development_timing_summary.csv',estimates)
    write_csv('development_speed_pairs.csv',paired)
    website = {}
    for video in invalid_marks.entries_by_video():
        path=REPO/'cyclescope/data/jobs'/video/'state.json'
        state=json.loads(path.read_text())
        original=json.loads((REPO/'cyclescope/data/invalid-mark-backups/20261205'/f'{video}.json').read_text())
        speeds=current_speed_comparison.summarize(REPO,state)
        old=original.get('analysis', {}).get('speeds', {})
        relevant={e['track_id'] for e in invalid_marks.entries(video)}
        website[video] = dict(review_complete=library.summary(state)['review_complete'],
            affected_tracks={tid:dict(previous_mph=old.get(str(tid),{}).get('median_mph'),
                current=next((m for m in speeds['measurements'] if m['track_id']==tid),None))
                for tid in relevant})
    (HERE/'summary.json').write_text(json.dumps(dict(phase0_development_before=before_phase0,
        phase0_development_after=group_speed(tracks),round3_development_eligible=len(eligible),
        phase0_by_site={site:dict(before=sites_before[site],
            after=group_speed([r for r in tracks if r['site']==site])) for site in sites},
        round3_reference_riders=len(reference),website=website),indent=2)+'\n')


if __name__ == '__main__':
    main()
