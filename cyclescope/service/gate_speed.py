"""Exploratory gate timing; distances are assumed, never surveyed geometry."""
import json

SPEED_CLASSES=frozenset(("cyclist","car","truck","bus","motorcycle","vehicle","other_vehicle"))
import math
from . import team_paths
from pathlib import Path


def observed(track):
    if track['source']=='manual':
        return [dict(frame=int(f)+1,foot_x=(b[0]+b[2])/2,foot_y=b[3],coasted=0,
                     box_w=b[2]-b[0],box_h=b[3]-b[1],point_source='manual_keyframe')
                for f,b in track.get('keys',{}).items()]
    return track.get('observations',[])


def speed_positions(track, fps):
    if track['source'] not in ('manual', 'merged') or not track.get('keys'):
        return observed(track)
    from .repository import boxes_from_keys

    boxes = track.get('boxes') or boxes_from_keys(track['keys'], fps)
    corrected_frames = set(map(int, track['keys'])) | set(track.get('manual_display_frames', []))
    rows = {} if track['source'] == 'manual' else {int(row['frame']): row for row in observed(track)}
    for frame, left, top, right, bottom in boxes:
        if track['source'] == 'manual' or frame in corrected_frames:
            rows[frame + 1] = dict(frame=frame + 1, foot_x=(left + right) / 2, foot_y=bottom,
                                   point_source='manual_keyframe' if str(frame) in track['keys'] else 'manual_display')
    return list(rows.values())


def confirmed_distance(gate):
    if not gate:return gate
    evidence=gate.get('provenance',{});distance=gate.get('distance_feet')
    if distance and (evidence.get('workbook',{}).get('feet')==distance or 'workbook' in evidence.get('distance_note','').lower()):
        return {**gate,'distance_basis':'owner_confirmed_excel_zone_equals_yellow_lines',
                'distance_confirmation':'Owner confirmed Excel zone distance matches the visible yellow-line separation.',
                'assumption':f'Excel distance {distance:g} ft matches the visible yellow lines, confirmed by owner. Reusing lines assumes an unchanged camera view; extended/detour path distances remain separate.'}
    return gate


def config(root,state):
    meta=state.get('meta') or {};saved=state.get('timing_gate')
    if saved and [meta.get('width'),meta.get('height')]==saved.get('image_size'):return confirmed_distance(saved)
    path=team_paths.config(Path(root),'timing_gates.json')
    if not path.exists():return None
    source=state.get('remote_source',{}).get('path','')
    for gate in json.loads(path.read_text()):
        matches=gate.get('source_directory') and '/'+gate['source_directory'].strip('/')+'/' in source
        if not matches and state.get('camera_view_id')!=gate['id']:continue
        if [meta.get('width'),meta.get('height')]!=gate['image_size']:continue
        return confirmed_distance(gate)
    return None


def pairs(gate):
    if not gate:
        return []
    primary={key:value for key,value in gate.items() if key!='additional_pairs'}
    output=[primary]
    for index,pair in enumerate(gate.get('additional_pairs',[]),1):
        provenance={**primary.get('provenance',{}),'distance_note':pair.get('distance_note','')}
        provenance.pop('workbook',None)
        secondary={key:value for key,value in primary.items()
                   if key not in ('distance_basis','distance_confirmation')}
        output.append(confirmed_distance({**secondary,'id':pair['id'],'pair_id':pair['id'],
            'line_offset':2*index,'lines':pair['lines'],'distance_feet':pair['distance_feet'],
            'provenance':provenance,'assumption':'Speed uses the saved distance for this timing pair.'}))
    return output


def pair_track(track,gate):
    if not gate.get('pair_id'):
        return track
    return {**track,'speed_contacts':track.get('timing_pair_contacts',{}).get(gate['pair_id'],{})}


def line_position(point,line):
    p,q=line;u=(q[0]-p[0],q[1]-p[1]);length=u[0]**2+u[1]**2
    return ((point[0]-p[0])*u[0]+(point[1]-p[1])*u[1])/length if length else float('nan')


def timing_line_at_point(point,gate):
    """Resolve a click to a unique nearby solid timing segment."""
    candidates=[]
    for pair in pairs(gate):
        for slot,line in enumerate(pair['lines']):
            along=line_position(point,line)
            if not math.isfinite(along):
                continue
            along=max(0,min(1,along))
            a,b=line
            nearest=[a[i]+along*(b[i]-a[i]) for i in (0,1)]
            candidates.append((math.dist(point,nearest),pair,slot))
    candidates.sort(key=lambda item:item[0])
    if not candidates or candidates[0][0]>28:
        return None
    if len(candidates)>1 and candidates[1][0]-candidates[0][0]<6:
        return None
    _,pair,slot=candidates[0]
    return pair,slot


