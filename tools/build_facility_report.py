"""New evidence workbook: human facility matches, diagnostics, mapping and continuity.

No inferred labels, scale correction, detector inference, or changes to input runs.
"""
import argparse
from collections import defaultdict
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid
import numpy as np
from scipy.stats import spearmanr, t
from cyclescope.service import study
from pipeline.scale_validation.phase_a import write_csv
from pipeline.scale_validation.workbook import build

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'vision3/best/test_colonial/exp_results/scale_validation/20261118T025816Z_ed4845da'


def normalized(value):
    s=''.join(c for c in value.lower() if c.isalnum())
    return {'bikelane':'bike_lane','bl':'bike_lane','sidewalk':'sidewalk','sw':'sidewalk',
            'travellane':'road','road':'road','path':'path'}.get(s,s)


def clusters(rows):
    groups=defaultdict(list)
    for r in rows: groups[(r['clip_key'],r.get('stream','observations'))].append(r)
    for (key,stream),group in groups.items():
        ordered=sorted(group,key=lambda r:datetime.fromisoformat(r['window_start']))
        end=None; index=0
        for r in ordered:
            start=datetime.fromisoformat(r['window_start']); stop=datetime.fromisoformat(r['window_end'])
            if end is None or start>end: index+=1
            end=max(end,stop) if end is not None and start<=end else stop
            r['rider_cluster_id']=f'{key}__{stream}_cluster{index:02d}'
            r['duration_s']=(stop-start).total_seconds()
    return rows


def reference_stats(ref):
    v=np.array([float(r['source_mph']) for r in ref]); n=len(v)
    mean=float(v.mean()); sd=float(v.std(ddof=1)) if n>1 else None
    return dict(reference_N=n,reference_mean_mph=mean,reference_SD_mph=sd,
                reference_min_mph=float(v.min()),reference_max_mph=float(v.max()),
                reference_prediction_upper_95_mph=float(mean+float(t.ppf(.975,n-1))*sd*np.sqrt(1+1/n)) if n>1 else None)


def surprise(ours,ref,iterations,seed):
    """Secondary IID two-sided permutation; clustered uncertainty is separate."""
    x=np.array(ours,float); y=np.array(ref,float); values=np.r_[x,y]; rng=np.random.default_rng(seed)
    observed=abs(float(x.mean()-y.mean())); exceed=0; done=0
    # Exchangeable rows assumption is explicit; no population p-value is inferred
    # from the reference-only bootstrap's zero-exceedance count.
    while done<iterations:
        size=min(1000,iterations-done)
        shuffled=rng.permuted(np.tile(values,(size,1)),axis=1)
        stats=np.abs(shuffled[:,:len(x)].mean(axis=1)-shuffled[:,len(x):].mean(axis=1))
        exceed+=int((stats>=observed-1e-12).sum()); done+=size
    draws=rng.choice(y,size=(iterations,len(x)),replace=True).mean(axis=1)
    return dict(permutation_p_two_sided=(exceed+1)/(iterations+1),permutations=iterations,
                seed=seed,monte_carlo_resolution=1/(iterations+1),
                reference_bootstrap_means_at_least_our_mean=int((draws>=x.mean()).sum()),
                reference_bootstrap_draws=iterations,
                bootstrap_note='Secondary exceedance count only, not a population p-value; resamples cannot exceed the observed maximum.',
                assumptions='IID comparable riders required for permutation; overlapping rider clusters violate IID. Secondary diagnostic, not a scale test.')


def grouped_interval(rows,ref,seed,iterations=2000):
    rng=np.random.default_rng(seed); videos=defaultdict(lambda:defaultdict(list))
    for r in rows: videos[r['clip_key']][r['rider_cluster_id']].append(r['speed_mph'])
    if len({r['rider_cluster_id'] for r in rows})<2:
        return dict(our_ci_status='unavailable_single_rider_cluster')
    keys=list(videos); draws=[]
    for _ in range(iterations):
        values=[]
        for key in rng.choice(keys,len(keys),replace=True):
            groups=videos[key]; names=list(groups)
            for name in rng.choice(names,len(names),replace=True):values.extend(groups[name])
        draws.append(np.mean(values))
    refs=rng.choice(ref,size=(iterations,len(ref)),replace=True).mean(axis=1)
    return dict(our_ci_status='conditional_few_video_and_rider_clusters',
        our_ci_low_mph=float(np.quantile(draws,.025)),our_ci_high_mph=float(np.quantile(draws,.975)),
        reference_ci_low_mph=float(np.quantile(refs,.025)),reference_ci_high_mph=float(np.quantile(refs,.975)),
        conditional_difference_low_mph=float(np.quantile(np.array(draws)-refs,.025)),
        conditional_difference_high_mph=float(np.quantile(np.array(draws)-refs,.975)))


