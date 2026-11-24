"""Phase A: existing-evidence reconciliation, never detector inference or scale fitting."""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import importlib.metadata
import zipfile
import subprocess
import sys
import uuid
import numpy as np
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[2]
REF='vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
COMPARISON='manual/analysis/same_video_comparison.csv'
AUTO='reports/cluster_returns/20261027/completed_speed_batches/same_video_speed_times.csv'


def read(path):
    with Path(path).open(newline='') as f:return list(csv.DictReader(f))


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path,value):
    Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def write_csv(path,rows):
    if not rows:return
    columns=list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader()
        w.writerows({k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in row.items()} for row in rows)


def number(value):
    try:return float(value) if value not in ('',None) else None
    except (ValueError,TypeError):return None


def locate(root,names):
    found=defaultdict(list)
    for folder,dirs,files in os.walk(root):
        dirs[:]=[d for d in dirs if d not in ('.git','.venv','.venv-hpg','node_modules','__pycache__','scale_validation')]
        for name in set(files)&set(names):found[name].append(str(Path(folder)/name))
    return found


def manifest(root,limit=None):
    pack=json.loads((root/'manual/analysis/review_inputs.json').read_text())
    originals=pack['original_files'];selected={name.removesuffix('_manual_bicycle_observations.json') for name in originals}
    durations={r['camera']:r['location'] for r in read(root/'manual/analysis/recording_durations.csv')}
    refs=defaultdict(list)
    for row in read(root/REF):refs[row['street']].append(row)
    local=locate(root,[key+'.mp4' for key in selected]);rows=[];excluded=[]
    for entry in pack['entries']:
        key=entry['key'];site=durations.get(entry['camera']);reference=refs.get(site,[])
        if key not in selected or not key.split('_2019-')[-1] or not reference or '2019-' not in key:
            excluded.append(dict(clip_key=key,reason='not_in_the_18_original_annotation_clips' if key not in selected else 'outside_2019_reference_scope'));continue
        source=entry['source'];paths=local.get(entry['video'],[])
        normalize=lambda x:''.join(c for c in x.lower() if c.isalnum())
        channel_facilities={normalize(c['facility']) for c in entry['reference'].get('channels',[])}
        reference_facilities={normalize(r['facility']) for r in reference}
        reference_groups=[]
        for facility,direction in sorted({(r['facility'],r['direction']) for r in reference}):
            group=[r for r in reference if (r['facility'],r['direction'])==(facility,direction)]
            reference_groups.append(dict(facility=facility,direction=direction,N=len(group),source_mean_mph=float(np.mean([float(r['source_mph']) for r in group]))))
        rows.append(dict(clip_key=key,site=site,camera=entry['camera'],date=source['study_date'],device=Path(source['video']).name.split('_')[1],
            review_video_name=entry['video'],review_video_path=paths[0] if len(paths)==1 else '',review_machine='Mac' if len(paths)==1 else 'not_located',
            source_video_path=source['video'],source_machine='HiPerGator_path_from_saved_manifest_not_live_verified',source_start_s=entry['source_start_seconds'],
            bin_start=entry['reference']['start'],bin_end=entry['reference']['end'],
            facility='not_individually_verified',direction='not_individually_verified',
            site_reference_present=True,site_facility_reference_present=bool(channel_facilities & reference_facilities),reference_groups=reference_groups,facility_correspondence='candidate_camera_channels_not_individual_riders',
            reference_N=len(reference),reference_mean_mph=float(np.mean([float(r['source_mph']) for r in reference])),
            reference_exact_unit_mean_mph=float(np.mean([float(r['recomputed_mph']) for r in reference])),
            reference_basis='site_all_workbook_facilities_and_directions_descriptive_only',
            session_correspondence='not_established',rider_matching='none',measurement_window_matching='none',individual_speed_accuracy_available=False,
            used_for_training='unknown',camera_match_status=source.get('camera_match_status'),
            source='manual/analysis/review_inputs.json',reference_source=REF))
    rows.sort(key=lambda r:r['clip_key'])
    if limit is not None:
        excluded.extend(dict(clip_key=r['clip_key'],reason='smoke_limit') for r in rows[limit:]);rows=rows[:limit]
    if len(rows)!= (min(limit,18) if limit else 18):raise ValueError('Expected the 18 annotation clip identities')
    return rows,excluded


