"""Read the saved evidence and export the reproducible CycleScope research audit."""
import argparse
from collections import Counter, defaultdict
import datetime
from functools import lru_cache
import json
from pathlib import Path
import re
from statistics import mean, median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cyclescope.service import camera_regions, gate_speed, library, location_results, quality

PIPELINE = ROOT / 'vision3/best/test_colonial'
sys.path.insert(0, str(PIPELINE / 'code'))
from eval_truth import CLIPS, match, read_tracks, read_truth

SOURCE = re.compile(r'(?:Standard_[A-Za-z0-9]+_\d{4}-\d{2}-\d{2}_\d{4}(?:[._p]\d+)?|MIOP\d+_\d{4}_\d{2}_\d{2}-\d{4}(?:_\d+)?)')
MODE = re.compile(r'_(uniform|detection_guided|colonial_track)_f\d+_')


def dataset_inventory(folder):
    entries, groups = [], defaultdict(Counter)
    for split in ('train', 'valid', 'test'):
        for path in sorted((folder / split / 'labels').glob('*.txt')):
            stem = path.name.split('_jpg.rf.')[0]
            mode = MODE.search(stem)
            site = stem[:mode.start()] if mode else 'unparsed'
            source = SOURCE.search(stem)
            # This is a box-size proxy in normalized image coordinates.
            boxes = [line.split() for line in path.read_text().splitlines() if line.strip()]
            classes = Counter(int(box[0]) for box in boxes)
            cyclists = [box for box in boxes if box[0] == '2']
            small = sum(float(box[3]) * float(box[4]) < .01 for box in cyclists)
            entries.append(dict(split=split, file=path.name, site=site, source_token=source.group() if source else None,
                                sample_mode=mode.group(1) if mode else None, source_frame_token=stem,
                                classes=dict(classes), small_cyclist_boxes=small))
            groups[split, site].update(label_files=1, boxes=len(boxes), cyclists=classes[2], small_cyclists=small)
    return dict(entries=entries, by_site=[dict(split=split, site=site, **counts)
                                         for (split, site), counts in sorted(groups.items())])


def active(track):
    return not (track.get('deleted') or track.get('suppressed'))


def finish_state(state):
    completion = state.get('review_completion') or {}
    return state.get('status') == 'ready' and not state.get('research_label_only') and 'cyclist' in completion.get('classes', [])


def summary(values):
    return dict(n=len(values), mean=mean(values) if values else None,
                median=median(values) if values else None,
                median_abs=median(map(abs, values)) if values else None,
                mean_abs=mean(map(abs, values)) if values else None)


def ablations():
    runs = ('exp0_base', 'exp1_sahi', 'b2_2_sahi', 'b4_combo_static5', 'b5_nospeed', 'b5_noveto')
    rows = []
    for run in runs:
        for name, clip in CLIPS.items():
            pattern = f'*.{clip["chunk"]:03d}_tracks.csv'
            paths = sorted((PIPELINE / 'counts' / run).glob(pattern))
            if len(paths) != 1:
                continue
            truth, _ = read_truth(PIPELINE / clip['truth'])
            start = datetime.datetime.fromisoformat(clip['start'])
            tracks = read_tracks(paths[0], start)
            matches, extras = match(truth, tracks)
            logs = sorted((PIPELINE / 'logs' / run).glob(f'*.{clip["chunk"]:03d}_run_log.json'))
            log = json.loads(logs[0].read_text()) if len(logs) == 1 else {}
            rows.append(dict(run=run, clip=name, source=log.get('video_path'), first=log.get('first_frame'),
                             last=log.get('last_frame'), settings=log.get('params'), extra_counted=len(extras),
                             cases=[dict(truth=person['raw'], truth_id=person['id'], status=status,
                                         matched_class=track['lab'] if track else None,
                                         detector_class=track['det'] if track else None)
                                    for person, status, track in matches]))
    return rows


