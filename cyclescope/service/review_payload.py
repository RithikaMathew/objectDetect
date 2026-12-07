"""Small UI projection. Never changes saved evidence or scientific calculations."""
OBSERVATION_FIELDS=('frame','foot_x','foot_y','coasted','predicted','interpolated','point_source')


def columns(rows, allowed=None):
    if not rows:return rows
    keys=list(dict.fromkeys(k for row in rows for k in row if allowed is None or k in allowed))
    return {'_columns':keys,'_rows':[[row.get(k) for k in keys] for row in rows]}


def path_payload(path):
    if not isinstance(path,dict):return path
    return {**path,**({'points':columns(path['points'])} if path.get('points') else {})}


GEOMETRY_FIELDS=('boxes','observations','tracking_boxes','manual_display_frames','assisted_path','display_gap_proposal')


def payload(state,gate,geometry_classes=('cyclist','person'),rider_id=None):
    from . import invalid_marks, speed_methods, speed_warnings
    # Audit histories and original observation attributes remain on disk/exports.
    result={k:v for k,v in state.items() if not k.endswith('_audit') and k not in ('tracks','analysis')}
    result['invalid_mark_review_pending']=bool(invalid_marks.unresolved(state))
    result['speed_manual_first']=speed_methods.manual_first(state)
    if result['invalid_mark_review_pending']:
        result['review_completion']=None
    result['track_merge_history']=[{k:v for k,v in entry.items() if k!='before'} for entry in state.get('track_merge_history',[])]
    result['tracks']=[]
    for track in state.get('tracks',[]):
        item={**invalid_marks.filtered_track(state.get('id'),track)}
        warnings=speed_warnings.for_track(state,item,gate)
        if warnings:item['speed_review_warnings']=warnings
        if track.get('cls') not in geometry_classes or (rider_id is not None and track['id']!=rider_id):
            item={k:v for k,v in item.items() if k not in GEOMETRY_FIELDS}
            item.update(boxes=track.get('boxes',[])[:1],geometry_loaded=False)
        else:item['geometry_loaded']=True
        if 'observations' in item:item['observations']=columns(item['observations'],OBSERVATION_FIELDS)
        if 'assisted_path' in item:item['assisted_path']=path_payload(item['assisted_path'])
        result['tracks'].append(item)
    saved=state.get('analysis') or {}
    from . import repository
    selected=[t for t in state.get('tracks',[]) if t.get('cls') in geometry_classes or (t.get('source') in ('manual','merged') and t.get('keys'))]
    if rider_id is not None:
        selected=[t for t in selected if t['id']==rider_id]
    partial=repository.analyze({**state,'tracks':selected},include_interactions=False) if selected and state.get('meta') else {}
    refreshed={}
    ids={str(t['id']) for t in selected}
    for name in ('speeds','computed_speeds','trajectory_speeds','speed_status','speed_diagnostics','facilities','model_evidence'):
        values={k:v for k,v in saved.get(name,{}).items() if str(k) not in ids and rider_id is None}
        values.update(partial.get(name,{}));refreshed[name]=values
    saved={**saved,**refreshed}
    # These are saved values, not newly recomputed interaction results.
    analysis={k:v for k,v in saved.items() if k not in ('events','estimated_interactions','assisted_paths','speed_diagnostics')}
    analysis.setdefault('counts',{});analysis.setdefault('speeds',{});analysis.setdefault('facilities',{})
    analysis['speed_diagnostics']={key:{k:v for k,v in value.items() if k in ('reason','action','status','suggested_crossings')} for key,value in saved.get('speed_diagnostics',{}).items()}
    loaded_ids={str(t['id']) for t in result['tracks'] if t['geometry_loaded']}
    analysis['assisted_paths']={key:path_payload(value) for key,value in saved.get('assisted_paths',{}).items() if str(key) in loaded_ids}
    analysis['events']=[];analysis['interactions_pending']=True
    analysis['pixel_interactions']={**saved.get('pixel_interactions',{}),'status':'not_performed','reason':'Open Interactions to refresh pair calculations.'}
    result.update(analysis=speed_methods.mask_automatic(state,analysis),timing_gate=gate,review_payload_version=1)
    return result
