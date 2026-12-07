"""Read-only Gate 1 extraction. Run from the repository root."""
from bisect import bisect_right
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import random
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.audit_cyclescope_research import active, finish_state, gate_speed, library, quality
from cyclescope.service import invalid_marks

OUT = Path(__file__).resolve().parent
EVIDENCE = OUT.parent / 'evidence.json'
JOBS = ROOT / 'cyclescope/data/jobs'
SEED = 20261204
MIN_IOU = 0.45
MIN_OVERLAP = 0.20
MIN_SHARED = 3
AMBIGUITY_MARGIN = 0.10
CONTACT_KEY = re.compile(r'^([01])_(crossing|before|after)$')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def box_index(track):
    boxes = {frame: tuple(bounds) for frame, *bounds in track.get('boxes', [])}
    boxes.update({int(frame): tuple(box) for frame, box in track.get('keys', {}).items()})
    return boxes


def iou(a, b):
    inter = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
    return inter/union if union > 0 else 0


def match_snapshot(track, boxes, originals):
    lineage = set(track.get('merged_member_ids', [track['id']]))
    candidates = []
    for original, other in originals:
        shared = boxes.keys() & other.keys()
        if len(shared) < MIN_SHARED:
            continue
        overlap = len(shared) / min(len(boxes), len(other))
        score = sum(iou(boxes[f], other[f]) for f in shared) / len(shared)
        if score >= MIN_IOU and overlap >= MIN_OVERLAP:
            candidates.append(dict(id=original['id'], cls=original['cls'], in_lineage=original['id'] in lineage,
                                   mean_iou=score, shared_frames=len(shared), overlap=overlap))
    candidates.sort(key=lambda x: (-x['in_lineage'], -x['mean_iou'], -x['shared_frames'], x['id']))
    if not candidates:
        return None, 'no_supported_match', candidates
    best = candidates[0]
    if len(candidates)>1 and best['in_lineage']==candidates[1]['in_lineage'] and best['mean_iou']-candidates[1]['mean_iou']<AMBIGUITY_MARGIN:
        return None, 'ambiguous_match', candidates
    return best, 'lineage_iou' if best['in_lineage'] else 'iou_reidentified', candidates


def timing(meta, folder, needed):
    video = folder/'video.mp4'
    def usable(values):
        return (isinstance(values,list) and len(values)==meta['frames'] and
                all(isinstance(t,(float,int)) and math.isfinite(t) for t in values) and
                all(a<b for a,b in zip(values,values[1:])))
    times=meta.get('frame_timestamps_s')
    if usable(times):
        return times,'saved_pts'
    if video.is_file():
        stat=video.stat()
        try:
            old=json.loads((folder/'interaction_frame_times.json').read_text())
            if old.get('identity')==[stat.st_size,stat.st_mtime_ns] and usable(old.get('times')):
                return old['times'],'validated_pts_cache'
        except (OSError, ValueError):
            pass
        if needed:
            try:
                command=['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_streams',
                         '-show_entries','stream=codec_name,nb_frames:packet=pts_time','-of','json',str(video)]
                probe=json.loads(subprocess.check_output(command,text=True,timeout=45))
                stream=probe['streams'][0]
                if stream['codec_name'] in ('h264','hevc','mpeg4','av1') and int(stream.get('nb_frames',0))==meta['frames']:
                    points=sorted(float(p['pts_time']) for p in probe['packets'])
                    if usable(points):
                        return [x-points[0] for x in points],'playback_packet_pts'
            except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
                pass
    return [],'pts_unavailable'


def frame_pts(frame,times):
    if frame is None or not times or not 0<=frame<=len(times)-1:
        return None
    lower=math.floor(frame)
    upper=math.ceil(frame)
    return times[lower]+(frame-lower)*(times[upper]-times[lower])


def valid_frame(value,count):
    return isinstance(value,int) and not isinstance(value,bool) and 0<=value<count


def valid_point(value,meta):
    return (isinstance(value,list) and len(value)==2 and
            all(isinstance(v,(int,float)) and math.isfinite(v) for v in value) and
            0 <= value[0] <= meta['width'] and 0 <= value[1] <= meta['height'])


def signature(key,contact):
    return key,json.dumps(contact,sort_keys=True,separators=(',',':'))


