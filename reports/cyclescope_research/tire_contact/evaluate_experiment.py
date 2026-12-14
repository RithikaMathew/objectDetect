"""Fit development folds, freeze the policy, and score held-out videos once."""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
import math

import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import median_filter
from scipy.optimize import minimize
from scipy.special import expit

from prepare_experiment import CFG, OUT, ROOT, supported_crossing, write_json


def read(name):
    return json.loads((OUT/name).read_text())


def describe(errors, limits):
    values=np.asarray(errors,float)
    if not len(values):
        return {'n':0}
    result=dict(n=len(values),bias=float(values.mean()),mae=float(abs(values).mean()),
                medae=float(np.median(abs(values))),rmse=float(np.sqrt(np.mean(values**2))))
    result.update({f'within_{limit}':float(np.mean(abs(values)<=limit)) for limit in limits})
    return result


def features(images, masks):
    descriptors=[]
    for image,mask in zip(images,masks):
        grey=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
        scale=cv2.resize(grey,(12,12),interpolation=cv2.INTER_AREA).astype(float)/255
        geometry=cv2.resize(mask,(8,8),interpolation=cv2.INTER_AREA).astype(float)/255
        gx=cv2.Sobel(grey,cv2.CV_32F,1,0)
        gy=cv2.Sobel(grey,cv2.CV_32F,0,1)
        edge=cv2.resize(cv2.magnitude(gx,gy),(12,12),interpolation=cv2.INTER_AREA)/255
        descriptors.append(np.r_[scale.ravel(),geometry.ravel(),edge.ravel(),1])
    return np.asarray(descriptors)


def fit_classifier(x,y,l2):
    if len(set(y))<2:
        raise ValueError('Classifier requires both before and after labels in development')
    weight=np.where(y==1,0.5/y.sum(),0.5/(len(y)-y.sum()))
    def loss(w):
        z=x@w
        value=np.dot(weight,np.logaddexp(0,z)-y*z)+.5*l2*np.dot(w[:-1],w[:-1])
        grad=x.T@(weight*(expit(z)-y))
        grad[:-1]+=l2*w[:-1]
        return value,grad
    return minimize(loss,np.zeros(x.shape[1]),jac=True,method='L-BFGS-B',options={'maxiter':150}).x


def classifier_predictions(samples, probability):
    grouped=defaultdict(list)
    for row,p in zip(samples,probability):
        grouped[row['mark']].append((row['frame'],row['pts'],p,row['box_origin']))
    result={}
    for key,rows in grouped.items():
        rows.sort()
        if len(rows)<5:
            continue
        frames=np.array([r[0] for r in rows])
        raw=np.array([r[2] for r in rows])
        values=median_filter(raw,size=3,mode='nearest')
        # A direction reversal or multiple up-crossings is an abstention.
        if np.median(values[-3:])<=np.median(values[:3]):
            continue
        frame,gap=supported_crossing(frames,values-.5,1,gap_limit=3)
        if frame is None:
            continue
        left=max(i for i,f in enumerate(frames) if f<=frame)
        right=min(left+1,len(rows)-1)
        a,b=rows[left],rows[right]
        pts=(a[1]+(frame-a[0])/(b[0]-a[0])*(b[1]-a[1])
             if a[1] is not None and b[1] is not None and b[0]>a[0] else None)
        residual=float(np.median(abs(values-raw)))
        strength=float(np.quantile(values,.9)-np.quantile(values,.1))
        estimated=sum(r[3]!='saved' for r in (a,b))
        score=strength/(gap*(1+5*residual+estimated*.25))
        result[key]=dict(frame=frame,pts=pts,score=score,bracket=gap,residual=residual)
    return result


def get_model_data(rows):
    samples=read('crop_samples.json')
    with np.load(OUT/'crops.npz') as data:
        x=features(data['images'],data['masks'])
    metadata=[rows[s['mark']] for s in samples]
    split=np.array([m['split'] for m in metadata])
    fold=np.array([m['fold'] if m['fold'] is not None else -1 for m in metadata])
    diff=np.array([s['frame']-m['human_frame'] for m,s in zip(metadata,samples)])
    eligible=abs(diff)>CFG['label_exclusion_frames']
    return samples,x,split,fold,eligible,(diff>0).astype(float)