def crossing(a,b,line,extend=False):
    """Intersect motion with a segment, or its extended straight image line."""
    p,q=line;u=(q[0]-p[0],q[1]-p[1])
    side=lambda v:u[0]*(v[1]-p[1])-u[1]*(v[0]-p[0])
    sa,sb=side(a),side(b)
    if sa*sb>0 or sa==sb:return None
    t=sa/(sa-sb);hit=(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))
    v=line_position(hit,line)
    return t if 0<=t<=1 and (extend or 0<=v<=1) else None


def outside_corridor(rows,start,end,gate):
    import cv2
    import numpy as np
    hull=cv2.convexHull(np.asarray([p for line in gate['lines']for p in line],np.float32))
    return any(cv2.pointPolygonTest(hull,(float(r['foot_x']),float(r['foot_y'])),True)<-3
               for r in rows if start<int(r['frame'])-1<end)


def measured(hits,meta,gate,rows,source):
    fps=float(meta['fps']);delta=abs(hits[1]['time_s']-hits[0]['time_s'])
    if delta<=1/fps:return None,'Crossings are less than one frame apart. Check the line placement and reselect the crossing frames.'
    extended=any(not h['on_marked_segment']for h in hits)
    detour=outside_corridor(rows,min(h['frame']for h in hits),max(h['frame']for h in hits),gate)
    equivalent=extended or detour
    first,last=sorted(hits,key=lambda h:h['time_s'])
    min_dt=(last['bracket'][0]-first['bracket'][1])/fps
    max_dt=(last['bracket'][1]-first['bracket'][0])/fps
    widths=[(h['bracket'][1]-h['bracket'][0])/fps for h in hits]
    coarse=any(h.get('quality')=='coarse' for h in hits)
    single_frame=all(h.get('quality')=='single_crossing_frame'for h in hits)
    if coarse and (max(widths)>1 or min_dt<=0 or sum(widths)/delta>.5):
        return None,'The crossing gap is too long or its timing brackets overlap/are too wide for a bounded coarse estimate.'
    return dict(median_mph=gate['distance_feet']/delta*3600/5280,samples=None,source=source,
        status='equivalent_rate_unverified_route' if equivalent else 'exploratory_assumed_distance',delta_s=delta,
        crossings=hits,gate_id=gate['id'],distance_feet=gate['distance_feet'],distance_basis=gate.get('distance_basis','supplied_gate_distance'),coarse_timing=coarse,
        maximum_crossing_gap_s=max(widths),timing_assumption='Selected crossing frames with +/- one frame selection allowance at each line; not verified before/after brackets' if single_frame else 'Linear interpolation between observed bracketing positions; timing-only bounds exclude distance and contact-position error',
        coarse_policy={'max_gap_s':1,'max_combined_bracket_fraction':.5} if coarse else None,
        timing_bound_mph=[gate['distance_feet']/max_dt*3600/5280,gate['distance_feet']/min_dt*3600/5280] if min_dt>0 else None,
        reference_point='mixed_reviewed_and_box_contact' if source=='mixed_gate_contacts' else 'human_front_tire_ground_contact' if single_frame else 'human_clicked_contact' if source=='reviewed_gate_contacts' else 'bounding_box_bottom_center',
        annotation_method='two_crossing_frames' if single_frame else 'bracketed_crossings',
        primary_eligible=False,extended_lines_used=extended,route_outside_marked_corridor=detour,equivalent_rate=equivalent,
        assumption=gate['assumption'],provenance=gate['provenance']),(
        'Crossing is outside the marked segments or the observed route leaves their corridor. Displayed mph is the assumed zone distance divided by elapsed time; actual detour speed needs the traveled ground distance.' if equivalent else
        'Average crossing speed using saved zone distance; includes any waiting between lines. Not instantaneous speed.')


def human_hits(track,meta,gate):
    contacts=track.get('speed_contacts',{})
    hits={}
    for i,line in enumerate(gate['lines']):
        contact=contacts.get(f'{i}_crossing')
        if contact:
            frame=contact['frame']
            hits[i]=dict(frame=frame,bracket=[max(0,frame-1),frame+1],time_s=frame/float(meta['fps']),
                         on_marked_segment=0<=line_position(contact['point'],line)<=1,quality='single_crossing_frame')
    return hits