def historical_marks(state):
    """Index changed/cleared marks and marks surviving only under old IDs."""
    marks=defaultdict(dict)
    for track in state['tracks']:
        for key,contact in track.get('speed_contacts',{}).items():
            if CONTACT_KEY.match(key) and isinstance(contact,dict):
                marks[track['id']][signature(key,contact)]=(key,contact,None)
    for audit in state.get('speed_contact_audit', []):
        for side in ('before','after'):
            for key,contact in (audit.get(side) or {}).items():
                if not CONTACT_KEY.match(key) or not isinstance(contact,dict):
                    continue
                sig=signature(key,contact)
                existing=marks[audit['track_id']].get(sig)
                if existing is None or (side=='after' and (audit.get('before') or {}).get(key)!=contact):
                    marks[audit['track_id']][sig]=(key,contact,audit)
    return marks


def direction(boxes,frame):
    frames=sorted(boxes)
    if len(frames)<2:
        return 'unknown'
    start,end=frames[0],frames[-1]
    if isinstance(frame,int):
        around=[f for f in frames if abs(f-frame)<=30]
        if len(around)>1:
            start,end=around[0],around[-1]
    a,b=boxes[start],boxes[end]
    dx=(b[0]+b[2]-a[0]-a[2])/2
    dy=(b[1]+b[3]-a[1]-a[3])/2
    if max(abs(dx),abs(dy))<2:
        return 'unclear'
    if abs(dx)>=abs(dy):
        return 'image_right' if dx>0 else 'image_left'
    return 'image_down' if dy>0 else 'image_up'


def order(contacts):
    a,b=(contacts.get(str(i)+'_crossing',{}).get('frame') for i in range(2))
    if not isinstance(a,(int,float)) or not isinstance(b,(int,float)):
        return 'incomplete'
    if a==b:
        return 'tied'
    return '1_to_2' if a<b else '2_to_1'


def travel_time_speed(distance, times, fps, frames):
    if distance is None or len(frames)!=2:
        return None,None
    stamps=[frame_pts(frame,times) for frame in frames]
    actual=all(t is not None for t in stamps)
    elapsed=abs(stamps[1]-stamps[0]) if actual else abs(frames[1]-frames[0])/fps
    return (distance*3600/(5280*elapsed) if elapsed>0 else None),('pts' if actual else 'nominal_fps')


