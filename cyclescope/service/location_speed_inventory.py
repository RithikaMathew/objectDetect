"""Operational speed coverage across the reviewed cyclists in the location summary."""
import json
from pathlib import Path
from statistics import mean

from . import atomic_speed, blind_speed_review, gate_speed, guided_recovery, invalid_marks, speed_method_jobs, speed_method_results, speed_methods

from .speed_registry import ATOMIC, REGISTRY

METHODS = tuple((key, REGISTRY[key]['name']) for key in ('current','manual',*ATOMIC))
MATCHED = ATOMIC

def collect(root,data,rows,included_ids,segment,states=None):
    included=set(included_ids)
    riders=[]
    for row in rows:
        if row['id'] in included and row['counts']['cyclist']:
            folder=Path(data)/row['id']
            state=states[row['id']] if states is not None else json.loads((folder/'state.json').read_text())
            riders.extend(riders_for_video(root,folder,row,segment,state))
    return summarize(riders)


def riders_for_video(root,folder,row,segment,state):
    references={(r['video'],r['track']) for r in speed_method_results.development_pairs()}
    riders=[]
    camera_gate=gate_speed.config(root,state)
    split=speed_methods.partition(state['id'])
    segment_ids=set(row['segments'].get(segment,[])) if segment else None
    measurements={m['track_id']:m for m in row['speeds'].get('measurements',[])}
    current_missing=row['speeds'].get('missing_details',{})
    for track in state.get('tracks',[]):
        tid=track['id']
        if track['cls']!='cyclist' or track.get('deleted') or track.get('suppressed') or (
            segment_ids is not None and tid not in segment_ids
        ):
            continue
        gate=camera_gate
        if gate and gate.get('additional_pairs'):
            gate,track,_=speed_methods.manual_timing_pair(state,track,gate,folder)
        status,live=speed_method_jobs.inspect(folder,state,track,gate)
        comparison=atomic_speed.comparison(state,track,gate,folder,live)
        estimates={m['id']:m for m in comparison['methods']}
        recovery=guided_recovery.review(folder,state,track,gate,comparison)
        current=measurements.get(tid)
        values={'current':current['mph']} if current else {}
        missing={}
        recovered_methods=[]
        assisted_methods=[]
        anchored_lines={method:{p['slot'] for p in estimate['crossings']} for method,estimate in estimates.items()}
        if not current:
            missing['current']=current_missing.get(str(tid),'No usable current speed.')
        contacts=invalid_marks.contacts(state['id'],track)
        manual_count=sum(key in contacts for key in ('0_crossing','1_crossing'))
        if not current and manual_count==1:
            present=next(slot for slot in (0,1) if f'{slot}_crossing' in contacts)
            frame=contacts[f'{present}_crossing']['frame']
            missing['current']=f'Line {present+1} is marked at frame {frame}. Review Line {2-present} for the remaining crossing.'
        exposure=invalid_marks.reference_exposure(state['id'],track)
        for method,_ in METHODS:
            if method in ('current','reviewed_override'):
                continue
            estimate=estimates.get(method)
            variants=recovery.get(method,{})
            automatic=variants.get('automatic',{})
            assisted=variants.get('assisted',{})
            anchored_lines.setdefault(method,set()).update(p['slot'] for p in automatic.get('crossings',[]))
            if assisted.get('mph') is not None and automatic.get('mph') is None:
                assisted_methods.append(method)
            if estimate and estimate['mph'] is not None:
                values[method]=estimate['mph']
            elif automatic.get('mph') is not None:
                values[method]=automatic['mph']
                recovered_methods.append(method)
            elif method=='manual' and manual_count<2:
                missing[method]=f'{manual_count}/2 manual crossing marks saved.'
            elif method not in ('manual','original_box','track_based') and status['status'] in ('available','running') and (
                    not estimate or len(estimate['crossings'])<2
                ):
                missing[method]='Live result pending. Open Speed for this rider to load it.'
            elif estimate:
                missing[method]=estimate['reason'] or 'This method has no usable two-crossing speed.'
            else:
                missing[method]=status.get('reason') or 'No saved speed estimate for this method.'
        is_reference=(row['id'],tid) in references and not exposure
        reference_reason=None
        if not is_reference:
            if exposure:
                reference_reason=exposure.capitalize()+'. Ask a reviewer who has not seen the existing estimates or marks to annotate both lines.'
            elif split=='test':
                reference_reason='Reserved holdout video. Keep this rider outside the expanded development benchmark unless the holdout protocol is separately changed.'
            elif manual_count==0:
                reference_reason='No manual marks. Have an unexposed reviewer mark the front-tire contact on both lines.'
            elif manual_count==1:
                present=next(slot for slot in (0,1) if f'{slot}_crossing' in contacts)
                frame=contacts[f'{present}_crossing']['frame']
                reference_reason=f'Only Line {present+1} is marked (frame {frame}). Locate Line {2-present}; for an independent reference, have an unexposed reviewer mark both lines.'
            elif 'manual' not in values:
                reference_reason='Two marks are saved but do not yield a usable speed. Check the two physical lines, frame separation and gate distance, then have an unexposed reviewer mark both lines.'
            else:
                reference_reason='Two manual marks exist outside the frozen reference set. Collect a fresh pair from an unexposed reviewer to document independence.'
        missing_crossings=[REGISTRY[method]['name'] for method in ATOMIC
                           if method not in values and len(anchored_lines.get(method,()))==1]
        crossing_details=[]
        if missing_crossings:
            for method,name in METHODS:
                if method in ('current','manual') or method not in missing:
                    continue
                estimate=estimates.get(method)
                marks=anchored_lines.get(method,set())
                reason=missing[method]
                if estimate and status['status'] not in ('available','running'):
                    notes=[f"Line {slot+1}: {detail}" for slot,detail in estimate['line_notes'].items()
                           if slot not in marks]
                    if notes:
                        reason=' · '.join(notes)
                crossing_details.append(dict(name=name,count=len(marks),reason=reason))
        # Match by physical line within the selected timing pair, including partial marks.
        manual_frames={p['line']:p['frame'] for p in estimates.get('manual',{}).get('crossings',[])}
        frame_errors={}
        for method in ATOMIC:
            points=list(estimates.get(method,{}).get('crossings',[]))
            if method in recovered_methods:
                points.extend(recovery[method]['automatic']['crossings'])
            frame_errors[method]=[abs(p['frame']-manual_frames[p['line']])
                                  for p in points if p['line'] in manual_frames]
        diagnostics={}
        for method in ATOMIC:
            estimate=estimates.get(method,{})
            points=estimate.get('crossings',[])
            if method in recovered_methods:
                points=points+recovery[method]['automatic']['crossings']
            absent=method not in values
            flags=estimate.get('reason') or ''
            if method in recovered_methods:
                flags='Automatic recovery supplied a missing crossing.'
            if not absent and not flags and estimate.get('confidence')!='low':
                continue
            if absent and len(track.get('boxes',[]))<2 and len(track.get('keys',{}))<2:
                action='Check identity and add keyframes to this cyclist at distinct visible positions.'
            elif absent and status['status'] in ('available','running','queued','failed') and method not in ('original_box','track_based'):
                action={'available':'Calculation available. Open Speed to calculate before annotating.',
                        'failed':('HiPerGator refused the connection. Reconnect and retry video access.' if 'Connection refused' in str(status.get('reason')) else 'Calculation failed. Check video access and retry in Speed.'),
                        'queued':'Await queued calculation.', 'running':'Calculation running. Wait for completion.'}[status['status']]
            elif absent and status['status']=='unavailable' and status.get('reason'):
                action=status['reason']
            elif any(p.get('stagnant_boxes') or p.get('origin')=='extrapolated' for p in points):
                action='Check the last visible wheel positions near the boundary. Correct stalled or clipped boxes.'
            elif absent:
                action='Check the missing line and trajectory support in Speed. Verify the timing pair before editing.'
            else:
                action='Compare the listed frames with front-tire contact. Correct the track only if it drifts.'
            details=[{k:p[k] for k in ('line','frame','origin','confidence','basis','stagnant_boxes') if k in p} for p in points]
            for point in details:
                point['line']+=(gate or {}).get('line_offset',0)
            diagnostics[method]=dict(reason=(missing.get(method) or flags) if absent else flags or 'Low trajectory support',
                action=action,confidence=estimate.get('confidence'),assistance=estimate.get('assistance'),
                crossings=details,
                notes=estimate.get('line_notes',{}))
        riders.append(dict(diagnostics=diagnostics,manual_frames=len(manual_frames),frame_errors=frame_errors,video_id=row['id'],video_name=row['name'],track_id=tid,
            speeds=values,missing=missing,recovered_methods=recovered_methods,assisted_methods=assisted_methods,reference=is_reference,reference_reason=reference_reason,
            manual_mark_count=manual_count,
            current_source=current['source'] if current else None,
            queue_decision=state.get('speed_queue_decisions',{}).get(str(tid)),
            missing_crossing=missing_crossings,crossing_details=crossing_details,
            unreliable=[m['name'] for m in estimates.values() if m['id']!='manual' and m['mph'] is not None and m['reason']],
            blind_available=blind_speed_review.available(state,gate),
            blind_saved=len(blind_speed_review.saved(folder,tid)),live_status=status['status'],split=split))
    return riders


def summarize(riders):
    means=[]
    for key,label in METHODS:
        values=[r['speeds'][key] for r in riders if key in r['speeds']]
        means.append(dict(id=key,name=label,n=len(values),mean_mph=mean(values) if values else None))
    matched=[r for r in riders if all(method in r['speeds'] for method in MATCHED)]
    names=dict(METHODS)
    paired=[dict(id=key,name=names[key],mean_mph=mean(r['speeds'][key] for r in matched))
            for key in MATCHED] if matched else []
    return dict(cyclists=len(riders),development_cyclists=sum(r['split']!='test' for r in riders),reference_riders=sum(r['reference'] for r in riders),
        blind_saved=sum(bool(r['blind_saved']) for r in riders),methods=means,riders=riders,
        common_automatic=dict(n=len(matched),methods=paired))
