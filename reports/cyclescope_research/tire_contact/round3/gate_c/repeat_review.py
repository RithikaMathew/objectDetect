"""Publish the blind playback manifest or score returned independent re-marks."""
import json,sys
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT/'b2')]
from dev_guard import load,log
from additions import boot
from evaluate_experiment import speed


def packets():
    merged=sum((json.loads((HERE/f'blind_{i}.json').read_text()) for i in range(3)),[])
    keys=json.loads((HERE/'repeat_scoring_key.json').read_text())
    allow,_=load()
    if any(k['video'] not in allow for k in keys):
        raise PermissionError('Repeat case outside development')
    assert len(merged)==len(keys)==30
    assert {r['case'] for r in merged}=={r['case'] for r in keys}
    assert all(len(row['frames'])==row['end']-row['start']+1 for row in merged)
    for row in merged:
        assert all((HERE/'blind_frames'/row['case']/f'{frame}.jpg').is_file() for frame,pts in row['frames'])
    return {r['case']:r for r in merged},{r['case']:r for r in keys}


def main():
    media,keys=packets()
    if len(sys.argv)==1:
        public=[{k:row[k] for k in ('case','site','line','geometry','size','frames')}
                for row in sorted(media.values(),key=lambda r:r['case'])]
        path=HERE/'blind_review/cases.js'
        path.write_text('window.reviewCases = '+json.dumps(public,separators=(',',':'))+';\n')
        log('C_blind_packet_verified',dict(seed=20261204,cases=30,original_marks_exposed=False),
            [HERE/'repeat_scoring_key.json',path])
        return
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('--exclude',action='append',default=[])
    parser.add_argument('--output',type=Path,default=HERE/'repeat_measurement.json')
    args=parser.parse_args()
    source=args.source
    doc=json.loads(source.read_text())
    references=[]
    grouped={}
    for r in doc['responses']:
        key=r['case']
        if key in args.exclude:
            continue
        a=keys[key]
        row=media[key]
        pts=dict(row['frames'])[r['frame']]
        if len(r['point'])!=2 or not all(np.isfinite(v) and 0<=v<=n for v,n in zip(r['point'],row['size'])):
            raise ValueError('Point outside image')
        if key in grouped:
            raise ValueError('Duplicate repeat case')
        grouped[key]=(r,pts)
        references.append(dict(video=a['video'],frames=r['frame']-a['human_frame'],
                               pixel=float(np.linalg.norm(np.array(r['point'])-a['point']))))
    if not references:
        raise ValueError('No re-marks to score')
    all_pairs={}
    for key in grouped:
        a=keys[key]
        all_pairs.setdefault((a['video'],a['track']),[]).append(key)
    estimates=[]
    for pair in all_pairs.values():
        if len(pair)!=2 or keys[pair[0]]['line']==keys[pair[1]]['line']:
            continue
        marks=[keys[key] for key in pair]
        base=speed(marks,[dict(frame=m['human_frame'],pts=m['human_pts']) for m in marks])
        observed=speed(marks,[dict(frame=grouped[k][0]['frame'],pts=grouped[k][1]) for k in pair])
        if base is not None and observed is not None:
            estimates.append(dict(video=marks[0]['video'],difference_mph=observed-base))
    delta=np.array([r['frames'] for r in references])
    result=dict(n=len(delta),mean_absolute_frames=float(np.mean(abs(delta))),median_absolute_frames=float(np.median(abs(delta))),
                signed_sd_frames=float(np.std(delta,ddof=1)) if len(delta)>1 else None,
                within_1=float(np.mean(abs(delta)<=1)),within_2=float(np.mean(abs(delta)<=2)),
                mean_absolute_frames_ci=boot(references,lambda q:float(np.mean([abs(r['frames']) for r in q]))),
                speed_pairs=estimates)
    prior=json.loads((ROOT/'b1_predictions.json').read_text())
    model_comparison={}
    for method,estimation in prior.items():
        measured=[]
        for key,(r,pts) in grouped.items():
            ref=keys[key]
            candidate=estimation.get(str(ref['mark']))
            if candidate is None:
                continue
            measured.append(dict(video=ref['video'],original=candidate['frame']-ref['human_frame'],
                                 repeat=candidate['frame']-r['frame'],review_difference=r['frame']-ref['human_frame']))
        if measured:
            baseline=np.asarray([r['original'] for r in measured])
            repeat=np.asarray([r['review_difference'] for r in measured])
            # Sensitivity under iid, unbiased click errors and an independent model prediction.
            typical=float(np.mean(baseline**2))
            model_comparison[method]=dict(n=len(measured),
                model_vs_original_mae=float(np.mean(abs(baseline))),
                model_vs_repeat_mae=float(np.mean([abs(r['repeat']) for r in measured])),
                repeat_click_mae=float(np.mean(abs(repeat))),
                model_vs_original_mae_ci=boot(measured,lambda rr:float(np.mean([abs(r['original']) for r in rr]))),
                noise_variance_share_sensitivity=float(np.mean(repeat**2)/(2*typical)) if typical else None)
    result['model_comparison']=model_comparison
    result['noise_sensitivity_assumptions']='Independent unbiased replicate click errors with equal variance; diagnostic only, not an identified share.'
    if estimates:
        result['speed_mae']=float(np.mean([abs(r['difference_mph']) for r in estimates]))
        result['speed_mae_ci']=boot(estimates,lambda q:float(np.mean([abs(r['difference_mph']) for r in q])))
    result['excluded_cases']=args.exclude
    result['unsubmitted_cases']=sorted(set(keys)-{r['case'] for r in doc['responses']})
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    log('C_repeat_measurement',dict(seed=20261204,n=len(delta),excluded_cases=args.exclude),[source,HERE/'repeat_scoring_key.json'])


if __name__=='__main__':
    main()