def write_csv(path, rows):
    fields=list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def extract():
    random.seed(SEED)
    started=datetime.now(timezone.utc).isoformat()
    evidence=json.loads(EVIDENCE.read_text())
    rows,tracks,videos=[],[],[]
    site_counts=defaultdict(Counter)
    for video in evidence['review']['jobs']:
        jid=video['id']
        folder=JOBS/jid
        state_path=folder/'state.json'
        state=json.loads(state_path.read_text())
        site=library.location(state)
        if site!=video['site'] or not finish_state(state):
            raise ValueError(f'Frozen reviewed manifest no longer matches {jid}')
        counts=site_counts[site]
        counts['videos']+=1
        meta=state['meta']
        gate=gate_speed.config(ROOT,state)
        snapshot_status='verified'
        try:
            quality.baseline(folder,state)
            snapshot_path=folder/state['raw_snapshot']
            snapshot=json.loads(snapshot_path.read_text())
            snapshot_hash=digest(snapshot_path)
        except (OSError,ValueError,KeyError):
            snapshot,snapshot_hash={},None
            snapshot_status='unavailable_or_failed_validation'
        originals=[(t,box_index(t)) for t in snapshot.get('tracks',[]) if active(t)]
        by_original={t['id']:t for t,_ in originals}
        by_current={t['id']:t for t in state['tracks']}
        retained=[t for t in state['tracks'] if t['cls']=='cyclist' and active(t)]
        history=historical_marks(state)
        times,pts_source=timing(meta,folder,bool(history))
        input_hash=meta.get('input_video_sha256')
        local_video=folder/'video.mp4'
        videos.append(dict(site=site,video_id=jid,state_sha256=digest(state_path),input_video_sha256=input_hash,
                           snapshot_sha256=snapshot_hash,snapshot_status=snapshot_status,
                           playback_path=str(local_video.relative_to(ROOT)),local_playback=local_video.is_file(),
                           local_upload=(folder/'upload').is_file(),
                           archive_recording=(state.get('remote_source') or {}).get('path'),
                           remote_playback=((state.get('remote') or {}).get('directory') or '')+'/video.mp4' if (state.get('remote') or {}).get('directory') else None,
                           source_offset_s=meta.get('source_offset_s'),width=meta['width'],height=meta['height'],
                           frames=meta['frames'],fps=meta['fps'],pts_source=pts_source,gate_id=gate.get('id') if gate else None))
        used=set()
        final_ids={t['id'] for t in retained}
        comparisons={}
        for t in retained:
            tid=t['id']
            counts['retained_cyclists']+=1
            boxes=box_index(t)
            chosen,match_status,candidates=match_snapshot(t,boxes,originals)
            matched_id=chosen['id'] if chosen else None
            merged=len(t.get('merged_member_ids',[]))>1 or t.get('source')=='merged'
            category=('merged' if merged else 'reidentified' if chosen and not chosen['in_lineage'] else
                      'manually_added' if t.get('source')=='manual' else
                      'relabeled' if tid in by_original and by_original[tid]['cls']!='cyclist' else 'original')
            counts['track_category:'+category]+=1
            counts['match:'+match_status]+=1
            contacts=invalid_marks.contacts(jid,t)
            current={k:v for k,v in contacts.items() if k in ('0_crossing','1_crossing') and isinstance(v,dict)}
            exposure=invalid_marks.reference_exposure(jid,t)
            auto,diag=None,{}
            if chosen and gate and gate.get('distance_feet'):
                original={**by_original[matched_id],'speed_contacts':{}}
                auto,_,diag=gate_speed.diagnose(original,meta,gate)
            crossings=auto['crossings'] if auto else []
            automatic_frames=[h['frame'] for h in crossings]
            human_frames=[current[key]['frame'] for key in ('0_crossing','1_crossing')
                          if key in current and valid_frame(current[key].get('frame'),meta['frames'])]
            human_order=order(current)
            automatic_order=('1_to_2' if automatic_frames[0]<automatic_frames[1] else '2_to_1') if auto else 'unavailable'
            conflict=bool(auto and human_order in ('1_to_2','2_to_1') and human_order!=automatic_order)
            human_mph,human_basis=travel_time_speed(gate.get('distance_feet') if gate else None,times,meta['fps'],human_frames)
            if exposure:
                human_mph,human_basis=None,None
            auto_mph,auto_basis=travel_time_speed(gate.get('distance_feet') if gate else None,times,meta['fps'],automatic_frames)
            complete=not exposure and len(current)==len(human_frames)==2 and all(valid_point(c.get('point'),meta) for c in current.values())
            if auto and complete:
                counts['automatic_two_mark_pairs']+=1
                counts['order_conflicts']+=conflict
                counts['same_order_pairs']+=not conflict
            final_speed=None
            if current and gate and gate.get('distance_feet') and all(
                    valid_frame(mark.get('frame'),meta['frames']) and valid_point(mark.get('point'),meta)
                    for mark in current.values()):
                final_speed,_,_=gate_speed.diagnose({**t,'speed_contacts':current},meta,gate)
            current_speed_source=final_speed['source'] if final_speed else None
            if len(current)==1:
                counts['single_mark_tracks']+=1
            if current_speed_source=='mixed_gate_contacts':
                counts['mixed_contact_tracks']+=1
            if auto:
                counts['automatic_pairs_all_tracks']+=1
            output=dict(site=site,video_id=jid,track_id=tid,track_category=category,
                        match_status=match_status,original_track_id=matched_id,current_speed_source=current_speed_source,
                        original_class=chosen['cls'] if chosen else None,mean_iou=chosen['mean_iou'] if chosen else None,
                        candidates=json.dumps(candidates,separators=(',',':')),
                        human_frame_1=current.get('0_crossing',{}).get('frame'),
                        human_frame_2=current.get('1_crossing',{}).get('frame'),
                        human_order=human_order,two_usable_human_marks=complete,automatic_order=automatic_order,
                        opposite_order=conflict,automatic_frame_1=automatic_frames[0] if auto else None,
                        automatic_frame_2=automatic_frames[1] if auto else None,
                        original_gate_legacy_mph=auto['median_mph'] if auto else None,
                        automatic_mph=auto_mph,automatic_time_basis=auto_basis,human_mph=human_mph,human_time_basis=human_basis,
                        automatic_diagnostic=diag.get('code'),manual_reference_provenance=exposure,
                        automatic_single_line_candidates=json.dumps(diag.get('suggested_crossings',{}),separators=(',',':')))
            tracks.append(output)
            comparisons[tid]=output
            lineage=[tid,*[x for x in t.get('merged_member_ids',[]) if x!=tid]]
            for key,mark in current.items():
                sig=signature(key,mark)
                source_ids=[x for x in lineage if sig in history[x]]
                audited=next((x for x in source_ids if history[x][sig][2] is not None),None)
                source=audited if audited is not None else (source_ids[0] if source_ids else tid)
                audit=history[source].get(sig,(None,None,None))[2]
                used.update((x,sig) for x in source_ids)
                row=ground_row(video,tid,source,key,mark,audit,boxes,times,pts_source,meta,category,'current',output)
                rows.append(row)
                counts['current_marks']+=1
                counts['usable_frame_and_point']+=row['usable_mark']
                counts['current_marks_with_pts']+=row['pts_s'] is not None
                counts['current_marks_with_box']+=row['box_x1'] is not None
                counts['current_marks_from_old_id']+=row['old_track_id']
                counts['current_mark_category:'+category]+=1
                counts['paired_lines_with_original']+=bool(auto and row['usable_mark'])
        for source,marks in history.items():
            for sig,(key,mark,audit) in marks.items():
                if (source,sig) in used:
                    continue
                t=by_current.get(source,{})
                target=source
                seen=set()
                while target not in seen and by_current.get(target,{}).get('merged_into') is not None:
                    seen.add(target)
                    target=by_current[target]['merged_into']
                if target not in final_ids and t.get('cls')!='cyclist' and by_original.get(source,{}).get('cls')!='cyclist':
                    continue
                row=ground_row(video,target if target in final_ids else None,source,key,mark,audit,box_index(t),
                               times,pts_source,meta,comparisons.get(target,{}).get('track_category','archived_or_superseded'),'history',{})
                rows.append(row)
                counts['historical_marks']+=1
                counts['historical_without_retained_id']+=target not in final_ids
                counts['historical_missing_point']+=not valid_point(mark.get('point'),meta)
    write_csv(OUT/'ground_truth.csv',rows)
    write_csv(OUT/'track_matches.csv',tracks)
    write_csv(OUT/'video_manifest.csv',videos)
    result=dict(gate=1,seed=SEED,reference_sha256=digest(EVIDENCE),sites={k:dict(v) for k,v in sorted(site_counts.items())},
                match_thresholds=dict(min_iou=MIN_IOU,min_shared_frames=MIN_SHARED,min_overlap=MIN_OVERLAP,
                                      ambiguity_margin=AMBIGUITY_MARGIN),
                outputs={name:digest(OUT/name) for name in ('ground_truth.csv','track_matches.csv','video_manifest.csv')},
                started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),
                git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                extractor_sha256=digest(Path(__file__)),gate_kernel_sha256=digest(Path(gate_speed.__file__)),
                gate_registry_sha256=digest(ROOT/'cyclescope/config/timing_gates.json'))
    (OUT/'phase0_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    with (OUT/'run_log.jsonl').open('a') as stream:
        stream.write(json.dumps(result)+'\n')


def ground_row(video,tid,source,key,mark,audit,boxes,times,pts_source,meta,category,status,comparison):
    match=CONTACT_KEY.match(key)
    frame=mark.get('frame')
    point=mark.get('point')
    invalid=invalid_marks.matches(video['id'],{tid,source},key,frame,point)
    exposure=comparison.get('manual_reference_provenance')
    valid=valid_frame(frame,meta['frames'])
    has_point=valid_point(point,meta)
    bounds=boxes.get(frame) if valid else None
    seek_index=max(0,bisect_right(times,(frame+.5)/meta['fps'])-1) if valid and times else None
    return dict(site=video['site'],video_id=video['id'],track_id=tid,marked_track_id=source,
                line_id=int(match.group(1))+1,mark_kind=match.group(2),role=status,track_category=category,
                old_track_id=tid is not None and tid!=source,frame=frame,frame_valid=valid,
                pts_s=frame_pts(frame,times) if valid else None,
                pts_source=pts_source,nominal_time_s=frame/meta['fps'] if valid else None,
                nominal_seek_index_on_pts=seek_index,nominal_seek_differs=(seek_index!=frame) if seek_index is not None else None,
                x=point[0] if has_point else None,y=point[1] if has_point else None,
                raw_point=json.dumps(point),point_valid=has_point,usable_mark=valid and has_point and match.group(2)=='crossing' and not invalid and not exposure,
                invalid_mark_id=invalid['id'] if invalid else None,
                manual_reference_provenance=exposure,
                box_x1=bounds[0] if bounds else None,box_y1=bounds[1] if bounds else None,
                box_x2=bounds[2] if bounds else None,box_y2=bounds[3] if bounds else None,
                direction=direction(boxes,frame),
                reviewer=(mark.get('reviewer') or (audit or {}).get('reviewer')),
                reviewer_provenance=(audit or {}).get('source','unknown'),
                saved_at=mark.get('saved') or (audit or {}).get('saved'),
                contact_status=('two_marks' if comparison.get('human_order') in ('1_to_2','2_to_1','tied') else 'single_mark') if status=='current' else 'historical',
                current_speed_source=comparison.get('current_speed_source'),
                human_line_order=comparison.get('human_order'),automatic_line_order=comparison.get('automatic_order'),
                opposite_order=comparison.get('opposite_order'),
                matched_original_id=comparison.get('original_track_id'),
                automatic_frame=comparison.get('automatic_frame_'+str(int(match.group(1))+1)))


if __name__=='__main__':
    extract()