def usable(pred):
    return pred is not None and pred.get('frame') is not None


def adjust_scores(rows,predictions):
    """Penalize edited identity and suppress internally inconsistent proposals."""
    grouped=defaultdict(list)
    for row in rows:
        pred=predictions.get(row['id'])
        if usable(pred):
            if row['category'] in ('merged','reidentified'):
                pred['score']*=.8
            grouped[row['video'],row['track']].append((row,pred))
    for group in grouped.values():
        if len(group)!=2 or any(row.get('anchor') is None for row,_ in group):
            continue
        (a,x),(b,y)=group
        if (b['anchor']-a['anchor'])*(y['frame']-x['frame'])<=0:
            x['score']=y['score']=0.
            x['order_check']=y['order_check']='inconsistent_or_tied'
    return predictions


def paired_rows(rows,predictions):
    return [(row,predictions[row['id']]) for row in rows if usable(predictions.get(row['id']))]


def frame_summary(rows,predictions):
    pairs=paired_rows(rows,predictions)
    return dict(eligible=len(rows),coverage=len(pairs)/len(rows) if rows else None,
                **describe([p['frame']-r['human_frame'] for r,p in pairs],(1,2,3)))


def objective(rows,predictions):
    # Penalize exclusions so an extremely selective estimator cannot win on MAE alone.
    if not rows:
        return math.inf
    return float(np.mean([min(abs(predictions[r['id']]['frame']-r['human_frame']),24)
                          if usable(predictions.get(r['id'])) else 24 for r in rows]))


def speed(marks,predictions):
    if not all(usable(p) for p in predictions):
        return None
    clocks=[p.get('pts') for p in predictions]
    frames=[p['frame'] for p in predictions]
    # Do not mix clock bases within a pair.
    duration=abs(clocks[1]-clocks[0]) if all(t is not None for t in clocks) else abs(frames[1]-frames[0])/marks[0]['fps']
    return marks[0]['distance_ft']*3600/(5280*duration) if duration>1/marks[0]['fps'] else None


def speed_rows(rows,predictions,threshold=None):
    groups=defaultdict(list)
    for r in rows:
        groups[r['video'],r['track']].append(r)
    output=[]
    for group in groups.values():
        if len(group)!=2 or len({r['line'] for r in group})!=2:
            continue
        human=[dict(frame=r['human_frame'],pts=r['human_pts']) for r in group]
        reference=speed(group,human)
        if reference is None:
            continue
        model=[predictions.get(r['id']) for r in group]
        auto=speed(group,model)
        accepted=[usable(p) and threshold is not None and p['score']>=threshold for p in model]
        blended=[p if a else h for p,h,a in zip(model,human,accepted)]
        mix=speed(group,blended) if threshold is not None else None
        output.append(dict(site=group[0]['site'],video=group[0]['video'],track=group[0]['track'],
                           human=reference,automatic=auto,hybrid=mix,marks_skipped=sum(accepted)))
    return output


def triage(rows,predictions,threshold):
    count=Counter()
    for row in rows:
        p=predictions.get(row['id'])
        if not usable(p):
            count['unpredicted']+=1
            continue
        correct=abs(p['frame']-row['human_frame'])<=CFG['accept_frame_error']
        accept=threshold is not None and p['score']>=threshold
        count[('accepted_' if accept else 'rejected_')+('correct' if correct else 'wrong')]+=1
    accepted=count['accepted_correct']+count['accepted_wrong']
    return dict(**{k:count[k] for k in ('accepted_correct','accepted_wrong','rejected_correct','rejected_wrong','unpredicted')},
                coverage=accepted/len(rows) if rows else None,
                accepted_within_2=count['accepted_correct']/accepted if accepted else None)


def policies(rows,predictions):
    candidates=sorted({p['score'] for r,p in paired_rows(rows,predictions) if p['score']>0})
    accepted=[(thr,triage(rows,predictions,thr)) for thr in candidates]
    operating={}
    for target in CFG['development_targets']:
        valid=[(t,stats) for t,stats in accepted
               if stats['accepted_correct']+stats['accepted_wrong']>=CFG['minimum_accepted_dev_crossings']
               and stats['accepted_within_2']>=target]
        best=max(valid,key=lambda item:item[1]['coverage']) if valid else (None,None)
        operating[str(target)]=dict(threshold=best[0],development=best[1])
    risk_grid=[float(x) for x in np.quantile(candidates,np.linspace(0,1,11))] if candidates else []
    return operating,risk_grid