def speed_record(state, final, original, gate):
    from cyclescope.service import invalid_marks
    final=invalid_marks.filtered_track(state.get('id'),final)
    old=gate_speed.estimate(original,state['meta'],gate)[0]
    if not old:
        return None
    result=gate_speed.estimate(final,state['meta'],gate)[0]
    offsets = []
    for i, h in enumerate(old['crossings']):
        contact = final.get('speed_contacts', {}).get(f'{i}_crossing')
        if contact:
            offsets.append(dict(line=i+1, automatic_frame=h['frame'], saved_frame=contact['frame'],
                                delta_frames=contact['frame']-h['frame']))
    if not offsets:
        return None
    same_order=None
    if len(offsets)==2:
        a,b=offsets
        same_order=(b['automatic_frame']-a['automatic_frame'])*(b['saved_frame']-a['saved_frame'])>0
    return dict(job=state['id'], track=final['id'], coarse=old['coarse_timing'], offsets=offsets, same_crossing_order=same_order,
                automatic_mph=old['median_mph'], corrected_gate_mph=result['median_mph'] if result else None,
                corrected_source=result['source'] if result else None)


def observed_segment_time(state, cyclists):
    """Count adjacent observed-frame intervals in which both endpoints lie in a polygon."""
    import cv2
    import numpy as np

    camera = camera_regions.apply(ROOT, state)
    regions = camera.get('regions', (camera.get('calibration') or {}).get('regions', [])) or []
    fps = state['meta']['fps']
    result = Counter()
    for region in regions:
        polygon = np.asarray(region['points'], np.float32)
        intervals = 0
        for track in cyclists:
            frames = {int(row['frame']) for row in gate_speed.observed(track)
                      if not any(str(row.get(flag,0)).lower() in ('1','true','yes') for flag in ('coasted','predicted','interpolated'))
                      and cv2.pointPolygonTest(polygon, (float(row['foot_x']), float(row['foot_y'])), False) >= 0}
            intervals += sum(frame+1 in frames for frame in frames)
        result[region['name']] = intervals/fps
    return result