def run(source=SOURCE, session='primary', iterations=20000, seed=20261118, long_s=30, near_zero_mph=1):
    source=Path(source); data=copy.deepcopy(json.loads((source/'data.json').read_text()))
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    out=source.parent/stamp; out.mkdir()
    folder,audit=study.audit(ROOT)
    label_events=study.events(folder/'labels'/study.identifier(session)); latest_labels={r['encounter_id']:r for r in label_events}
    labels={key:value for key,value in latest_labels.items() if value.get('record_status','complete')=='complete'}
    selected=clusters([r for r in data['tables']['Speeds'] if r['estimator'] in
        ('historical_manual_path_distance_over_time','saved_automatic_partial_track_estimate')])
    refs=data['tables']['Reference_Raw']
    for r in refs:
        if 'silver' in r['street'].lower():r['notes']=(r.get('notes','')+'; Silver Star formula halves Seconds: =F/(G/2); recomputed column omits this convention.').strip('; ')
        r['conversion_note']='Source factor 0.681 retained; exact ft/s conversion is 0.681818..., not a correction to source values.'
    for r in selected:
        label=labels.get(r['encounter_id']); status=label['facility_status'] if label else 'unknown'
        r.update(facility_status=status,facility=label['actual_facility'] if label else 'unknown',
            facility_annotator=label['annotator'] if label else None,facility_reason=label['reason'] if label else 'Human facility review pending',
            blind_to_speed=label['blind_to_speed'] if label else None,
            review_coverage=label.get('review_coverage','not_recorded') if label else 'not_recorded',
            non_transit_flag=r['stream']=='automatic' and r['duration_s']>=long_s and r['speed_mph'] is not None and r['speed_mph']<=near_zero_mph)
    # Exact saved automatic frame indices remain distinct from manual playback
    # seconds, which have not been aligned to native decoded frame indices.
    inventory={r['encounter_id']:r for r in audit['riders']}
    for r in selected:
        item=inventory.get(r['encounter_id'],{})
        r['contact_proxy']=item.get('contact_proxy','unknown')
        r['representative_contact_samples']=item.get('samples',[])
        r['media_status']=item.get('media_status','unknown')
        r['plane_status']='unverified_contact_plane; facility label is not independent metric geometry'
        r['saved_replay_hull_results']=[{k:p.get(k) for k in ('estimator','speed_mph','status','measurement_frame_intervals','support_hull_status')}
            for p in data['tables']['Speeds'] if p['encounter_id']==r['encounter_id'] and p['estimator'].startswith('legacy_replay_')]
    agreement=[]; tests=[]; raw_stats=[]
    groups=defaultdict(list)
    for r in refs:groups[(r['street'],normalized(r['facility']))].append(r)
    for (site,facility), reference in sorted(groups.items()):
        stats=reference_stats(reference); raw_stats.append(dict(site=site,facility=facility,**stats))
        if site not in {r['site'] for r in selected}: continue
        for stream in ('manual','automatic'):
            for policy in ('all_matched','exclude_non_transit') if stream=='automatic' else ('all_matched',):
                riders=[r for r in selected if r['site']==site and r['stream']==stream and r['facility_status']=='matched'
                        and normalized(r['facility'])==facility and r['speed_mph'] is not None and (policy=='all_matched' or not r['non_transit_flag'])]
                base=dict(site=site,facility=facility,stream=stream,policy=policy,**stats,n=len(riders),
                    rider_clusters=len({r['rider_cluster_id'] for r in riders}),
                    small_reference_N=stats['reference_N']<5,session_correspondence='not_established',
                    direction_matching='not_established',rider_matching='none',measurement_window_matching='none',
                    individual_speed_accuracy_available=False,
                    uncertainty_note='Videos then overlapping rider clusters resampled. Reference rows assumed independent; source session clusters unknown. Facility matching does not resolve session/direction/sample-selection confounding.')
                if not riders:agreement.append(dict(base,status='pending_no_matched_speed_labels'));continue
                x=[r['speed_mph'] for r in riders]; y=[float(r['source_mph']) for r in reference]; mean=float(np.mean(x))
                counts=dict(n_our_above_reference_max=int(sum(v>stats['reference_max_mph'] for v in x)),
                            n_our_above_prediction_limit=int(sum(v>stats['reference_prediction_upper_95_mph'] for v in x)) if stats['reference_prediction_upper_95_mph'] is not None else None)
                agreement.append(dict(base,status='descriptive_facility_matched',our_mean_mph=mean,
                    difference_mph=mean-stats['reference_mean_mph'],ratio=mean/stats['reference_mean_mph'],**counts,
                    **grouped_interval(riders,y,seed)))
                tests.append(dict(base,**counts,**surprise(x,y,iterations,seed),
                    independent_rider_clusters=len({r['rider_cluster_id'] for r in riders}),
                    IID_assumption_supported=len({r['rider_cluster_id'] for r in riders})==len(riders)))
    for r in tests:
        family=[v for v in tests if v['stream']==r['stream'] and v['policy']==r['policy']]
        r.update(sites_tested=len({v['site'] for v in family}),comparisons_tested=len(family),
            bonferroni_threshold=.05/len(family),multiple_testing_note='Conservative correction within stream/policy, including facility comparisons; no scale validation.')
    associations=[]
    for stream in ('manual','automatic'):
        sites=defaultdict(list)
        for r in agreement:
            if r['stream']==stream and r['policy']=='all_matched' and not r['small_reference_N'] and r.get('n',0):sites[r['site']].append(r)
        comparable=[v[0] for v in sites.values() if len(v)==1]
        base=dict(stream=stream,sites=len(comparable),excluded_small_reference='Reference N < 5 excluded, including Lee',
                  excluded_multifacility_sites=[s for s,v in sites.items() if len(v)>1],
                  note='One facility per site only; multiple units not pooled into a site mean. Few sites; association is not scale validation.')
        if len(comparable)<3:associations.append(dict(base,status='pending_at_least_three_comparable_sites'));continue
        x=[r['our_mean_mph'] for r in comparable]; y=[r['reference_mean_mph'] for r in comparable]
        observed=float(spearmanr(x,y).statistic)
        if not np.isfinite(observed):associations.append(dict(base,status='unavailable_constant_site_values'));continue
        rng=np.random.default_rng(seed); count=sum(abs(spearmanr(x,rng.permutation(y)).statistic)>=abs(observed)-1e-12 for _ in range(iterations))
        diffs=[r['difference_mph'] for r in comparable];boot=rng.choice(diffs,size=(iterations,len(diffs)),replace=True).mean(axis=1)
        associations.append(dict(base,status='descriptive',spearman=observed,permutation_p=(count+1)/(iterations+1),seed=seed,
            pooled_site_difference_mph=float(np.mean(diffs)),site_bootstrap_low=float(np.quantile(boot,.025)),
            site_bootstrap_high=float(np.quantile(boot,.975))))
    mapping=[]
    pack=json.loads((ROOT/'manual/analysis/review_inputs.json').read_text()); entries={r['key']:r for r in pack['entries']}
    for m in data['tables']['Manifest']:
        e=entries[m['clip_key']]
        for g in m['reference_groups']:
            lengths=sorted({float(r['zone_length_feet']) for r in refs if r['street']==m['site'] and r['facility']==g['facility'] and r['direction']==g['direction']})
            mapping.append(dict(clip_key=m['clip_key'],site=m['site'],camera=m['camera'],device=m['device'],date=m['date'],
                count_workbook=e['workbook'],count_bin_start=m['bin_start'],count_bin_end=m['bin_end'],
                candidate_facility=g['facility'],candidate_direction=g['direction'],candidate_zone_lengths_ft=lengths,
                reference_session_status='not_established',gate_correspondence='unknown',
                camera_match_status=m['camera_match_status'],count_channels=e['reference'].get('channels',[]),
                note='Candidate mapping only. Count-table channels do not identify speed-study camera or gate automatically.'))
    continuity=[]
    clips_run,clip_rows=study.clip_catalog(ROOT)
    for clip in clip_rows:
        annotations=study.protocol_read(ROOT,clips_run.name,clip['clip_id'],session)
        continuity.append(dict(clip_key=clip['source_clip'],excerpt=clip['clip_id'],
            **study.continuity(annotations['clocks']),scope='Short excerpt only; full review-video continuity remains unverified',readings=len(annotations['clocks'])))
    data['tables']['Agreement_Pooled_PreT1']=data['tables'].pop('Agreement_vs_Wilson')
    data['tables']['Agreement_vs_Wilson']=agreement
    data['tables']['Surprise_vs_Wilson']=tests or [dict(status='pending_human_facility_labels',reason='No matched speeds; no tests fabricated')]
    data['tables']['Association_PreT1']=data['tables'].pop('Association')
    data['tables']['Association']=associations
    data['tables']['Reference_Stats']=raw_stats
    data['tables']['Facility_Review']=selected
    repeat=[]
    for other in sorted((folder/'labels').glob('*')):
        if not other.is_dir() or other.name==session:continue
        other_latest={r['encounter_id']:r for r in study.events(other)}
        other_labels={key:value for key,value in other_latest.items() if value.get('record_status','complete')=='complete'}
        for eid,a in labels.items():
            b=other_labels.get(eid)
            if b:
                repeat.append(dict(encounter_id=eid,session_a=session,session_b=other.name,
                    annotator_a=a['annotator'],annotator_b=b['annotator'],same_annotator=a['annotator']==b['annotator'] if a['annotator'] and b['annotator'] else None,
                    label_a=a['in_timed_facility'],label_b=b['in_timed_facility'],
                    agreement=a['in_timed_facility']==b['in_timed_facility'] and normalized(a['actual_facility'])==normalized(b['actual_facility']),
                    delay_seconds=abs((datetime.fromisoformat(b['saved'])-datetime.fromisoformat(a['saved'])).total_seconds()),
                    note='Descriptive repeat agreement; inspect delay and annotator identity. No independent truth inferred.'))
    data['tables']['Facility_Reliability']=repeat or [dict(status='pending_repeat_or_second_annotator_labels',repeat_seed=20261118)]
    data['tables']['Diagnostics']= [r for r in selected if r['site'] in ('Aloma','University')]
    data['tables']['Camera_Zone_Candidates']=mapping
    data['tables']['Continuity']=continuity
    # Keep all alternative estimates and explicit missing ARA rows, adding review
    # provenance to each estimator row without altering any recorded speed.
    by_id={r['encounter_id']:r for r in selected}
    for r in data['tables']['Speeds']:
        s=by_id.get(r['encounter_id'])
        if s:r.update({k:s[k] for k in ('facility_status','facility','facility_annotator','facility_reason','rider_cluster_id','duration_s','non_transit_flag')})
    for p in [source/'data.json',folder/'audit.json',ROOT/'cyclescope/service/study.py',
              *list((folder/'labels').glob('*/*.json'))]:data['source_hashes'][str(p)]=study.sha(p)
    for p in (ROOT/'reports/timing_lines/protocol'/clips_run.name).glob(f'*/{session}/*.json'):
        data['source_hashes'][str(p)]=study.sha(p)
    data['source_hashes'][str(Path(__file__))]=study.sha(__file__)
    data['run_id']=stamp; data['report_phase']='facility'
    data['statuses'].append(dict(stage='T1',status='ok' if len(labels)==len(selected) else 'failed',
        reason='Human facility labels complete' if len(labels)==len(selected) else 'Human labels missing; no matched-only finding asserted',labels=len(labels),riders=len(selected)))
    args=dict(seed=seed,permutations=iterations,reference_bootstrap_draws=iterations,long_window_s=long_s,
        near_zero_mph=near_zero_mph,session=session,non_transit_rule='automatic duration >= long_window_s AND mph <= near_zero_mph; sensitivity flag, not a deletion',
        measured_distance_uncertainty='Preserved after measurement; unknown remains unknown',
        source_run=str(source),facility_inventory=str(folder),scale_correction=False,inference=False)
    (out/'run_args.json').write_text(json.dumps(args,indent=2)+'\n')
    data['overview_extra']=[dict(item='Human facility review',value=f'{len(labels)} labels / {len(selected)} encounters; missing/ambiguous excluded from matched comparisons.'),
        dict(item='Updated uncertainty',value='Our side: videos then overlapping-rider clusters; reference: actual rider values. Old pooled comparisons retained as PreT1 only.'),
        dict(item='No physical validation',value='Session, rider, zone and direction matches remain unresolved; no scale correction. Clock checks cover annotated excerpts only.')]
    (out/'data.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    for name,rows in [('facility_review',selected),('camera_zone_candidates',mapping),('continuity',continuity)]:write_csv(out/(name+'.csv'),rows)
    book=build(out)
    (out/'_SUCCESS').write_text(json.dumps(dict(status='report_built_incomplete' if any(s['status']!='ok' for s in data['statuses']) else 'report_built',
        workbook_sha256=study.sha(book),human_labels=len(labels),inference=False),indent=2)+'\n')
    return book


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--session',default='primary')
    p.add_argument('--iterations',type=int,default=20000);p.add_argument('--seed',type=int,default=20261118)
    p.add_argument('--long-window-s',type=float,default=30);p.add_argument('--near-zero-mph',type=float,default=1)
    a=p.parse_args()
    if a.iterations<100 or a.long_window_s<=0 or a.near_zero_mph<0:p.error('Invalid analysis thresholds')
    print(run(a.source,a.session,a.iterations,a.seed,a.long_window_s,a.near_zero_mph))


if __name__=='__main__':main()
