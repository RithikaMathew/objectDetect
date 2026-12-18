"""Independent contact marks, stored apart from ordinary edits and model results."""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import uuid

from . import speed_methods, speed_warnings


def available(state,gate):
    return (speed_methods.partition(state['id'])!='test' and not speed_methods.manual_first(state)
            and bool(gate and gate.get('distance_feet') and len(gate.get('lines',[]))==2))


def saved(folder,tid):
    return list((Path(folder)/'blind-speed-references'/str(tid)).glob('[!.]*.json'))


def clip_info(folder,state,track,gate):
    meta=state['meta']
    frames=[b[0] for b in track.get('boxes',[])]
    if not frames:
        frames=[int(row['frame'])-1 for row in track.get('observations',[]) if row.get('frame') is not None]
    return dict(video_name=state.get('name',state['id']),track_id=track['id'],fps=meta['fps'],
                first_frame=max(0,min(frames,default=0)-30),last_frame=max(frames,default=0),
                lines=gate['lines'],times=speed_methods.playback_pts(meta,folder))


def save(folder,state,track,gate,reviewer,unexposed,contacts):
    reviewer=reviewer.strip()
    if not reviewer or len(reviewer)>100 or not unexposed:
        raise ValueError('Enter a reviewer name and confirm this reviewer has not seen any estimates or prior marks for this rider.')
    if len(contacts)!=2:
        raise ValueError('Save one front-tire contact for each physical line.')
    if not available(state,gate):
        raise ValueError('Independent collection is unavailable for this video or timing gate.')
    meta=state['meta']
    for slot,mark in enumerate(contacts):
        x,y=mark['point']
        if not (0<=mark['frame']<meta['frames'] and math.isfinite(x) and math.isfinite(y)
                and 0<=x<=meta['width'] and 0<=y<=meta['height']):
            raise ValueError('Choose valid points inside the video.')
        if speed_warnings.physical_line(mark['point'],gate)!=slot:
            raise ValueError(f'The point for Line {slot+1} must be clearly closer to that physical line.')
    first,second=contacts
    pts=speed_methods.playback_pts(meta,folder)
    timing={**meta,'frame_timestamps_s':pts}
    elapsed,clock=speed_warnings.elapsed_time(first['frame'],second['frame'],timing)
    if not elapsed or elapsed<=1/meta['fps']:
        raise ValueError('The crossings must be more than one frame apart to calculate a reference.')
    for previous in saved(folder,track['id']):
        if json.loads(previous.read_text())['reviewer'].casefold()==reviewer.casefold():
            raise ValueError('This reviewer already saved a pair for this rider. The original pair is retained.')
    directory=Path(folder)/'blind-speed-references'/str(track['id'])
    directory.mkdir(parents=True,exist_ok=True)
    receipt=dict(id=uuid.uuid4().hex,video=state['id'],track=track['id'],reviewer=reviewer,
                 saved_at=datetime.now(timezone.utc).isoformat(),attested_no_prior_exposure=True,
                 contacts=contacts,distance_feet=gate['distance_feet'],gate=gate,clock=clock,
                 video_identity=meta.get('input_video_sha256'),elapsed_s=elapsed,
                 mph=gate['distance_feet']*3600/(5280*elapsed),
                 provenance='prospective_blind_review')
    final=directory/(receipt['id']+'.json')
    temp=final.with_suffix('.tmp')
    temp.write_text(json.dumps(receipt,indent=2))
    os.replace(temp,final)
    return {'id':receipt['id'],'saved':True}
