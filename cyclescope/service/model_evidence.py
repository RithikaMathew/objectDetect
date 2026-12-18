"""Read-only model scores from original exports; never infer missing confidence."""
import csv
import io
import math
import os
from functools import lru_cache
from . import team_paths
from pathlib import Path
import zipfile


def number(value):
    try:
        value=float(value)
        return value if math.isfinite(value) and 0<=value<=1 else None
    except (ValueError,TypeError):return None


def person(row):
    return dict(detector_mean_confidence=number(row.get('mean_conf')),detector_label=row.get('det_label'),
        xclip_bicyclist=number(row.get('weighted_bicyclist')),xclip_pedestrian=number(row.get('weighted_pedestrian')),
        final_pipeline_label=row.get('label'),source='original tracks CSV',score_scope='track_summary_not_current_frame')


def vehicle_stats(text):
    header=[];result={}
    for row in csv.reader(io.StringIO(text)):
        if not row:continue
        if row[0] in ('person_track','vehicle_track'):header=row;continue
        if header and header[0]=='vehicle_track':
            values=dict(zip(header,row));result[str(values['vehicle_track'])]=dict(detector_mean_confidence=number(values.get('mean_conf')),
                xclip_bicyclist=None,xclip_pedestrian=None,source='original vehicle track stats CSV',score_scope='track_summary_not_current_frame')
    return result


@lru_cache(maxsize=16)
def archived(path,size,mtime):
    result={}
    try:
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.endswith('_tracks.csv'):
                    for row in csv.DictReader(io.StringIO(archive.read(name).decode())):result[('person',str(row['track_id']))]=person(row)
                elif name.endswith('_track_stats.csv'):
                    for tid,entry in vehicle_stats(archive.read(name).decode()).items():result[('vehicle',tid)]=entry
    except (OSError,ValueError,KeyError,zipfile.BadZipFile):return {}
    return result


def for_state(root,state):
    jid=str(state.get('id',''))
    archive=team_paths.shared('jobs', os.getenv('DATA_DIR',str(Path(root)/'cyclescope/data/jobs')))/jid/'remote-evidence.zip' if jid.isalnum() else None
    evidence={}
    if archive and archive.exists():
        stat=archive.stat();evidence=archived(str(archive),stat.st_size,stat.st_mtime_ns)
    tracks={t['id']:t for t in state.get('tracks',[])};result={}
    for track in tracks.values():
        members=[]
        for tid in track.get('merged_member_ids',[track['id']]):
            member=tracks.get(tid)
            if not member or member.get('source')=='manual':continue
            item=member.get('model_evidence') or evidence.get((member.get('pipeline_stream'),str(member.get('pipeline_id'))))
            if item:members.append(dict(track_id=tid,pipeline_id=member.get('pipeline_id'),**item))
        result[str(track['id'])]=dict(members=members,manual=track.get('source')=='manual',merged=len(track.get('merged_member_ids',[]))>1)
    return result
