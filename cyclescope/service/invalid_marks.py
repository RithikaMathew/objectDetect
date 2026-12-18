"""Immutable invalid contact identities and per-video resolution receipts."""
from collections import defaultdict
from functools import lru_cache
import json
import math
from . import team_paths
from pathlib import Path

REGISTRY = team_paths.config(Path(__file__).resolve().parents[2], 'invalid_marks.json')
REVIEW_LABEL = 'Invalid mark removed, re-review needed'


@lru_cache(maxsize=1)
def entries_by_video():
    groups = defaultdict(list)
    for entry in json.loads(REGISTRY.read_text()):
        groups[entry['video_id']].append(entry)
    return dict(groups)


def entries(video_id):
    return entries_by_video().get(video_id, ())


def reference_exposure(video_id, track):
    track_ids = {track.get('id'), *track.get('merged_member_ids', [])}
    return next((entry['review_exposure'] for entry in entries(video_id)
                 if entry['track_id'] in track_ids and entry.get('review_exposure')), None)


def unresolved(state):
    resolved = state.get('invalid_mark_resolutions', {})
    return [entry for entry in entries(state.get('id'))
            if entry['status']=='unresolved' and entry['id'] not in resolved]


def matches(video_id, track_ids, slot, frame, point):
    if not isinstance(point, (tuple, list)):
        return None
    return next((entry for entry in entries(video_id)
                 if entry['track_id'] in track_ids and entry['slot']==slot
                 and entry['frame']==frame and entry['point']==list(point)), None)


def contacts(video_id, track):
    active = track.get('speed_contacts', {})
    if not entries(video_id):
        return active
    track_ids = {track.get('id'), *track.get('merged_member_ids', [])}
    return {slot:mark for slot,mark in active.items()
            if not matches(video_id, track_ids, slot, mark.get('frame'), mark.get('point'))}


def filtered_track(video_id, track):
    if not track.get('speed_contacts') or not entries(video_id):
        return track
    return {**track, 'speed_contacts':contacts(video_id, track)}


def ledger_entry(row):
    track_ids = {int(value) for value in (row.get('track_id'), row.get('marked_track_id')) if value not in (None,'')}
    return matches(row['video_id'], track_ids, f"{int(row['line_id'])-1}_{row.get('mark_kind','crossing')}",
                   int(row['frame']) if row.get('frame') not in (None,'') else None,
                   json.loads(row.get('raw_point') or 'null'))


def reference_entry(row):
    return matches(row['video'], {row['track']}, f"{row['stored_line']}_crossing",
                   row['human_frame'], row['point'])


def has_valid_replacement(state, track_id, gate):
    if not gate or len(gate.get('lines', [])) != 2:
        return False
    track = next((t for t in state['tracks'] if not t.get('deleted') and not t.get('suppressed')
                  and track_id in {t['id'], *t.get('merged_member_ids', [])}), None)
    if not track:
        return False
    marks = contacts(state['id'], track)
    pair = [marks.get(slot) for slot in ('0_crossing', '1_crossing')]
    if not all(pair) or abs(pair[0]['frame'] - pair[1]['frame']) <= 1:
        return False
    physical = set()
    for mark in pair:
        x,y = mark['point']
        distances = []
        for (ax,ay),(bx,by) in gate['lines']:
            span = math.hypot(bx-ax, by-ay)
            if not span:
                return False
            distances.append(abs((bx-ax)*(y-ay)-(by-ay)*(x-ax))/span)
        if min(distances) > 28 or abs(distances[0]-distances[1]) < 6:
            return False
        physical.add(distances.index(min(distances)))
    return len(physical)==2