def jump_targets(hits,gaps=None,human=False):
    targets=[]
    for i,group in enumerate(hits):
        if group:
            hit=group[0]
            label='your saved contact' if human else 'candidate box crossing'
            if hit.get('quality')=='single_crossing_frame':
                targets.append(dict(line=i+1,frame=hit['frame'],side='crossing',kind='human_contact',label=f'Line {i+1} · your saved crossing · frame {hit["frame"]}'))
                continue
            for side,frame in zip(('before','after'),hit['bracket']):
                targets.append(dict(line=i+1,frame=frame,side=side,kind='human_contact' if human else 'automatic_candidate',
                    label=f'Line {i+1} · {label} · {side} · frame {frame}'))
        elif gaps and gaps[i]:
            for side,frame in zip(('before gap','after gap'),gaps[i][0]):
                targets.append(dict(line=i+1,frame=frame,side=side,kind='detection_gap',
                    label=f'Line {i+1} · {side} · frame {frame}'))
    return targets


def diagnose(track,meta,gate):
    fps=float(meta['fps']);hits=[[],[]];gaps=[[],[]];gap_hits=[[],[]]
    manual_path=track['source'] in ('manual','merged') and bool(track.get('keys'))
    raw=speed_positions(track,fps);rows=sorted((r for r in raw if not int(r.get('coasted',0))),key=lambda r:int(r['frame']))
    detail=dict(code='missing_crossings',action='Mark two crossing frames: one at each line, using the front tire ground contact.',
                observed_positions=len(rows),predicted_positions=len(raw)-len(rows),crossings=[0,0],jump_frames=[],jump_targets=[])
    human=human_hits(track,meta,gate)
    if len(human)==2:
        speed,status=measured([human[0],human[1]],meta,gate,rows,'reviewed_gate_contacts')
        detail.update(code='human_contacts' if speed else 'timing_too_short',reason=status,crossings=[1,1],
                      jump_frames=[h['frame'] for h in human.values()],
                      jump_targets=jump_targets([[human[0]],[human[1]]],human=True))
        return speed,status,detail
    for a,b in zip(rows,rows[1:]):
        fa,fb=int(a['frame']),int(b['frame'])
        pa,pb=(float(a['foot_x']),float(a['foot_y'])),(float(b['foot_x']),float(b['foot_y']))
        if not all(math.isfinite(x)for x in (*pa,*pb)):continue
        for i,line in enumerate(gate['lines']):
            fraction=crossing(pa,pb,line,extend=True)
            if fraction is None:continue
            frame=fa-1+fraction*(fb-fa);point=[x+fraction*(y-x)for x,y in zip(pa,pb)]
            if fb-fa!=1:
                gaps[i].append([fa-1,fb-1]);gap_hits[i].append(dict(frame=frame,point=point,bracket=[fa-1,fb-1],time_s=frame/fps,on_marked_segment=0<=line_position(point,line)<=1,quality='coarse'));continue
            if not hits[i] or abs(frame-hits[i][-1]['frame'])>1e-6:
                hits[i].append(dict(frame=frame,point=point,bracket=[fa-1,fb-1],time_s=frame/fps,on_marked_segment=0<=line_position(point,line)<=1))
    detail.update(crossings=[len(h)for h in hits],gap_brackets=gaps,jump_targets=jump_targets(hits,gaps),jump_frames=[h[0]['bracket'][0]for h in hits if h]+[g[0][0]for g in gaps if g])
    coarse_rejection=None
    combined=[h+g for h,g in zip(hits,gap_hits)]
    detail['suggested_crossings']={
        f'{i}_crossing': dict(frame=math.ceil(candidates[0]['frame']),point=candidates[0]['point'],
                              **({'coarse': True} if candidates[0].get('quality')=='coarse' else {}))
        for i,candidates in enumerate(combined) if len(candidates)==1
    }
    selected=[[human[i]] if i in human else candidates for i,candidates in enumerate(combined)]
    if all(len(group)==1 for group in selected):
        pair=[group[0] for group in selected]
        coarse=any(hit.get('quality')=='coarse' for hit in pair)
        source=('mixed_gate_contacts' if human else 'automatic_gate_coarse' if coarse else
                'manual_path_gate' if manual_path else 'automatic_gate')
        speed,status=measured(pair,meta,gate,rows,source)
        if speed:
            if coarse:
                low,high=speed['timing_bound_mph']
                status=f'Coarse estimate: a crossing is bracketed across up to {speed["maximum_crossing_gap_s"]:.2f} s of missing observations. Timing-only range {low:.1f}–{high:.1f} mph; uses the saved zone distance and linear motion across the gap. '+status
            elif human:
                status='Estimated from your corrected crossing and the remaining automatic crossing. '+status
            elif manual_path:
                status='Estimated from the displayed boxes; review either crossing to refine timing. '+status
            detail.update(code='coarse_gate' if coarse else source,reason=status)
            return speed,status,detail
        if not coarse:
            detail.update(code='timing_too_short',reason=status)
            return None,status,detail
        coarse_rejection=status
    if human:
        reason=coarse_rejection or 'Review the remaining line to resolve its missing or ambiguous crossing.'
        detail.update(code='missing_crossings',reason=reason,action=reason)
        return None,reason,detail
    if len(rows)<2:
        detail['code']='insufficient_observations'
        reason=(f'Only {len(rows)} position(s) available. Add a correction box or track forward to cover both lines.' if track['source']=='manual' else
                f'Only {len(rows)} observed position(s); {len(raw)-len(rows)} predicted/coasted positions are excluded.')
    elif any(len(h)>1 for h in combined):
        detail['code']='multiple_crossings'
        reason=f'Multiple line crossings: found {len(combined[0])} crossings of line 1 and {len(combined[1])} of line 2. A pause, reversal or box jitter makes the intended passage ambiguous.'
    elif any(len(h)==0 for h in hits):
        missing=[i for i,h in enumerate(hits)if not h];gap=next(((i,gaps[i][0])for i in missing if gaps[i]),None)
        if gap:
            i,(a,b)=gap;detail['code']='detection_gap'
            reason=f'Line {i+1} falls between frames {a} and {b}, with missing observed frames in between. The displayed box may be predicted or interpolated.'
            if coarse_rejection:reason+=' '+coarse_rejection
        else:
            detail['code']='missing_line_crossing'
            names=' and '.join(str(i+1)for i in missing)
            reason=f'No observed crossing of line {names} in this ID’s frames {int(rows[0]["frame"])-1}–{int(rows[-1]["frame"])-1}. Check for a split ID or a rider who never crossed both lines.'
            detail['action']='Merge IDs only if they are the same rider. If the rider visibly crosses both lines, mark two crossing frames. If not, gate speed cannot be measured for this passage.'
    else:
        speed,reason=measured([h[0]for h in hits],meta,gate,rows,'automatic_gate')
        detail.update(code='automatic_gate' if speed else 'timing_too_short',reason=reason)
        return speed,reason,detail
    detail['reason']=reason
    if not detail['jump_frames'] and rows:
        frame=int(rows[0]['frame'])-1;detail['jump_frames']=[frame]
        detail['jump_targets']=[dict(frame=frame,kind='track_start',label=f'Track start · frame {frame}')]
    return None,reason,detail


