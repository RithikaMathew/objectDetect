"""Assemble Gate B0b tables and plots; all inputs are guarded development outputs."""
import csv
import json
from collections import Counter,defaultdict
import os

from dev_guard import HERE,load,log
os.environ.setdefault('MPLCONFIGDIR',str(HERE/'matplotlib_cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

SEED=20261204


def read(name):
    return json.loads((HERE/name).read_text())


def csv_rows(name):
    with (HERE/name).open() as stream:
        return list(csv.DictReader(stream))


def avg_ci(pairs):
    groups=defaultdict(list)
    for video,value in pairs:
        groups[video].append(value)
    if not groups:
        return None
    arrays=list(groups.values())
    sizes=np.array([len(a) for a in arrays])
    totals=np.array([sum(a) for a in arrays])
    rng=np.random.default_rng(SEED)
    indexes=rng.integers(len(arrays),size=(2000,len(arrays)))
    bounds=np.quantile(totals[indexes].sum(axis=1)/sizes[indexes].sum(axis=1),[.025,.975])
    return dict(n=int(sum(sizes)),mean=float(sum(totals)/sum(sizes)),interval=bounds.tolist())


def fmt(stat):
    if stat is None:
        return '—'
    a,b=stat['interval']
    return f'{stat["mean"]:.2f} [{a:.2f}, {b:.2f}]'


def methodfmt(item,key,ci):
    x=item[key]
    return fmt(dict(mean=x['mae'],interval=item[ci])) if x['n'] else '—'


def medrange(items):
    if not items:
        return '0 available'
    low,med,high=np.quantile(items,[.25,.5,.75])
    return f'{med:.2f} [{low:.2f}, {high:.2f}], n={len(items)}'


def main():
    allowed,marks=load()
    records={r['id']:r for r in marks}
    ids=set(records)
    distance=csv_rows('box_distances_b0b.csv')
    back=csv_rows('masked_backtest_b0b.csv')
    recovery=read('trajectory_shift.json')
    predictions=read('trajectory_scored_predictions.json')['after']
    comparison=read('trajectory_comparison.json')
    choices=read('trajectory_limits.json')
    diag=sum((read(f'diag_{i}.json') for i in range(3)),[])
    if any(int(r['mark']) not in ids or r['video'] not in allowed for r in [*distance,*back]):
        raise PermissionError('Audit row outside development allowlist')
    if any(r['mark'] not in ids for r in diag):
        raise PermissionError('Diagnostic row outside development allowlist')
    files=('box_distances_b0b.csv','masked_backtest_b0b.csv','trajectory_comparison.json',
           'trajectory_shift.json','trajectory_limits.json','diag_0.json','diag_1.json','diag_2.json')
    log('B0b_report',dict(seed=SEED,bootstrap_draws=2000),[HERE/n for n in files])
    lines=['## Gate B0b — detected-box trajectory recovery','',
           '**Development, exploratory.** All runs use the frozen video folds and the development allowlist. '
           'The holdout remained sealed. Official coverage keeps all 251 eligible marks in the denominator. '
           'A mark without a usable original or projected box routes to human review.',
           '',
           '### Distance to observed boxes',
           '',
           'Boxes were linked to non-coasted detector observations using their saved position and size. '
           'The fit excludes manual keyframes, propagated boxes and coasts. Some tracks have no surviving detector observations. '
           'Before and after are strictly relative to the saved click frame and used for diagnosis only.',
           '',
           '| Site | Original missing-crop reason | Marks | Same-frame detected box | Frames to previous box, median [IQR] | Frames to next box, median [IQR] |',
           '| --- | --- | ---: | ---: | --- | --- |']
    strata=defaultdict(list)
    for r in distance:
        strata[r['site'],r['reason']].append(r)
    for (site,reason),group in sorted(strata.items()):
        lines.append(f'| {site} | {reason.replace("_"," ")} | {len(group)} | '
                      f'{sum(r["observed_at_click"]=="True" for r in group)} | '
                      f'{medrange([int(r["before"]) for r in group if r["before"]])} | '
                      f'{medrange([int(r["after"]) for r in group if r["after"]])} |')
    lines.extend(['','[Per-mark distances and observed sizes](box_distances_b0b.csv)',
                  '', '### Masked-box backtest',
                  '',
                  'Robust linear and quadratic fits use all remaining detected boxes to estimate bottom center, width and height. '
                  'The masking experiment hides observations within the stated radius around the click. The one-sided cases also discard '
                  'all observations on the opposite side. Known clicks and masked boxes provide scoring targets.',
                  '',
                  'The order and horizon for each validation fold were selected on the other video folds using coverage-aware loss '
                  '(eight-frame penalty for a missing, over-limit or wrong-sided proposal). Interpolation caps measure the full span '
                  'between supporting boxes. Extrapolation caps measure distance from the last supporting box. '
                  'A nominal prediction width combines robust line-normal scatter and fit leverage divided by crossing velocity. '
                  'This width is a diagnostic approximation and has not been calibrated as crossing-time coverage.',
                  '',
                  '| Fold | Interpolation order / cap | Past-only order / cap | Future-only order / cap |',
                  '| --- | --- | --- | --- |'])
    for fold,model in choices.items():
        lines.append(f'| {fold} | '+' | '.join(f'{s["order"]} / {s["cap"]} frames' for s in model.values())+' |')
    lines.extend(['','The following table uses each held-out development fold’s chosen order. Box projection is scored wherever the fit exists. '
                  'Crossing error for the fits requires the selected support side and horizon. Smooth9 uses its original bracketing rule. '
                  'Intervals resample whole videos.',
                  '',
                  '| Mask | Radius | Box center px MAE [95% CI] | Center error / box diagonal [95% CI] | Box size px MAE [95% CI] | Unshifted crossing count / total, MAE [95% CI] | Shifted crossing count / total, MAE [95% CI] | Smooth9 count / total, MAE [95% CI] |',
                  '| --- | ---: | ---: | ---: | ---: | --- | --- | --- |'])
    back_summary=[]
    for mode in ('both','past','future'):
        for radius in (5,10,20,30):
            group=[r for r in back if r['mode']==mode and int(r['radius'])==radius]
            smooth=[r for r in group if r['method']=='smooth9']
            if not smooth:
                continue
            chosen=[r for r in group if r['method'].startswith(str(choices[r['fold']][mode]['order'])+'_')]
            plain=[r for r in chosen if r['method'].endswith('_plain')]
            shifted=[r for r in chosen if r['method'].endswith('_shift')]
            center=avg_ci([(r['video'],float(r['px'])) for r in plain if r['px']])
            fraction=avg_ci([(r['video'],float(r['fraction'])) for r in plain if r['fraction']])
            size=avg_ci([(r['video'],float(r['size_px'])) for r in plain if r['size_px']])
            variants=[avg_ci([(r['video'],abs(float(r['frame_error']))) for r in rr
                              if r['frame_error'] and (rr is smooth or r['selected']=='True')])
                      for rr in (plain,shifted,smooth)]
            cells=[f'{s["n"] if s else 0}/{len(smooth)}, {fmt(s)}' for s in variants]
            lines.append(f'| {mode} | {radius} | {fmt(center)} | {fmt(fraction)} | {fmt(size)} | '+' | '.join(cells)+' |')
            back_summary.append(dict(mode=mode,radius=radius,total=len(smooth),box_center=center,box_fraction=fraction,
                                     box_size=size,plain=variants[0],shift=variants[1],smooth9=variants[2]))
    (HERE/'masked_backtest_summary.json').write_text(json.dumps(back_summary,indent=2)+'\n')
    lines.extend(['','[Backtest CSV for each order and mask](masked_backtest_b0b.csv)',
                  '', '### Previously unsupported marks',
                  '',f'Coverage of at least one official proposal rose from **{comparison["original_union"]}/251 to {comparison["post_union"]}/251**. '
                  'Both counts require original or fitted box support. The fixed line strip is therefore evaluated within the same operating policy. '
                  'Original predictions were retained for originally supported marks.',
                  '', 'The before/after models reused their original fold training sets and evaluated new trajectory crops only on the corresponding validation videos. '
                  'Pose reused the frozen neural checkpoint for each video fold. No neural training was repeated here. '
                  'Convex variability below uses 12 training-video resamples and fixed held-out development folds. '
                  'Validation MAE intervals separately resample video groups.',
                  ''])
    for population,key in [('All eligible, original support','before'),('All eligible, original or fitted support','after'),
                           ('Previously missing 59 eligible marks','missing'),('Common proposals after fitting','common')]:
        lines.extend([f'#### {population}','',
            '| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 | Rider speed pairs | Speed MAE [95% CI], mph |',
            '| --- | ---: | ---: | ---: | ---: | ---: |'])
        for method,v in comparison[key].items():
            f,s=v['frames'],v['speed']
            within=f'{f["within_2"]:.1%}' if f['n'] else '—'
            lines.append(f'| {method} | {f["n"]}/{f["eligible"]} | {methodfmt(v,"frames","frame_mae_ci")} | '
                         f'{within} | {s["n"]} | {methodfmt(v,"speed","speed_mae_ci")} |')
        lines.append('')
    for name,v in comparison['learned_resampling'].items():
        if v['mae_range']:
            a,b=v['mae_range']
            lo,hi=v['predictions_range']
            lines.append(f'- {name} training-video resample range: {a:.2f}–{b:.2f} frames MAE, '
                         f'SD {v["mae_sd"]:.2f}, {lo}–{hi} proposals.')
    case_rows=[]
    reason_map={int(r['mark']):r for r in distance}
    for key,q in recovery.items():
        key=int(key)
        r=records[key]
        case_rows.append(dict(mark=key,video=r['video'],site=r['site'],reason=reason_map[key]['reason'],
            support=q['mode'],gap_frames=q['gap'],fit_residual_px=q['residual'],crossing_interval_width_frames=q['interval_width'],
            frame_error=q['frame']-r['human_frame']))
    with (HERE/'trajectory_scored_cases.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(case_rows[0]))
        writer.writeheader()
        writer.writerows(case_rows)
    lines.extend(['','| Recovered support | Fitted cases | Gap, median [IQR] | Fit residual px, median [IQR] | Crossing interval width frames, median [IQR] | Frame MAE [95% CI] |',
                  '| --- | ---: | --- | --- | --- | --- |'])
    for name in ('both','past','future'):
        group=[r for r in case_rows if r['support']==name]
        lines.append(f'| {name} | {len(group)} | {medrange([r["gap_frames"] for r in group])} | '
                     f'{medrange([r["fit_residual_px"] for r in group])} | '
                     f'{medrange([r["crossing_interval_width_frames"] for r in group])} | '
                     f'{fmt(avg_ci([(r["video"],abs(r["frame_error"])) for r in group]))} |')
    lines.extend(['','[Fitted cases, support and intervals](trajectory_scored_cases.csv) · [Error by gap](trajectory_gap_error.png)',
                  '', '#### Missing anchors and long gaps',''])
    for reason in ('other_no_crossing_anchor','track_gap'):
        cases=[r for r in case_rows if r['reason']==reason]
        total=sum(r['reason']==reason for r in distance)
        rendered=', '.join(f'#{r["mark"]} ({r["gap_frames"]:.1f}-frame support, {r["frame_error"]:+.2f}-frame error)' for r in cases)
        lines.append(f'- {reason.replace("_"," ")}: {len(cases)}/{total} fitted proposals. {rendered}.')
    lines.extend(['','For missing anchors, the trajectory provided seven geometry-derived windows. Two remaining tracks have only manually '
                  'propagated boxes and one has detected boxes but no supported root. Of the three long-gap cases, '
                  'one proposal actually used the longer interpolation limit. The other localized by one-sided extrapolation. '
                  'Neither long-gap proposal was within two frames.',
                  '', '### Why the base detector found no box near the click',''])
    detected=[d for d in diag if d['status']=='ok']
    variants=Counter(name for d in detected for name,boxes in d['variants'].items() if boxes)
    sizes=[reason_map[d['mark']]['median_height'] for d in detected if reason_map[d['mark']]['median_height']]
    sizes=[float(h) for h in sizes]
    bysite=Counter(records[d['mark']]['site'] for d in detected)
    directions=Counter(reason_map[d['mark']]['direction'] for d in detected)
    lines.extend([f'All {len(detected)} misses decoded at the saved frame. '
                  f'Site counts were {", ".join(f"{k} {v}" for k,v in sorted(bysite.items()))}. '
                  f'Directions were {", ".join(f"{k.replace(chr(95)," ")} {v}" for k,v in sorted(directions.items()))}. '
                  f'{sum(d["edge_distance_px"]<=24 for d in detected)} clicks were within 24 pixels of the image edge. '
                  f'Detected track heights where available were {medrange(sizes)} pixels. '
                  f'Whole-frame intensity was {medrange([r["frame_luma"] for r in detected])} on a 0–255 scale. '
                  f'Click-neighborhood intensity was {medrange([r["local_luma"] for r in detected])}.',
                  '', '| Diagnostic detector | Nearby candidate / misses |','| --- | ---: |'])
    for config,label in [('v3_low','RT-DETR v3, 0.05 full-frame'),('v3_tiled','RT-DETR v3, 0.05 overlapping tiles'),
                         ('v2_low','RT-DETR v2, 0.05 full-frame'),('night_low','RT-DETR v4 night, 0.05 full-frame')]:
        lines.append(f'| {label} | {variants[config]}/{len(detected)} |')
    unique=sum(any(d['variants'].values()) for d in detected)
    lines.extend(['',f'The sweep found a nearby candidate for {unique}/{len(detected)} misses across the variants. '
                  'These are click-conditioned candidate counts. Low confidence and nearby competing riders can yield incorrect boxes. '
                  'The image sample shows several border-clipped cyclists in daylight as well as nighttime examples with shadow or glare. '
                  'Small or distant riders and occlusion cannot be isolated from these observations. Adjacent-frame tracks support some cases, '
                  'but the saved frame detector can fail before the tracker has a viable box.',
                  '', '[Diagnostic image sample](detector_failure_sample.jpg) · [Full detector arrays](diag_0.json), [shard 2](diag_1.json), [shard 3](diag_2.json)',
                  '', '### Gate B0b decision',
                  '', 'The recovered estimates justify a separate low-confidence review queue. The availability gain comes with higher timing error. '
                  'The current evidence does not justify automatic acceptance or resolve the training-data question.',
                  '', 'Gate B0b stops here. Task 2 remains pending.'])
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for name in ('both','past','future'):
        group=[r for r in case_rows if r['support']==name]
        axes[0].scatter([r['gap_frames'] for r in group],[abs(r['frame_error']) for r in group],label=name)
    for method,data in predictions.items():
        group=[(q['gap'],abs(data[str(k)]['frame']-records[int(k)]['human_frame'])) for k,q in recovery.items() if str(k) in data]
        axes[1].scatter([a for a,b in group],[b for a,b in group],label=method,alpha=.55)
    for ax,title in zip(axes,('Shifted trajectory by support type','Methods on recovered trajectories')):
        ax.axhline(2,color='gray',linestyle=':')
        ax.set(xlabel='Support gap or extrapolation (frames)',ylabel='Absolute timing error (frames)',title=title)
        ax.legend()
    fig.suptitle('Development, exploratory')
    fig.tight_layout()
    fig.savefig(HERE/'trajectory_gap_error.png',dpi=150)
    plt.close(fig)
    report=HERE/'ROUND3.md'
    previous=report.read_text().split('\n## Gate B0b —',1)[0].rstrip()
    previous=previous.replace('# Round 3 — Gate B0\n','# Round 3\n\n## Gate B0\n',1)
    report.write_text(previous+'\n\n'+'\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