def group_audit(speeds):
    names={'Pleasant Hill Path':'Pleasant Hill','Rinehart Path':'Rinehart/CST','West Orange Path':'West Orange/Park'}
    source=ROOT/'vision3/best/test_colonial/exp_results/speed_reference_readiness_20261023/all_reference_records.csv'
    with source.open() as stream:
        excel=list(csv.DictReader(stream))
    result={}
    fig,axes=plt.subplots(1,len(names),figsize=(12,3.5),sharey=True)
    for (site,label),axis in zip(names.items(),axes):
        reference=[float(r['recomputed_mph']) for r in excel if r['street']==label and r['facility']=='Path']
        subset=[r for r in speeds if r['site']==site]
        hist=dict()
        speed_sets={'Excel': reference}
        for method in ('human','automatic','hybrid'):
            values=[r[method] for r in subset if r[method] is not None]
            speed_sets[method]=values
            hist[method]=dict(n=len(values),mean=float(np.mean(values)) if values else None,
                              median=float(np.median(values)) if values else None)
        combined=[v for values in speed_sets.values() for v in values]
        if combined:
            bins=np.histogram_bin_edges(combined,bins=12)
            for method,values in speed_sets.items():
                if values:
                    axis.hist(values,bins=bins,weights=np.full(len(values),1/len(values)),
                              histtype='step',label=f'{method} (N={len(values)})')
            axis.legend(fontsize='small')
        axis.set(title=site,xlabel='mph')
        result[site]=dict(excel=dict(n=len(reference),mean=float(np.mean(reference)) if reference else None,
                                     median=float(np.median(reference)) if reference else None),**hist)
    axes[0].set_ylabel('Share of sample')
    fig.suptitle('Site-level speed distributions (unmatched recording windows)')
    fig.tight_layout()
    fig.savefig(OUT/'excel_speed_distributions.png',dpi=150,bbox_inches='tight')
    plt.close(fig)
    return dict(sites=result,scope='Site-only descriptive comparison. Workbook rows lack video identifiers and recording windows; matched-window CI and equivalence are unavailable.')


def video_ci(speeds, key):
    grouped=defaultdict(list)
    for p in speeds:
        if p[key] is not None:
            grouped[p['video']].append(p[key]-p['human'])
    if len(grouped)<2:
        return None
    arrays=list(grouped.values())
    rng=np.random.default_rng(CFG['seed'])
    draws=[np.mean([e for i in rng.integers(len(arrays),size=len(arrays)) for e in arrays[i]])
           for _ in range(CFG['bootstrap_iterations'])]
    return np.quantile(draws,[.025,.975]).tolist()


def make_figures(rows,models,speeds,risk):
    fig,ax=plt.subplots()
    for method,predictions in models.items():
        errors=[p['frame']-r['human_frame'] for r,p in paired_rows(rows,predictions)]
        if errors:
            ax.hist(errors,bins=25,histtype='step',label=method)
    ax.set(xlabel='Automatic minus human (frames)',ylabel='Crossings')
    ax.legend()
    fig.savefig(OUT/'frame_error_histogram.png',dpi=150,bbox_inches='tight')
    plt.close(fig)

    fig,axes=plt.subplots(1,3,figsize=(12,4))
    for col in ('automatic','hybrid'):
        pairs=[p for p in speeds if p[col] is not None]
        a=np.array([p['human'] for p in pairs])
        b=np.array([p[col] for p in pairs])
        if not len(a):
            continue
        axes[0].scatter(a,b,label=col,alpha=.6)
        axes[1].scatter((a+b)/2,b-a,label=col,alpha=.6)
        axes[2].scatter(a,abs(b-a),label=col,alpha=.6)
        if len(a)>1:
            for level in (np.mean(b-a),np.mean(b-a)-1.96*np.std(b-a,ddof=1),np.mean(b-a)+1.96*np.std(b-a,ddof=1)):
                axes[1].axhline(level,linewidth=.7,linestyle=':')
    lo,hi=axes[0].get_xlim()
    axes[0].plot([lo,hi],[lo,hi],color='gray',linewidth=1)
    axes[0].set(xlabel='Human mph',ylabel='Estimated mph')
    axes[1].set(xlabel='Pair average mph',ylabel='Estimated minus human mph')
    axes[2].set(xlabel='Human mph',ylabel='Absolute error mph')
    for ax in axes:
        if ax.get_legend_handles_labels()[0]:
            ax.legend()
    fig.tight_layout()
    fig.savefig(OUT/'rider_speed_validation.png',dpi=150,bbox_inches='tight')
    plt.close(fig)

    fig,ax=plt.subplots()
    points=[(x['coverage'],1-x['accepted_within_2']) for x in risk if x['accepted_within_2'] is not None]
    if points:
        ax.plot(*zip(*points),marker='o')
    ax.set(xlabel='Accepted fraction of eligible marks',ylabel='Fraction outside ±2 frames among accepted',xlim=(0,1),ylim=(0,1))
    fig.savefig(OUT/'risk_coverage.png',dpi=150,bbox_inches='tight')
    plt.close(fig)


