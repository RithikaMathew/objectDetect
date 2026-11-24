"""Isolated research workflows; no inference or changes to processing jobs."""
import csv
import json
from functools import lru_cache
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from . import study


@lru_cache(maxsize=64)
def metadata(path, fingerprint):
    return study.timeline(Path(path))


@lru_cache(maxsize=32)
def saved_boxes(path, fingerprint):
    grouped={}
    with Path(path).open() as f:
        for row in csv.DictReader(f):
            if int(row.get('coasted',0)):continue
            cx,cy,w,h=[float(row[k]) for k in ('box_cx','box_cy','box_w','box_h')]
            grouped.setdefault(int(row['frame']),[]).append(dict(track_id=row['track_id'],label=row['label'],
                box=[cx-w/2,cy-h/2,w,h],confidence=None))
    return grouped


def proposals(root,run,row,pts):
    folder=Path(root)/'vision3/best/test_colonial/exp_results/scale_validation'/run
    provenance=json.loads((folder/'provenance.json').read_text())
    source=Path(provenance['phase_a']);source=source if source.is_absolute() else Path(root)/source
    source=source.resolve()
    if not source.is_relative_to(Path(root).resolve()):raise ValueError('Snapshot outside repository')
    window=source/'remote_inputs/windows'/row['source_clip']; path=window/'trajectories.csv'
    if not path.exists():return {}
    fps=float(json.loads((window/'run_log.json').read_text())['fps'])
    lookup=saved_boxes(str(path),study.sha(path))
    return {i:lookup[f] for i,t in enumerate(pts) if (f:=round((row['start_s']+t)*fps)+1) in lookup}


def router(root, cache):
    api=APIRouter(prefix='/api/research/study')
    def invoke(fn,*args):
        try:return fn(*args)
        except FileNotFoundError as exc:raise HTTPException(404,str(exc))
        except (ValueError,KeyError,TypeError) as exc:raise HTTPException(422,str(exc))

    def latest_report():
        base=Path(root)/'vision3/best/test_colonial/exp_results/scale_validation'
        for folder in sorted(base.glob('*'),reverse=True):
            if not (folder/'_SUCCESS').exists():continue
            books=list(folder.glob('results_facility_*.xlsx'))
            if books:return folder,books[0]
        raise FileNotFoundError('No facility report built')

    @api.get('/report')
    def report():
        folder,book=invoke(latest_report)
        return dict(run_id=folder.name,filename=book.name,status='incomplete' if 'INCOMPLETE' in book.name else 'built')

    @api.post('/report')
    def build_report(body: dict):
        from tools.build_facility_report import run as build
        session=invoke(study.identifier,body.get('session','primary'))
        path=build(session=session)
        return dict(run_id=path.parent.name,filename=path.name,status='incomplete' if 'INCOMPLETE' in path.name else 'built')

    @api.get('/report/download')
    def report_download():
        _,book=invoke(latest_report)
        return FileResponse(book,filename=book.name,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    @api.get('/facilities')
    def facilities(session: str='primary'):
        return invoke(study.facility_catalog,root,None,session)

    @api.put('/facilities/{run}/{session}')
    def label(run: str,session: str,body: dict):
        return invoke(study.save_facility,root,run,session,body)

    @api.get('/facilities/{run}/{encounter}/{sample}.png')
    def facility_image(run: str,encounter: str,sample: int):
        _,data=invoke(study.audit,root,run)
        rider=next((r for r in data['riders'] if r['encounter_id']==encounter),None)
        if not rider or not 0<=sample<len(rider['samples']):raise HTTPException(404,'Unknown sample')
        point=rider['samples'][sample]
        if not point['local_media']:raise HTTPException(404,'Media missing for this sample')
        if data.get('clips_run'):
            folder=Path(data['clips_run']).resolve()
            if not folder.is_relative_to(Path(root).resolve()):raise HTTPException(422,'Media collection outside repository')
        else:folder,_=invoke(study.clip_catalog,root)
        match=point['local_media'][0]
        path,_=invoke(study.media_clip,root,folder.name,match['clip_id'])
        meta=metadata(str(path),study.sha(path)); pts=meta['pts_s']
        i=min(range(len(pts)),key=lambda i:abs(pts[i]-match['excerpt_offset_s']))
        dest=Path(cache)/'facility'/study.identifier(run)/study.identifier(encounter)/(str(sample)+'.png')
        return FileResponse(invoke(study.frame,path,i,dest),media_type='image/png',
            headers={'X-Source-Frame':str(i),'X-Source-PTS':str(pts[i])})

    @api.get('/clips')
    def clips():
        folder,rows=invoke(study.clip_catalog,root)
        return dict(run_id=folder.name,clips=[{k:r[k] for k in ('clip_id','site','source_clip')} for r in rows])

    @api.get('/clips/{run}/{clip_id}')
    def clip(run: str,clip_id: str,session: str='primary'):
        path,row=invoke(study.media_clip,root,run,clip_id)
        fingerprint=study.sha(path); meta=metadata(str(path),fingerprint)
        annotations=invoke(study.protocol_read,root,run,clip_id,session)
        boxes=invoke(proposals,root,run,row,meta['pts_s'])
        return dict(**meta,clip_id=clip_id,site=row['site'],source_clip=row['source_clip'],source_sha256=fingerprint,
            session=session,annotations=annotations,continuity=study.continuity(annotations['clocks']),
            detector_available=bool(boxes),proposal_boxes=boxes,
            detector_note='Saved tracked boxes, aligned by excerpt playback offsets; not raw detector evaluation. Confidence unavailable in this export. Verify alignment visually.' if boxes else
            'No detector output for this clip. You can annotate every rider manually.')

    @api.put('/clips/{run}/{clip_id}/{session}')
    def save(run: str,clip_id: str,session: str,body: dict):
        path,_=invoke(study.media_clip,root,run,clip_id); fingerprint=study.sha(path)
        return invoke(study.protocol_save,root,run,clip_id,session,body,metadata(str(path),fingerprint),fingerprint)

    @api.get('/clips/{run}/{clip_id}/frames/{index}.png')
    def image(run: str,clip_id: str,index: int):
        path,_=invoke(study.media_clip,root,run,clip_id);meta=metadata(str(path),study.sha(path))
        if not 0<=index<len(meta['pts_s']):raise HTTPException(404,'Frame outside source')
        dest=Path(cache)/'protocol'/study.identifier(run)/study.identifier(clip_id)/(str(index)+'.png')
        return FileResponse(invoke(study.frame,path,index,dest),media_type='image/png')

    @api.get('/export/{run}/{clip_id}/{session}')
    def export(run: str,clip_id: str,session: str):
        path,_=invoke(study.media_clip,root,run,clip_id)
        annotations=invoke(study.protocol_read,root,run,clip_id,session)
        crossings=[]
        for passage in annotations['passages'].values():
            for c in passage['crossings']:
                crossings.append(dict(c,passage_id=passage['passage_id'],gate_id=passage['gate_id'],
                    reference_point=passage['reference_point'],rider_cluster=passage['rider_cluster'],
                    saw_draft=passage['saw_draft'],annotator=passage['annotator'],ts=passage['ts']))
        return JSONResponse(dict(schema_version=1,source_sha256=study.sha(path),**annotations,
            crossings=crossings,continuity=study.continuity(annotations['clocks']),
            events=study.events(study.protocol_folder(root,run,clip_id)/study.identifier(session))),
            headers={'Content-Disposition':'attachment; filename="timing-annotations.json"'})
    return api
