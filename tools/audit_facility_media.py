"""T1 local-media preflight. No SSH, inference, speed fitting, or facility labels.

Inspect first/middle/last recorded contact samples, retaining all 30 manual
encounters including the encounter without a usable speed. Automatic identities
remain independent from manual identities. Availability is not a facility label.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import uuid

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN = 'vision3/best/test_colonial/exp_results/scale_validation/20261118T023121Z_167f869d'
DEFAULT_CLIPS = 'vision3/best/test_colonial/exp_results/scale_validation/20261118T032945Z_6fd7d394'


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def coverage(samples, clips, durations):
    """Match recorded playback seconds to actual excerpt duration, not camera time."""
    result = []
    for sample in samples:
        t = sample['review_offset_s']
        matches = []
        for clip in clips:
            duration = durations.get(clip['clip_id'])
            offset = t - clip['start_s']
            if duration is not None and 0 <= offset < min(duration, clip['end_s'] - clip['start_s']):
                matches.append(dict(clip_id=clip['clip_id'], excerpt_offset_s=offset))
        result.append({**sample, 'local_media': matches})
    return result


def representatives(points):
    points = sorted(points, key=lambda p: p['review_offset_s'])
    return [points[i] for i in sorted({0, len(points) // 2, len(points) - 1})] if points else []


def carry_labels(previous, destination, encounter_ids):
    """Copy original human events without relabeling or rewriting their provenance."""
    copied={}
    if previous is None:return copied
    for source in (Path(previous)/'labels').glob('*/*.json'):
        value=json.loads(source.read_text())
        if value.get('encounter_id') not in encounter_ids:continue
        target=Path(destination)/'labels'/source.parent.name/source.name
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():
            if sha(target)!=sha(source):raise ValueError('Conflicting annotation event ID')
        else:shutil.copyfile(source,target)
        copied[str(source)]=sha(target)
    return copied


def audit(root, run, clips_run, out):
    data_path = run / 'data.json'
    data = json.loads(data_path.read_text())
    manifest = {r['clip_key']: r for r in data['tables']['Manifest']}
    observations_path = root / 'manual/analysis/normalized_observations.json'
    observations = json.loads(observations_path.read_text())['observations']
    requests_path = clips_run / 'requests.json'
    clips = json.loads(requests_path.read_text())
    receipt = json.loads((clips_run / '_SUCCESS').read_text())
    hashes = {str(data_path): sha(data_path), str(observations_path): sha(observations_path),
              str(requests_path): sha(requests_path), str(clips_run / '_SUCCESS'): sha(clips_run / '_SUCCESS'),
              str(Path(__file__)): sha(__file__)}
    durations, media_errors = {}, {}
    for clip in clips:
        path = clips_run / 'clips' / (clip['clip_id'] + '.mp4')
        try:
            actual = sha(path)
            if receipt['hashes'].get(path.name) != actual:
                raise ValueError('Source media hash does not match extraction receipt')
            probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                '-show_entries', 'stream=duration', '-of', 'json', str(path)], text=True))
            durations[clip['clip_id']] = float(probe['streams'][0]['duration'])
            hashes[str(path)] = actual
        except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError) as exc:
            media_errors[clip['clip_id']] = str(exc)

    # Only canonical entries: do not count the alternative estimators as riders.
    speed_rows = [r for r in data['tables']['Speeds'] if r['estimator'] in
                  ('historical_manual_path_distance_over_time', 'saved_automatic_partial_track_estimate')]
    trajectory_cache = {}
    rows = []
    for row in speed_rows:
        key, eid = row['clip_key'], row['encounter_id']
        source = manifest[key]
        point_error = None
        if row['stream'] == 'manual':
            points = [dict(review_offset_s=float(p['seconds']), x=p['x'], y=p['y'],
                           frame=None, point_source=str(observations_path))
                      for p in observations if p['encounter_id'] == eid]
            proxy = 'rear_tire_per_historical_instructions_not_per_point_verified'
        else:
            folder = run / 'remote_inputs/windows' / key
            try:
                if key not in trajectory_cache:
                    log_path, trajectory_path = folder / 'run_log.json', folder / 'trajectories.csv'
                    hashes[str(log_path)], hashes[str(trajectory_path)] = sha(log_path), sha(trajectory_path)
                    with trajectory_path.open() as f:
                        trajectory_cache[key] = (json.loads(log_path.read_text()), list(csv.DictReader(f)))
                log, trajectory = trajectory_cache[key]
                tid = eid.rsplit('automatic_', 1)[1]
                # Frame one is source playback offset zero. This conversion is
                # for locating footage, not replacing the legacy speed clock.
                points = [dict(review_offset_s=(int(p['frame']) - 1) / float(log['fps']),
                               x=float(p['foot_x']), y=float(p['foot_y']), frame=int(p['frame']),
                               point_source=str(folder / 'trajectories.csv'))
                          for p in trajectory if p['track_id'] == tid and not int(p.get('coasted', 0))]
            except (OSError, ValueError, KeyError) as exc:
                points, point_error = [], str(exc)
            proxy = 'automatic_bounding_box_bottom_centre_not_verified_tire'
        samples = coverage(representatives(points), [c for c in clips if c['source_clip'] == key], durations)
        available = sum(bool(p['local_media']) for p in samples)
        status = 'available' if samples and available == len(samples) else 'partial' if available else 'missing'
        rows.append(dict(encounter_id=eid, stream=row['stream'], site=row['site'], source_clip=key,
            media_status=status, required_samples=len(samples), available_samples=available,
            contact_proxy=proxy, samples=samples, recorded_samples=len(points),
            reference_facilities=sorted({g['facility'] for g in source['reference_groups']}),
            facility_status='unknown', reason='Human speed-blind facility review not performed',
            point_error=point_error, remote_review_video=source['review_video_path'],
            missing_review_offsets_s=[p['review_offset_s'] for p in samples if not p['local_media']],
            has_usable_saved_speed=row['speed_mph'] is not None))
    out.mkdir(parents=True, exist_ok=False)
    summary = {stream: {status: sum(r['stream'] == stream and r['media_status'] == status for r in rows)
                       for status in ('available', 'partial', 'missing')} for stream in ('manual', 'automatic')}
    blocked = any(r['media_status'] != 'available' for r in rows)
    audit_data = dict(run_id=out.name, status='blocked_missing_media' if blocked else 'ready_for_human_review',
        clips_run=str(clips_run.resolve()),
        summary=summary, riders=rows, media_errors=media_errors, input_hashes=hashes,
        sampling='First, middle, last recorded non-coasted contact sample; all required for available status',
        limitation='Representative-frame availability does not establish full-track visibility, identity, facility, camera clock continuity or blinding.',
        source_time_basis='Saved review playback seconds; automatic one-based frame minus one divided by saved FPS; camera clock unverified',
        inference=False, remote_access=False, human_labels=0)
    (out / 'audit.json').write_text(json.dumps(audit_data, indent=2, allow_nan=False) + '\n')
    with (out / 'rider_media.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in r.items()} for r in rows)
    lines = ['# T1 local media preflight', '', f'Status: {audit_data["status"]}. No inference, remote access, labels or speed changes.', '',
             '| Stream | Available | Partial | Missing |', '|---|---:|---:|---:|']
    lines += [f'| {s} | {c["available"]} | {c["partial"]} | {c["missing"]} |' for s,c in summary.items()]
    lines += ['', 'All 30 manual encounters are retained, including the encounter without a usable speed.',
              'Availability requires the first, middle and last recorded contact samples in verified local excerpts.',
              'See rider_media.csv for every identity, missing playback offset and source path.',
              'No rider has been assigned a facility. No matched-only statistics have been calculated.', '',
              'Next: obtain missing media, then prepare a speed-blind human facility review. Preserve separate reference subgroups at sites such as Colonial.',
              'This preflight stops before labeling, workbook changes, new jobs or timing-page changes.']
    if blocked:
        lines += ['', '## Missing local coverage', '',
                  '| Encounter | Coverage | Missing review-playback offsets (seconds) |',
                  '|---|---|---|']
        lines += [f'| {r["encounter_id"]} | {r["media_status"]} | '
                  + ', '.join(f'{t:.3f}' for t in r['missing_review_offsets_s']) + ' |'
                  for r in rows if r['media_status'] != 'available']
    (out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    marker = dict(status='blocked_missing_media' if blocked else 'ready_for_human_review',
                  task_complete=not blocked, input_hashes=hashes,
                  output_hashes={name: sha(out / name) for name in ('audit.json', 'rider_media.csv', 'REPORT.md')})
    (out / ('_FAILED' if blocked else '_SUCCESS')).write_text(json.dumps(marker, indent=2) + '\n')
    return audit_data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase-a-run', type=Path, default=ROOT / DEFAULT_RUN)
    p.add_argument('--clips-run', type=Path)
    p.add_argument('--out', type=Path)
    a = p.parse_args()
    from cyclescope.service.study import audit as previous_audit
    try:previous=previous_audit(ROOT)[0]
    except FileNotFoundError:previous=None
    if a.clips_run is None:
        from cyclescope.service.study import clip_catalog
        a.clips_run=clip_catalog(ROOT)[0]
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:8]
    out = a.out or ROOT / 'reports/timing_lines/facility_media' / stamp
    result = audit(ROOT, a.phase_a_run, a.clips_run, out)
    carried=carry_labels(previous,out,{r['encounter_id'] for r in result['riders']})
    (out/'labels_carried_forward.json').write_text(json.dumps(dict(source_inventory=str(previous),
        annotation_hashes=carried,note='Original events copied unchanged; their evidence, judgments and timestamps remain as originally recorded.'),indent=2)+'\n')
    print(json.dumps(dict(report=str(out / 'REPORT.md'), status=result['status'], summary=result['summary'])))
    return 2 if result['status'] == 'blocked_missing_media' else 0


if __name__ == '__main__':
    raise SystemExit(main())