def main():
    if (OUT/'heldout_results.json').exists():
        raise SystemExit('Held-out scores already exist. Preserve the frozen result.')
    records=read('experiment_marks.json')
    eligible=[r for r in records if r['line'] is not None and not r['duplicate_line']]
    dev=[r for r in eligible if r['split']=='development']
    test=[r for r in eligible if r['split']=='test']
    baseline={}
    for method in ('box',*(f'smooth{w}' for w in CFG['smoothing_windows'])):
        baseline[method]=adjust_scores(eligible,{r['id']:dict(r['predictions'][method]) for r in eligible if method in r['predictions']})

    samples,x,split,fold,usable_label,y=get_model_data(records)
    available={s['mark'] for s in samples}
    dev_video=[r for r in dev if r['id'] in available]
    cross_validation={}
    for l2 in CFG['classifier_l2']:
        predicted={}
        for f in range(CFG['folds']):
            train=(split=='development') & (fold!=f) & usable_label
            valid=(split=='development') & (fold==f)
            w=fit_classifier(x[train],y[train],l2)
            selected=[s for s,keep in zip(samples,valid) if keep]
            predicted.update(classifier_predictions(selected,expit(x[valid]@w)))
        cross_validation[l2]=adjust_scores(dev_video,predicted)

    baseline_penalty={k:objective(dev,v) for k,v in baseline.items()}
    best=min(baseline_penalty,key=baseline_penalty.get)
    l2=min(cross_validation,key=lambda p:objective(dev_video,cross_validation[p]))
    a_penalty=objective(dev_video,cross_validation[l2])
    common_baseline=objective(dev_video,baseline[best])
    pose = read('pose_development.json')
    pose_dev = adjust_scores(dev_video, {int(key): value for key, value in pose['predictions'].items()})
    common_losses = {best: common_baseline, 'classifier_a': a_penalty,
                     'pose_b': objective(dev_video, pose_dev)}
    winner = min(common_losses, key=common_losses.get)
    print('Development-only matched losses:', common_losses, flush=True)
    dev_predictions = {best: baseline[best], 'classifier_a': cross_validation[l2], 'pose_b': pose_dev}[winner]
    calibration_rows = dev if winner == best else dev_video
    operating,risk_grid=policies(calibration_rows,dev_predictions)
    chosen=operating['0.95']['threshold']
    freeze=dict(frozen_utc=datetime.now(timezone.utc).isoformat(),baseline_development_loss=baseline_penalty,
                classifier_development_loss={str(k):objective(dev_video,p) for k,p in cross_validation.items()},
                matched_development_losses=common_losses,chosen_baseline=best,chosen_l2=l2,
                chosen_policy_model=winner,targets=operating,threshold=chosen,
                risk_thresholds=risk_grid,development_crossings=len(dev),development_video_model_crossings=len(dev_video),
                scope='Development-only selection. Test held out by video.')
    write_json('frozen_policy.json',freeze)

    train=(split=='development') & usable_label
    evaluate=split=='test'
    w=fit_classifier(x[train],y[train],l2)
    np.save(OUT/'classifier_a_weights.npy',w)
    a_test=adjust_scores(test,classifier_predictions([s for s,keep in zip(samples,evaluate) if keep],expit(x[evaluate]@w)))
    from ultralytics import YOLO
    from pose_experiment import predictions as pose_predictions
    heldout_samples = [s for s,selected in zip(samples,evaluate) if selected]
    with np.load(OUT/'crops.npz') as crops:
        heldout_images = crops['images'][evaluate]
    pose_model = YOLO(str(OUT/'pose_fold0_last.pt'))
    pose_test = adjust_scores(test, pose_predictions(pose_model, heldout_samples, heldout_images,
                             {r['id']: r for r in test}, 'cpu'))
    models={**baseline,'classifier_a':a_test,'pose_b':pose_test}
    test_video=[r for r in test if r['id'] in available]
    site_keys=sorted({r['site'] for r in test})
    result=dict(test_videos=len({r['video'] for r in test}),test_crossings=len(test),pixel_eligible=len(test_video),
                frame={key:{'overall':frame_summary(test,p),'pixel_subset':frame_summary(test_video,p),
                            'by_site':{site:frame_summary([r for r in test if r['site']==site],p) for site in site_keys},
                            'by_line':{str(i+1):frame_summary([r for r in test if r['line']==i],p) for i in (0,1)}}
                       for key,p in models.items()})
    selected=models[winner]
    scores=speed_rows(test,selected,chosen)
    # With no development-qualified acceptance threshold, all cases remain human.
    if chosen is None:
        for score in scores:
            score['hybrid']=score['human']
    result['speed_methods']={}
    for label,predictions in models.items():
        pairs=speed_rows(test,predictions)
        result['speed_methods'][label]={'reference_pairs':len(pairs),
            'overall':describe([p['automatic']-p['human'] for p in pairs if p['automatic'] is not None],(1,2)),
            'by_site':{site:describe([p['automatic']-p['human'] for p in pairs
                                     if p['site']==site and p['automatic'] is not None],(1,2)) for site in site_keys}}
    result['policy']=dict(model=winner,triage=triage(test,selected,chosen),
                          targets={k:triage(test,selected,item['threshold']) for k,item in operating.items()})
    risk=[]
    for thr in risk_grid:
        pairs=speed_rows(test,selected,thr)
        accepted=[p['frame']-r['human_frame'] for r,p in paired_rows(test,selected) if p['score']>=thr]
        risk.append(dict(threshold=thr,**triage(test,selected,thr),
                         accepted_frame_error=describe(accepted,(1,2,3)),
                         fully_accepted_speed_error=describe([p['automatic']-p['human'] for p in pairs
                                                              if p['marks_skipped']==2 and p['automatic'] is not None],(1,2)),
                         hybrid_speed_error=describe([p['hybrid']-p['human'] for p in pairs
                                                     if p['marks_skipped'] and p['hybrid'] is not None],(1,2))))
    result['risk_coverage']=risk
    result['speed']={key:{'overall':describe([p[key]-p['human'] for p in scores if p[key] is not None],(1,2)),
                          'video_bootstrap_bias_95_ci':video_ci(scores,key),
                          'by_site':{site:describe([p[key]-p['human'] for p in scores if p['site']==site and p[key] is not None],(1,2))
                                     for site in site_keys}} for key in ('automatic','hybrid')}
    result['group_excel']=group_audit(scores)
    with (OUT/'heldout_speed_pairs.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(scores[0]) if scores else ['video'])
        writer.writeheader()
        writer.writerows(scores)
    fields=['video','site','track','line','method','label_frame','pred_frame','error_frames','confidence','time_basis']
    with (OUT/'heldout_crossings.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        for method,predictions in models.items():
            for row in test:
                p=predictions.get(row['id'])
                frame=p['frame'] if usable(p) else None
                writer.writerow(dict(video=row['video'],site=row['site'],track=row['track'],line=row['line']+1,method=method,
                                     label_frame=row['human_frame'],pred_frame=frame,
                                     error_frames=frame-row['human_frame'] if frame is not None else None,
                                     confidence=p.get('score') if usable(p) else None,
                                     time_basis=('pts' if p.get('pts') is not None else 'nominal_fps') if usable(p) else 'unavailable'))
    make_figures(test,{'box':models['box'],best:models[best],'classifier_a':a_test,'pose_b':pose_test},scores,risk)
    write_json('heldout_results.json',result)


if __name__=='__main__':
    main()