def speeds(root,rows):
    selected={r['clip_key']:r for r in rows};out=[]
    observations=json.loads((root/'manual/analysis/normalized_observations.json').read_text())['observations']
    grouped=defaultdict(list)
    for r in observations:
        if r['key'] in selected:grouped[r['encounter_id']].append(r)
    for saved in read(root/'manual/analysis/encounters.csv'):
        eid=saved['encounter_id'];key=eid.split('__')[0]
        if key not in selected:continue
        base=dict(clip_key=key,site=saved['location'],camera=saved['camera'],encounter_id=eid,stream='manual',
            facility='not_verified',direction='not_verified',window_start=saved['start'],window_end=saved['end'],n_samples=int(saved['points']),
            scale_source='NAVER learned mapping; manual/analysis/final_batch_export.json',scale_uncertainty=None,
            scale_uncertainty_status='not_independently_measured',plane='road_to_sidewalk_transfer_unverified',review_status='assisted_historical_manual_clicks',
            support_hull_status='not_in_local_calibration_export',individual_speed_accuracy_available=False)
        out.append({**base,'estimator':'historical_manual_path_distance_over_time','speed_mph':number(saved['speed_mph']),
            'status':saved['status'],'source':'manual/analysis/encounters.csv','reason':'not_the_legacy_median_window_estimator'})
        for estimator,why in [('legacy_median_1s_windows','missing_saved_support_hull_for_exact_recomputation'),('ARA','missing_shared_axis_provenance_and_verified_contact_facility_direction')]:
            out.append({**base,'estimator':estimator,'speed_mph':None,'status':'unavailable','reason':why,'source':'manual/analysis/normalized_observations.json'})
    for r in read(root/AUTO):
        site=r['Location'];index=int(r['Window'])
        candidates=[m for m in rows if m['site']==site and int(m['bin_start'][14:16])//15==index]
        if len(candidates)!=1:continue
        m=candidates[0];base=dict(clip_key=m['clip_key'],site=site,camera=m['camera'],encounter_id=f"{m['clip_key']}__automatic_{r['Candidate']}",stream='automatic',
            window_start=r['Used clock start'],window_end=r['Used clock end'],n_samples=None,facility='not_verified',direction='not_verified',
            scale_source='saved automatic learned-map run',scale_uncertainty=None,scale_uncertainty_status='not_independently_measured',plane='transfer_unverified',
            review_status='automatic_unreviewed_identity',individual_speed_accuracy_available=False,support_hull_status='requires_original_run_provenance')
        out.append({**base,'estimator':'saved_automatic_partial_track_estimate','speed_mph':number(r['mph']),'status':'saved_value_not_recomputed','reason':'original_full_track_and_hull_not_in_this_local_return','source':AUTO})
        out.append({**base,'estimator':'ARA','speed_mph':None,'status':'unavailable','reason':'missing_saved_full_observations_and_shared_axis_provenance','source':AUTO})
    return out


def reconciliation(root,rows):
    selected={r['site'] for r in rows};out=[]
    sources=[COMPARISON,'manual/analysis/site_summary.csv','manual/speed_analysis_20261026/sites.csv',
        'manual/optical_flow_20261026/site_summary.csv','manual/analysis/encounters.csv',AUTO,
        'reports/cluster_returns/20261027/completed_speed_batches/same_video_intervals.csv',
        'reports/cluster_returns/20261027/completed_speed_batches/same_video_sites.csv']
    for source in sources:
        for i,row in enumerate(read(root/source),2):
            site=row.get('location',row.get('Location'))
            if site and site not in selected:continue
            unit='rider' if source.endswith('encounters.csv') or source==AUTO else 'clip' if 'intervals' in source else 'site'
            for field,value in row.items():
                v=number(value)
                if v is None:continue
                out.append(dict(source=source,source_csv_row=i,site=site or row.get('Camera',''),unit=unit,metric=field,value=v,
                    measurement_unit='mph' if 'mph' in field.lower() else 'minutes' if 'min' in field.lower() else 'source_field_specific',
                    scope='current_18_clip_summary' if source==COMPARISON else 'saved_historical_different_window_or_method',
                    comparability='not_matched_person_speed_accuracy',sample_size=row.get('manual_speed_sample',row.get('points',row.get('Used for mean','not_reported')))))
    return out


def agreement(root,rows,speed_rows,seed=20261117,iterations=2000):
    rng=np.random.default_rng(seed);refs=defaultdict(list)
    for r in read(root/REF):refs[r['street']].append(r)
    sites=sorted({r['site'] for r in rows});out=[]
    for site in sites:
        for stream,estimator in [('manual','historical_manual_path_distance_over_time'),('automatic','saved_automatic_partial_track_estimate')]:
            values=[r for r in speed_rows if r['site']==site and r['stream']==stream and r['estimator']==estimator and r['speed_mph'] is not None]
            ref=np.array([float(r['source_mph']) for r in refs[site]])
            if not values:continue
            groups=defaultdict(list)
            for r in values:groups[r['clip_key']].append(r['speed_mph'])
            clips=list(groups);draws=[];reference_draws=[]
            for _ in range(iterations):
                sample=[]
                for key in rng.choice(clips,len(clips),replace=True):
                    sample.extend(rng.choice(groups[key],len(groups[key]),replace=True))
                draws.append(float(np.mean(sample)));reference_draws.append(float(np.mean(rng.choice(ref,len(ref),replace=True))))
            observed=float(np.mean([r['speed_mph'] for r in values]));ref_mean=float(ref.mean())
            out.append(dict(site=site,stream=stream,unit='site_aggregate_facility_direction_unverified',n=len(values),videos=len(clips),reference_N=len(ref),
                our_mean_mph=observed,reference_source_mean_mph=ref_mean,difference_mph=observed-ref_mean,ratio=observed/ref_mean,
                our_only_ci_low_mph=float(np.quantile(draws,.025)) if len(values)>1 else None,our_only_ci_high_mph=float(np.quantile(draws,.975)) if len(values)>1 else None,
                our_ci_status='unavailable_single_observation' if len(values)<2 else 'conditional_bootstrap_few_clusters',
                reference_only_ci_low_mph=float(np.quantile(reference_draws,.025)),reference_only_ci_high_mph=float(np.quantile(reference_draws,.975)),
                conditional_difference_low_mph=float(np.quantile(np.array(draws)-reference_draws,.025)) if len(values)>1 else None,conditional_difference_high_mph=float(np.quantile(np.array(draws)-reference_draws,.975)) if len(values)>1 else None,
                uncertainty_note='Our side: videos then riders bootstrap. Reference: available rider rows, independent-row assumption; session clustering unknown. Our review intervals share source hours. Few clips/sites; conditional intervals not scale validation.',
                assumptions='unmatched populations; all reference facilities pooled; facility/direction not individually verified; clocks unverified',
                session_correspondence='not_established',rider_matching='none',measurement_window_matching='none',individual_speed_accuracy_available=False,seed=seed,iterations=iterations))
    # Site-level association only: never a test of scale or a calibrated probability.
    extra=[]
    for stream in ('manual','automatic'):
        selected=[r for r in out if r['stream']==stream]
        if len(selected)<3:continue
        x=np.array([r['our_mean_mph'] for r in selected]);y=np.array([r['reference_source_mean_mph'] for r in selected]);stat=float(spearmanr(x,y).statistic)
        permutations=np.array([spearmanr(x,rng.permutation(y)).statistic for _ in range(iterations)])
        means=np.array([np.mean(rng.choice([r['difference_mph'] for r in selected],len(selected),replace=True)) for _ in range(iterations)])
        extra.append(dict(stream=stream,sites=len(selected),spearman=stat,permutation_p_two_sided=(1+int((abs(permutations)>=abs(stat)).sum()))/(iterations+1),
            pooled_descriptive_difference_mph=float(np.mean([r['difference_mph'] for r in selected])),
            site_cluster_ci_low_mph=float(np.quantile(means,.025)),site_cluster_ci_high_mph=float(np.quantile(means,.975)),
            note='Pooled CI resamples site differences only, not combined sampling uncertainty; nine sites. Permutation assumes site exchangeability; no scale/accuracy test.'))
    return out,extra


def run(root,out,limit=None,remote=False,remote_audit=False,reuse_run=None):
    out.mkdir(parents=True,exist_ok=False);statuses=[];sources={}
    def stage(name,status,reason,files):
        d=out/name;d.mkdir(exist_ok=True)
        counts={f:len(read(out/f)) for f in files if (out/f).exists() and f.endswith('.csv')}
        hashes={f:digest(out/f) for f in files if (out/f).is_file()}
        marker=dict(stage=name,status=status,reason=reason,files=files,row_counts=counts,output_hashes=hashes,timestamp=datetime.now(timezone.utc).isoformat(),
            source_hashes=sources,code_sha256=digest(__file__))
        write_json(d/('_SUCCESS' if status=='ok' else '_FAILED'),marker);statuses.append(marker)
    for module in Path(__file__).parent.glob('*.py'):
        sources[str(module.relative_to(root))]=digest(module)
    manifest_rows,excluded=manifest(root,limit)
    for path in ['manual/analysis/review_inputs.json','manual/analysis/normalized_observations.json','manual/analysis/encounters.csv',COMPARISON,REF,AUTO,'manual/analysis/final_batch_export.json']:
        sources[path]=digest(root/path)
    recon=dict(machine='Mac',python=sys.version,platform=platform.platform(),root=str(root),model_exists=(root/'vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt').exists(),remote='not_requested')
    weights=root/'vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt'
    if weights.exists():recon['model_sha256']=digest(weights)
    if remote:
        from cyclescope.service import hipergator as h
        recon['remote']=h.check()
        if recon['remote']['connected']:
            recon['remote_paths_and_slurm']=h.ssh(h.settings(),"cd /orange/xiangyan/rithika/vision/vision3/best/test_colonial && pwd && sha256sum ../../runs/detect/finetune_runs/rtdetr_v3/weights/best.pt && grep -h '^#SBATCH' code/run_xclip_colonial_v19.slurm && module load ffmpeg && command -v ffprobe && command -v ffmpeg")
            meta_script="import sys,json,importlib.metadata as m; print(json.dumps(dict(python=sys.version,packages={k:m.version(k) for k in ['torch','ultralytics','numpy','supervision','transformers']})))"
            recon['cluster_versions']=json.loads(h.ssh(h.settings(),shlex.quote(h.settings()['python'])+' -c '+shlex.quote(meta_script)))
    if remote and not reuse_run and isinstance(recon['remote'],dict) and recon['remote']['connected']:
        from cyclescope.service import hipergator as h
        remote_root='/orange/xiangyan/rithika/vision/vision3/best/test_colonial'
        remote_folder=remote_root+'/exp_results/scale_validation/'+out.name+'_snapshot'
        script=(root/'pipeline/scale_validation/remote_snapshot.py').read_text()
        command='/usr/bin/python3 - '+shlex.quote(remote_root)+' '+shlex.quote(remote_folder)+' '+shlex.quote(json.dumps([r['clip_key'] for r in manifest_rows]))+" <<'CYCLESCOPE_SNAPSHOT'\n"+script+"\nCYCLESCOPE_SNAPSHOT"
        archive=h.ssh(h.settings(),command,timeout=120).splitlines()[-1]
        h.copy(h.settings(),archive,str(out/'remote_evidence.zip'),download=True)
        dest=out/'remote_inputs';dest.mkdir()
        with zipfile.ZipFile(out/'remote_evidence.zip') as z:z.extractall(dest)
        evidence=json.loads((dest/'snapshot.json').read_text())
        sources.update({'HiPerGator:'+k:v for k,v in evidence['source_hashes'].items()})
        recon['remote_snapshot']=remote_folder
        remote_clips={r['clip_key']:r for r in evidence['clips']}
        for row in manifest_rows:
            r=remote_clips[row['clip_key']]
            row.update(review_video_path=r['review_video_path'],review_machine='HiPerGator' if r['review_exists'] else 'not_located',source_exists_on_hipergator=r['source_exists'])
    if reuse_run:
        reuse_run=Path(reuse_run)
        shutil.copytree(reuse_run/'remote_inputs',out/'remote_inputs')
        snapshot=json.loads((out/'remote_inputs/snapshot.json').read_text())
        if {r['clip_key'] for r in snapshot['clips']}!={r['clip_key'] for r in manifest_rows}:raise ValueError('Reuse snapshot has a different selected clip set')
        sources.update({'HiPerGator:'+k:v for k,v in snapshot['source_hashes'].items()})
        by_key={r['clip_key']:r for r in snapshot['clips']}
        for row in manifest_rows:
            r=by_key[row['clip_key']];row.update(review_video_path=r['review_video_path'],review_machine='HiPerGator' if r['review_exists'] else 'not_located',source_exists_on_hipergator=r['source_exists'])
        recon['evidence_reused_from']=str(reuse_run)
        if (reuse_run/'original_timebase').exists():shutil.copytree(reuse_run/'original_timebase',out/'original_timebase')
        if (reuse_run/'timebase_results').exists():shutil.copytree(reuse_run/'timebase_results',out/'timebase_results')
        if (reuse_run/'timebase_remote.json').exists():shutil.copy2(reuse_run/'timebase_remote.json',out/'timebase_remote.json')
    recon['versions']={name:importlib.metadata.version(name) for name in ('numpy','scipy','openpyxl')}
    recon['git_commit']=subprocess.run(['git','rev-parse','HEAD'],cwd=root,capture_output=True,text=True).stdout.strip()
    recon['source_worktree']='Uncommitted code changes included via recorded file hashes'
    write_json(out/'run_args.json',dict(seed=20261117,bootstrap_iterations=2000,ARA_lateral_threshold=.25,ARA_axis='not_supplied',limits=limit,reuse_run=str(reuse_run) if reuse_run else None))
    write_json(out/'recon.json',recon)
    stage('A0','ok' if isinstance(recon['remote'],dict) and recon['remote']['connected'] else 'failed','Local recon recorded; live HiPerGator recon '+('verified' if isinstance(recon['remote'],dict) and recon['remote']['connected'] else 'unavailable; authenticate with connect_hipergator.sh'),['recon.json'])
    if statuses[-1]['status']!='ok':
        raise RuntimeError('A0 recon failed; downstream stages blocked. See A0/_FAILED.')
    write_csv(out/'manifest.csv',manifest_rows);write_csv(out/'excluded_clips.csv',excluded)
    stage('A1','ok','Original annotation identities selected; all rider/window matches unavailable; training exposure unknown',['manifest.csv','excluded_clips.csv'])
    reconciled=reconciliation(root,manifest_rows);write_csv(out/'reconciliation.csv',reconciled)
    speed_rows=speeds(root,manifest_rows)
    if (out/'remote_inputs').exists():
        from .estimators import replay_saved
        speed_rows.extend(replay_saved(out,speed_rows))
    write_csv(out/'speeds.csv',speed_rows)
    stage('A2','ok','Saved values retained with explicit units; new ARA unavailable where axis/contact evidence is missing',['reconciliation.csv','speeds.csv'])
    remote_times={p.stem:json.loads(p.read_text()) for p in (out/'timebase_results').rglob('*.json')} if (out/'timebase_results').exists() else {}
    if remote_audit and not remote_times and (out/'remote_inputs/snapshot.json').exists():
        from .remote_audit import audit as audit_remote
        try:remote_times=audit_remote(out,manifest_rows)
        except Exception as exc:write_json(out/'timebase_remote_error.json',dict(error=str(exc)))
    originals_folder=out/'original_timebase'
    original_rows=[]
    for i,path in enumerate(sorted({r['source_video_path'] for r in manifest_rows})):
        original_rows.append(dict(clip_key='source_'+str(i+1).zfill(2),review_video_path=path))
    if remote_audit and not originals_folder.exists():
        originals_folder.mkdir();write_csv(originals_folder/'manifest.csv',original_rows)
        from .remote_audit import audit as audit_remote
        try:audit_remote(originals_folder,original_rows,run_name=out.name+'_originals')
        except Exception as exc:write_json(originals_folder/'error.json',dict(error=str(exc)))
    original_times={p.stem:json.loads(p.read_text()) for p in (originals_folder/'timebase_results').rglob('*.json')}
    original_time_rows=[original_times.get(r['clip_key'],dict(clip_key=r['clip_key'],path=r['review_video_path'],status='not_run',reason='Original source audit not available')) for r in original_rows]
    write_csv(out/'original_timebase.csv',original_time_rows)
    time_rows=[];historic=json.loads((root/'manual/speed_analysis_20261026/timestamp_audit.json').read_text())
    from .timebase import audit
    for row in manifest_rows:
        key=row['clip_key']
        if key in remote_times:r=remote_times[key]
        elif row['review_video_path'] and row['review_machine']=='Mac':
            try:r={**audit(row['review_video_path']),'clip_key':key}
            except Exception as exc:r=dict(clip_key=key,status='failed',reason=str(exc))
        else:r=dict(clip_key=key,status='not_run',reason='review_video_on_HiPerGator_requires_CPU_Slurm_audit' if row['review_machine']=='HiPerGator' else 'review_video_not_located')
        old=historic.get(key,{})
        r.update(saved_packet_audit_status=old.get('status'),saved_packet_count=old.get('packets'),saved_packet_irregular_fraction=old.get('irregular_step_fraction'),
            saved_audit_note='Historical sorted PACKET PTS, not a fresh decoded-frame/duplicate-image audit',burned_in_clock='not_reviewed')
        time_rows.append(r)
    write_csv(out/'timebase.csv',time_rows)
    stage('A3','ok' if all(r['status']=='ok' for r in time_rows+original_time_rows) else 'failed','Fresh decoded-PTS/image audit requires actual clips; saved packet evidence kept distinct',['timebase.csv','original_timebase.csv'])
    groups,association=agreement(root,manifest_rows,speed_rows);write_csv(out/'agreement.csv',groups);write_csv(out/'association.csv',association)
    calibrations=json.loads((root/'manual/analysis/final_batch_export.json').read_text())['calibrations'];scale=[]
    for key,item in calibrations.items():
        if item['camera'] not in {r['camera'] for r in manifest_rows}:continue
        c=item['calibration']
        snapshot=out/'remote_inputs/calibrations'/(key+'.json')
        if snapshot.exists():c=json.loads(snapshot.read_text())
        scale.append(dict(camera=item['camera'],source='NAVER learned mapping',source_class='prior_based',value=c['H'],value_kind='homography_matrix_not_uniform_scalar',
            uncertainty=None,uncertainty_status='not_independently_measured',plane='road; sidewalk_transfer_unverified',matched_evidence='learned_car_observations_not_survey',
            support_hull=c.get('hull'),validation=c.get('validation'),provenance=str(snapshot) if snapshot.exists() else 'manual/analysis/final_batch_export.json'))
    geometry=[dict(camera='Colonial North (candidate association)',status='unavailable',source_class='candidate_external_geometry_constraint',value=None,uncertainty=None,
        corridor='Wilson Table 2: W Colonial, Hiawassee to Tampa; corridor is not an exact camera pin',
        required='Exact camera/view location; matching 2019 segment; same visible edges; road/sidewalk plane correspondence',
        candidate_source='FDOT RCI Feature 212 SURWIDTH; total through-lane width in feet, rounded to nearest foot; excludes bike/auxiliary/parking lanes',
        conclusion='No segment width retrieved or used. A corridor name and current inventory do not establish 2019 cyclist-plane scale.',
        source_urls=['https://metroplanorlando.gov/wp-content/uploads/Bicyclist-Crash-Types-and-Risk-White-Paper-July-2021.pdf','https://www.fdot.gov/statistics/rci/default.shtm','https://ftp.fdot.gov/public/file/w5aALh2h80KCYNW_-ApKNA/FDOT_RCI_Handbook_F212.pdf'])]
    write_json(out/'geometry_readiness.json',geometry)
    flags=[dict(clip_key=r['clip_key'],flag='no_matched_speed_truth',reason='Separate reference sample; individual rider/window matching not established') for r in manifest_rows]
    flags += [dict(clip_key='',flag='ARA_unavailable',reason='No shared road-axis provenance; do not infer an axis separately per rider'),dict(clip_key='',flag='evaluation_not_run',reason='Independent complete labels not yet supplied; Phase B required')]
    tables=dict(Manifest=manifest_rows,Reconciliation=reconciled,TimeBase=time_rows,Original_TimeBase=original_time_rows,Scale=scale,Speeds=speed_rows,Agreement_vs_Wilson=groups,
        Geometry_Readiness=geometry,Association=association,Reference_Raw=read(root/REF),Detection_Eval=[dict(status='not_run',reason='No independent complete frame/sequence labels')],Review_Assisted=[dict(status='not_run',reason='No event-sourced assisted review log')],Flags=flags)
    stage('A4','failed' if any(r['estimator']=='ARA' and r['speed_mph'] is None for r in speed_rows) else 'ok','ARA requires a reviewer-sourced shared road axis; missing values preserved. Workbook may be incomplete.',['agreement.csv','association.csv','speeds.csv'])
    write_json(out/'data.json',dict(tables=tables,statuses=statuses,source_hashes=sources,run_id=out.name,recon=recon,smoke_limit=limit))
    from .workbook import build
    book=build(out)
    write_json(out/'workbook_build.json',dict(status='workbook_built',path=str(book),incomplete=any(s['status']!='ok' for s in statuses)))
    (out/'RUNLOG.md').write_text('# Phase A execution\n\n'+datetime.now(timezone.utc).isoformat()+'\n\nCommand: '+repr(sys.argv)+'\n\nNo inference, model changes, external outreach or scale fitting.\n\n'+ '\n'.join(s['stage']+': '+s['status']+' — '+s['reason'] for s in statuses)+'\n')
    print(book);return out


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--out',type=Path);p.add_argument('--limit',type=int);p.add_argument('--remote',action='store_true');p.add_argument('--remote-audit',action='store_true');p.add_argument('--reuse-run',type=Path);a=p.parse_args()
    if a.limit is not None and a.limit<1:p.error('--limit must be positive')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    out=a.out or a.root/'vision3/best/test_colonial/exp_results/scale_validation'/stamp
    run(a.root,out,a.limit,a.remote,a.remote_audit,a.reuse_run)

if __name__=='__main__':main()