def estimate(track,meta,gate):
    speed,status,_=diagnose(track,meta,gate);return speed,status


def apply(root,state,out):
    from . import invalid_marks
    gate=config(root,state);out['speed_diagnostics']={}
    out['gate_speed_status']='Saved timing lines unavailable for this camera view' if gate is None else gate['assumption']
    for track in state['tracks']:
        if track.get('deleted') or track.get('suppressed'):continue
        tid=str(track['id'])
        if track['cls'] not in SPEED_CLASSES:
            out['speed_status'].setdefault(tid,'Speed measurements are available only for cyclists and vehicles.');continue
        if gate is None:
            reason='No timing lines match this camera view and image size.';action='Open Timing lines and mark both lines, or choose the matching saved camera view.';code='missing_gate'
        elif not any(pair.get('distance_feet') for pair in pairs(gate)):
            reason='Both timing lines are saved, but their separation is unknown.';action='Enter the matching workbook zone distance in Timing lines; do not guess a new distance.';code='missing_distance'
        else:
            speed,status,detail=None,'',{}
            candidates=[]
            for index,pair in enumerate(pairs(gate)):
                if not pair.get('distance_feet'):
                    continue
                filtered=invalid_marks.filtered_track(state.get('id'),pair_track(track,pair))
                marks=filtered.get('speed_contacts',{})
                complete=bool(marks.get('0_crossing') and marks.get('1_crossing'))
                candidates.append((complete,index,pair,filtered))
            # Try complete manual pairs first, preserving camera order within each group.
            for _,index,pair,filtered in sorted(candidates,key=lambda item: not item[0]):
                value,note,diagnostic=diagnose(filtered,state['meta'],pair)
                if not status:
                    status,detail=note,diagnostic
                if value:
                    speed,status,detail=value,note,diagnostic
                    if index:
                        speed['timing_pair_id']=pair['pair_id']
                        status=f"Lines {2*index+1}–{2*index+2}: {status}"
                        detail={**detail,'reason':status,'suggested_crossings':{}}
                    break
            out['speed_diagnostics'][tid]=detail;out['speed_status'][tid]=status
            if speed:out['speeds'][tid]=speed
            continue
        out['speed_status'][tid]=reason
        out['speed_diagnostics'][tid]=dict(code=code,reason=reason,action=action,jump_frames=[])