def review_inventory(data):
    from cyclescope.service import invalid_marks
    site_totals, facilities, failures = defaultdict(Counter), defaultdict(Counter), Counter()
    paired, jobs = [], []
    for path in sorted(data.glob('*/state.json')):
        state=json.loads(path.read_text())
        if not finish_state(state):
            continue
        location=library.location(state)
        current=state.get('tracks', [])
        cyclists=[invalid_marks.filtered_track(state.get('id'),t) for t in current if t['cls']=='cyclist' and active(t)]
        total=Counter(videos=1, cyclist_tracks=len(cyclists))
        gate=gate_speed.config(ROOT,state)
        scored_speed={}
        if gate and gate.get('distance_feet'):
            for track in cyclists:
                speed,_,detail=gate_speed.diagnose(track,state['meta'],gate)
                if speed:
                    scored_speed[track['id']]=speed['median_mph']
                    total['gate_speed_sources:'+speed['source']]+=1
                else:
                    failures[detail['code']]+=1
        if not gate or not gate.get('distance_feet'):
            failures['no_gate_or_distance']+=len(cyclists)
        total['saved_crossing_dots']=sum(len({'0_crossing','1_crossing'} & t.get('speed_contacts',{}).keys()) for t in cyclists)
        total['saved_crossing_click_events']=sum(
            sum(entry.get('before',{}).get(key)!=value for key,value in entry.get('after',{}).items()
                if key in ('0_crossing','1_crossing'))
            for entry in state.get('speed_contact_audit',[]) if entry['track_id'] in {t['id'] for t in cyclists})
        total['active_manual_additions']=sum(t.get('source')=='manual' for t in cyclists)
        total['cyclist_merges']=sum(not merge.get('undone') and any(t['cls']=='cyclist' for t in merge['before'])
                                    for merge in state.get('track_merge_history',[]))
        try:
            quality.baseline(path.parent,state)
            original=json.loads((path.parent / state['raw_snapshot']).read_text())['tracks']
            result=quality.compare(original,current)['per_class']['cyclist']
        except (ValueError,OSError,KeyError):
            original=[]
            result=None
        membership=location_results.cyclist_segments(ROOT,state,cyclists)
        times=observed_segment_time(state,cyclists)
        for name, ids in membership.items():
            f=facilities[location,name]
            f['observed_within_seconds']+=times[name]
            f['cyclists']+=len(ids)
            f['gate_speed_n']+=sum(tid in scored_speed for tid in ids)
            f['speed_sum_mph']+=sum(scored_speed[tid] for tid in ids if tid in scored_speed)
        if result is not None:
            total.update(scored_videos=1,tp=result['tp'],fp=result['fp'],fn=result['fn'],scored_cyclists=len(cyclists))
            orig={t['id']:t for t in original if active(t)}
            edits={a['track_id'] for a in state.get('review_audit',[])
                   if any(a.get('before',{}).get(k)!=a.get('after',{}).get(k) for k in ('cls','deleted','suppressed')
                          if k in a.get('after',{}))}
            edits.update(a.get('track_id') for key in ('speed_contact_audit','speed_audit') for a in state.get(key,[]))
            overrides=state.get('speed_overrides',{})
            matched_original=set()
            unmatched_final=set()
            for final in cyclists:
                same_class=sorted(tid for tid in final.get('merged_member_ids',[final['id']])
                                  if tid in orig and orig[tid]['cls']=='cyclist')
                if same_class:
                    matched_original.add(same_class[0])
                else:
                    unmatched_final.add(final['id'])
            original_cyclists=[t for t in orig.values() if t['cls']=='cyclist']
            false_positives={t['id'] for t in original_cyclists}-matched_original
            original_membership=location_results.cyclist_segments(ROOT,state,original_cyclists)
            for name,ids in original_membership.items():
                facilities[location,name]['unmatched_original_cyclists']+=len(false_positives.intersection(ids))
            for name,ids in membership.items():
                facilities[location,name]['unmatched_reviewed_cyclists']+=len(unmatched_final.intersection(ids))
            for track in current:
                old=orig.get(track['id'])
                if not old:
                    continue
                if old['cls']=='cyclist' and track.get('deleted') and not track.get('merged_into'):
                    total['original_cyclist_tracks_removed']+=1
                if active(track) and old['cls']!=track['cls'] and 'cyclist' in (old['cls'],track['cls']):
                    total[f'relabels:{old["cls"]}->{track["cls"]}']+=1
            for track in cyclists:
                tid=track['id']
                old=orig.get(tid)
                same_identity=bool(old and track.get('merged_member_ids',[tid])==[tid])
                if same_identity and old['cls']=='cyclist' and tid not in edits and not (track.get('keys') or track.get('speed_contacts') or str(tid) in overrides):
                    total['no_recorded_substantive_edits']+=1
                if gate and gate.get('distance_feet') and same_identity and old['cls']=='cyclist' and track.get('speed_contacts'):
                    record=speed_record(state,track,old,gate)
                    if record:
                        paired.append(record)
        if state.get('count_comparison'):
            clock=state['count_comparison'].get('interval_start')
        else:
            clock=library.summary(state)['count_comparison'].get('interval_start')
        group='unknown'
        if clock:
            try:
                group='day' if 8<=datetime.datetime.fromisoformat(clock).hour<18 else 'night'
            except ValueError:
                pass
        jobs.append(dict(id=state['id'],site=location,time_band=group,**total))
        site_totals[location].update(total)
    return dict(jobs=jobs,by_site={k:dict(v) for k,v in sorted(site_totals.items())},
                speed_pairs=paired,
                speed_frame_offsets=summary([h['delta_frames'] for pair in paired for h in pair['offsets']]),
                speed_mph_differences=summary([pair['corrected_gate_mph']-pair['automatic_mph'] for pair in paired
                                             if pair['corrected_source']=='reviewed_gate_contacts' and pair['corrected_gate_mph'] is not None]),
                failures=dict(failures),facilities=[dict(site=site,segment=segment,**counts)
                                                     for (site,segment), counts in sorted(facilities.items())])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=Path,default=ROOT/'cyclescope/data/jobs')
    parser.add_argument('--dataset',type=Path,default=ROOT/'vision2.v1-six-class-corrected-v1.yolov8_extracted')
    parser.add_argument('--out', type=Path, required=True)
    args=parser.parse_args()
    designs=list(args.jobs.glob('*/research/independent/*/design.json'))
    events=[p for design in designs for p in (design.parent/'labels').glob('*.json')]
    data=dict(dataset=dataset_inventory(args.dataset),review=review_inventory(args.jobs),historical_ablations=ablations(),
              independent=dict(designs=len(designs),label_events=len(events),
                               complete_events=sum(bool(json.loads(p.read_text()).get('complete')) for p in events)))
    with args.out.open('w') as stream:
        json.dump(data,stream,indent=2)
        stream.write('\n')


if __name__=='__main__':
    main()
