"""Read-only summaries of explicitly finished location reviews."""
import csv
import json
import threading
from collections import Counter
from datetime import datetime
from statistics import mean, median
from pathlib import Path
from . import library, current_speed_comparison, quality

_cache = {}
_guard = threading.RLock()


def video_result(root, path):
    stat = path.stat()
    token = (stat.st_mtime_ns, stat.st_size, str(root))
    with _guard:
        old = _cache.get(str(path))
        if old and old[0] == token:
            return old[1]
    state = json.loads(path.read_text())
    active = [t for t in state.get('tracks', []) if not t.get('deleted') and not t.get('suppressed')]
    score = quality.scorecard(path.parent, state)
    row = dict(id=state['id'], name=state.get('name', state['id']),
               counts=dict(Counter(t['cls'] for t in active)),
               speeds=current_speed_comparison.summarize(root, state),
               excel=library.summary(state)['count_comparison'],
               decisions=dict(Counter(state.get('decisions', {}).values())),
               interactions_pending=bool(state.get('analysis', {}).get('interactions_pending', True)),
               quality=score.get('review_scores'), quality_reason=score.get('baseline_reason', score.get('pending_reason')),
               model_key=score.get('model_key'),
               review_classes=(state.get('review_completion') or {}).get('classes', []))
    with _guard:
        _cache[str(path)] = (token, row)
    return row


def collect(root, data, location):
    paths=[]; ready=0; pending=0
    for path in sorted(Path(data).glob('*/state.json')):
        brief=library.read(path)
        if brief['location'] != location or brief.get('research_label_only'):
            continue
        if brief['status'] != 'ready':
            pending += 1
            continue
        ready += 1
        if brief['review_complete']:
            paths.append(path)
    rows=[video_result(root, path) for path in paths]
    return dict(location=location, reviewed=len(rows), ready=ready, processing_or_failed=pending,
                aggregate=aggregate(rows), speed_references=references(root,location),
                videos=rows, scope='Aggregates include complete source-linked study intervals without overlapping times. Counts sum reviewed identities; riders spanning adjacent clips can still appear twice.',
                quality_note='Assisted pipeline agreement with your edits, not independent detector accuracy or mAP.')


def aggregate(rows):
    """Combine comparable disjoint intervals; withhold every overlapping pair."""
    spans=[]; excluded=[]
    for row in rows:
        excel=row['excel']
        if not excel.get('comparable'):
            excluded.append(dict(id=row['id'],reason=excel.get('reason') or 'No matching Excel count interval could be established.'))
            continue
        try:
            start=datetime.fromisoformat(excel['interval_start'])
            # Normalize offsets for comparisons without mixing aware/naive clocks.
            start=start.timestamp() if start.tzinfo else (start-datetime(1970,1,1)).total_seconds()
            end=start+excel['interval_minutes']*60
            spans.append((start,end,row))
        except (ValueError,KeyError,TypeError):
            excluded.append(dict(id=row['id'],reason='Study interval time is unavailable.'))
    overlapping=set()
    for i,(start,end,row) in enumerate(spans):
        for other_start,other_end,other in spans[i+1:]:
            if start<other_end and other_start<end:
                overlapping.update((row['id'],other['id']))
    selected=[]
    for start,end,row in spans:
        if row['id'] in overlapping:
            excluded.append(dict(id=row['id'],reason='Overlaps another reviewed study interval; excluded to avoid double counting.'))
        else:selected.append(row)
    values=[m['mph'] for row in selected for m in row['speeds'].get('measurements',[])]
    current=sum(row['counts'].get('cyclist',0) for row in selected)
    expected=sum(row['excel']['expected_cyclists'] for row in selected)
    return dict(included_ids=[r['id'] for r in selected],excluded=excluded,
                coverage_warnings=[dict(id=r['id'],message=r['excel']['coverage_warning']) for r in selected if r['excel'].get('coverage_warning')],
                videos=len(selected),hours=sum(r['excel']['interval_minutes']/60 for r in selected),
                cyclists=current if selected else None,excel_cyclists=expected if selected else None,
                count_difference=current-expected if selected else None,
                pedestrians=sum(r['counts'].get('person',0) for r in selected) if selected else None,
                mean_mph=mean(values) if values else None,median_mph=median(values) if values else None,
                speed_sample=len(values),without_speed=sum(r['speeds'].get('without_speed',0) for r in selected),
                speed_sources=dict(sum((Counter(r['speeds'].get('sources',{})) for r in selected),Counter())))


def references(root,location):
    # Same exact-unit reference dataset and candidate aliases as the Overview.
    from . import repository
    from speed_site_screen import CANDIDATES
    path=Path(root)/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    if not path.exists():return []
    groups={};facilities={}
    with path.open() as stream:
        for record in csv.DictReader(stream):
            street=record['street']
            if location==street or location in CANDIDATES.get(street,[]):
                groups.setdefault(street,[]).append(float(record['recomputed_mph']))
                facilities.setdefault(street,set()).add(record.get('facility','Unknown'))
    return [dict(location=street,mean_mph=mean(values),sample=len(values),
                 facilities=sorted(facilities[street]),source=str(path.relative_to(root)),mapping='candidate_alias_not_verified',
                 scope='Whole workbook reference group; not matched riders or the same reviewed time intervals.')
            for street,values in sorted(groups.items())]
