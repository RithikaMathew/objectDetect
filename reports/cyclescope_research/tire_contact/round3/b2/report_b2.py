"""Write Gate B2 and a plain-language development summary."""
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log


def read(path):
    return json.loads(path.read_text())


def n(v):
    return '—' if v is None else f'{v:.2f}'


def p(v):
    return '—' if v is None else f'{v:.1%}'


def with_ci(v,bounds,fmt=n):
    if v is None:
        return '—'
    return f'{fmt(v)} [{fmt(bounds[0])}, {fmt(bounds[1])}]' if bounds else fmt(v)


def outcome(g,key,fmt=n):
    t=g[key]
    return with_ci(t['value'],t['ci'],fmt)


def main():
    load()
    a=read(HERE/'additions.json')
    curves=read(HERE/'learning_curves.json')
    design=read(HERE/'design.json')
    if curves['available']!={'pose_b':69,'convex':63}:
        raise SystemExit('Gate B2 requires completion of the frozen curves.')
    log('B2_report',dict(seed=design['seed']),[HERE/n for n in ('additions.json','learning_curves.json','design.json','final_evaluation_design.json')])
    report=[
        '## Gate B2 — learning curves and speed-first analyses',
        '',
        '**Development, exploratory.** All fitting and evaluation use the guarded development folds. The holdout stayed sealed.',
        '',
        '### Reading rules fixed before fitting',
        '',
        '- **Data-limited** requires more than 15% validation MAE improvement from 50% to full training, an interval excluding zero, '
        'and at least 10% predicted improvement from doubling the full training set.',
        '- **Plateau** requires under 5% improvement from 50% to full training and an interval that includes zero. All other results are inconclusive.',
        '- A large train–validation gap can indicate overfitting or high variance. A plateau can also arise from replay-click uncertainty. Repeat clicks were not experimentally collected.',
        '',
        '### Learning curves',
        '',
        'The five sizes sample videos at 10%, 25%, 50%, 75%, and 100% of each outer training fold. '
        'The five subsets at each smaller size are nested within replicate. '
        'Pose uses three seeds across subsets and repeats all three at full size. '
        'The pose schedule uses exactly 400 training mini-batches per fit with identical gradient accumulation (160 label slots per epoch, batch 16, 40 epochs) '
        'with repeated small-set labels. Its checkpoint is pretrained. '
        'The convex frame classifiers use 150 deterministic full-batch updates for each fit. The hybrid ridge fits in closed form. '
        'Task 4 uses the Gate B1 feature sets and frozen priors. The logistic solver and pose budget are standardized across sizes in this sweep, '
        'so the full-size points need not reproduce Gate B1. All intervals resample validation videos and mix the pre-specified subsets or neural seeds.',
        '',
        f'The all-eligible population contains {curves["eligible"]} marks. The detected-box population contains '
        f'{curves["detected_population"]} marks with a matched detector box within two frames of the click. That restriction is used only in scoring. '
        'Missing proposals remain in coverage denominators. Timing MAE is conditional on proposal availability. '
        'Speed MAE uses rider pairs where both crossings produce a speed.',
        '',
        'The speed-acceptance rows apply a fixed score threshold calibrated at 90% precision within ±1 mph '
        'on the other development folds using the previously fitted full-data proposals. '
        'They report the share of reference riders accepted at each size. Thresholds are not refitted at each training size.',
        '',
    ]
    for population,sites in curves['results'].items():
        report.extend([f'#### {population.replace("_"," ").title()}','',
          '| Method | Training fraction | Training videos / marks / crops | Train frame MAE | Validation frame MAE [95% CI] | Within ±2 frames | Predicted / eligible | Speed MAE, mph | Speed-policy coverage / precision |',
          '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
        for method,result in sites['Overall'].items():
            for frac,s in result['validation'].items():
                report.append(f'| {method} | {p(float(frac))} | {s["training_videos"]:.0f} / {s["training_marks"]:.0f} / {s["training_crops"]:.0f} | '
                    f'{n(result["training"][frac]["frame_mae"])} | {outcome(s,"frame_mae")} | {outcome(s,"within_2",p)} | '
                    f'{s["proposed_mean"]:.1f}/{s["eligible_mean"]:.0f} | {outcome(s,"speed_mae")} | {outcome(s,"speed_accept_coverage",p)} / {outcome(s,"speed_accept_precision",p)} |')
        report.extend(['', ' · '.join(f'[{site} curves](b2/curves_{population}_{site.replace(" ","_")}.png)' for site in sites),''])
    report.extend(['[Full metrics, intervals and sample sizes](b2/learning_curves.csv) · [Frozen subset plan](b2/plan.json) · '
       '[Pose Slurm compute log](b2/pose_compute_log.txt) · [Verified pose run records](b2/verified_pose_runs.jsonl)',
       '',
       '#### Is performance data-limited?',
       '',
       'The extrapolation fits a non-increasing power curve to validation MAE versus training video count. '
       'Doubling beyond the observed data is extrapolation. The intervals repeat the fit on the video-bootstrap curves.',
       '',
       '| Population | Method | 50% → 100% improvement [95% CI] | Predicted improvement from doubling [95% CI] | Decision |',
       '| --- | --- | ---: | ---: | --- |'])
    for population,sites in curves['results'].items():
        for method,v in sites['Overall'].items():
            x=v['inference']
            report.append(f'| {population} | {method} | {with_ci(x["change_50_to_100"],x["change_ci"],p)} | '
                          f'{with_ci(x["doubling_gain"],x["doubling_ci"],p)} | {x["verdict"]} |')
    pose=curves['results']['all_eligible']['Overall']['pose_b']['full_pose_seeds']
    if pose:
        formatted=', '.join(f'{seed}: {n(m["frame_mae"])} frames' for seed,m in pose.items())
        report.extend(['',f'At full size, pooled validation pose MAE by seed was {formatted}. '
                       'The smaller-size uncertainty bands mix training-subset and seed variation.'])
    report.extend(['',
       'These results separate the sampled learning trend from visibility and confidence. Conditional timing MAE can move when a larger '
       'training set produces proposals for harder marks. Same-population coverage and speed precision should be read alongside it. '
       'For inconclusive curves, repeat the size comparisons with additional independent video groups, or first stabilize the proposal population.',
       '',
       '### Combined uncertainty versus single signals',
       '',
       'A logistic model combines existing signals, track support and geometry-derived distance to the image edge. Regularization '
       'and normalization are fitted inside nested video folds. The fixed base proposals come from the earlier out-of-fold run, whose '
       'training sets overlap the uncertainty calibration folds. Classification discrimination and selective coverage are development diagnostics.',
       '',
       '| Criterion | Signal | Failure AUROC [95% CI] | AURC [95% CI] | Coverage at 90% target | Coverage at 95% target |',
       '| --- | --- | ---: | ---: | ---: | ---: |'])
    for name,group in a['comparisons'].items():
        for key,policies in group.items():
            if key=='oracle':
                report.append(f'| {name} | Oracle | — | — | {p(policies["0.9"])} | {p(policies["0.95"])} |')
                continue
            scores=a['rank'][name][key]
            report.append(f'| {name} | {key} | {with_ci(scores["auroc"],scores["auroc_ci"])} | '
                          f'{with_ci(scores["aurc"],scores["aurc_ci"])} | {p(policies["0.9"]["coverage"])} | {p(policies["0.95"]["coverage"])} |')
    report.extend(['', '[Combined score and oracle risk–coverage curves](b2/combined_risk.png)', '', '### Speed-first policies',
       '',
       'The tables use only rider pairs with two automatic crossings. To see operational coverage among all reference riders, '
       'divide accepted counts by 124. The acceptance signal is the same nested combined score trained on errors above 1 mph. '
       'At each tolerance, a threshold is calibrated on the other development folds with at least ten accepted calibration pairs. '
       'Targets are calibration targets. Precision below is observed on the evaluation folds.',
       '',
       '| Speed tolerance | Target | Accept correct | Accept wrong | Reject correct | Reject wrong | Coverage [95% CI] | Observed precision [95% CI] |',
       '| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
    counts=('accepted_correct','accepted_wrong','rejected_correct','rejected_wrong')
    for tolerance,policies in a['policies'].items():
        for target,v in policies.items():
            report.append(f'| ±{float(tolerance):g} mph | {p(float(target))} | '+
              ' | '.join(str(v['counts'].get(k,0)) for k in counts)+
              f' | {with_ci(v["coverage"],v["coverage_ci"],p)} | {with_ci(v["precision"],v["precision_ci"],p)} |')
    group=a['group_level']
    report.extend(['','#### Development group speeds','',
                  '| Population | N | Mean mph [95% CI] | Median mph [95% CI] |',
                  '| --- | ---: | ---: | ---: |'])
    for key in ('human_all','human_paired','automatic','bias'):
        g=group[key]
        report.append(f'| {key.replace("_"," ")} | {g["n"]} | {with_ci(g["mean"],g["mean_ci"])} | {with_ci(g["median"],g["median_ci"])} |')
    slope=group['bias_slope']
    report.extend(['',f'The paired bias slope is {with_ci(slope["value"],slope["ci"])} mph of bias per mph of human reference speed. '
                  'A slope against the reference can partly reflect reference error.',
                  '', '[Speed bias by rider speed](b2/speed_bias.png)',
                  '', '### Mean-speed correction from a reviewer sample',
                  '',
                  'For 95 paired automatic riders, the corrected mean subtracts the sampled automatic-minus-human mean error '
                  'from the automatic mean. Equivalently, it uses manual values for the reviewed riders and debiases the remaining automatic values. '
                  'The error below compares against the fully human mean of those same riders. The 29 unpaired riders are outside this correction.',
                  '',
                  'Random review uses 1,200 samples without replacement per size. Nominal intervals bootstrap reviewed videos with a finite-population '
                  'adjustment. The uncertainty-ranked sample is deterministic and can overrepresent difficult cases. Its interval is descriptive '
                  'and does not provide probability-sampling coverage.',
                  '',
                  '| Riders reviewed | Random mean absolute estimate error, mph | Random mean interval width | Ranked absolute estimate error, mph | Ranked nominal width |',
                  '| ---: | ---: | ---: | ---: | ---: |'])
    for r in a['correction']:
        report.append(f'| {r["k"]} | '+(' | '.join(n(r[k]) for k in ('random_mae','random_interval_width','ranked_abs_error','ranked_nominal_width'))
            if r['status']=='ok' else 'Unavailable with 95 paired riders | — | — | —')+' |')
    valid_corrections=[r for r in a['correction'] if r['status']=='ok']
    first=valid_corrections[0]
    baseline=abs(group['bias']['mean'])
    cheaper=next((r for r in valid_corrections if r['random_mae']<baseline),None)
    report.extend(['',
                  f'The uncorrected paired mean absolute error is {n(baseline)} mph. At k={first["k"]}, '
                  f'random review averaged {n(first["random_mae"])} mph corrected error, versus '
                  f'{n(first["ranked_abs_error"])} mph from ranking. '
                  + (f'Random review first improved on the uncorrected mean at k={cheaper["k"]} in this grid.' if cheaper else
                     'Random review did not improve on the uncorrected mean at the sampled budgets.'),
                  '', '[Review correction plot](b2/review_correction.png)',
                  '', '### Image-edge geometry and fitted-support review queue',
                  '',
                  'The line-to-edge distance is the minimum clearance of the physical segment endpoints. Clip evidence requires a matched detected box within two frames. '
                  'Outside that support, clipping remains unknown. Click-edge distance is used for retrospective diagnosis only. '
                  'The combined confidence model uses geometric projection and detected boxes instead.',
                  '',
                  '| Site | Physical line | Direction | Marks | Line-to-edge px | Detected clip / assessable | Original missing box crop |',
                  '| --- | ---: | --- | ---: | ---: | ---: | ---: |'])
    for r in a['edge']:
        report.append(f'| {r["site"]} | {r["line"]} | {r["direction"].replace("_"," ")} | {r["n"]} | {n(r["line_edge"])} | '
                      f'{r["clipped"]}/{r["clipping_observed"]} | {r["missing"]}/{r["n"]} |')
    report.extend(['','| Click-edge distance px | Original crop missing (rate [95% CI]) | Proposals | Hybrid frame MAE [95% CI] |',
                  '| --- | ---: | ---: | ---: |'])
    for r in a['edge_bins']:
        label=f'{r["lo"]}–<{r["hi"]}' if r['hi'] is not None else f'≥{r["lo"]}'
        e=r['frame_mae']
        report.append(f'| {label} | {r["missing"]}/{r["n"]} ({with_ci(r["missing"]/r["n"],r["missing_ci"],p)}) | {r["proposals"]}/{r["n"]} | '
                      f'{with_ci(e["mean"],e["mean_ci"]) if e else "—"} |')
    report.extend(['','The high missing rate at the edge, observed clipping, and earlier detector stills support a camera-geometry limit for some riders. '
                  'Lighting, direction and checkpoint confidence also vary, so the full association cannot be attributed to clipping alone.',
                  '',
                  f'The [fitted-support queue](b2/fitted_support_review_queue.csv) contains **{sum(q["n"] for q in a["queue"])} marks**. Show the supporting boxes and gap length '
                  'before disclosing suggestions when independent review is the goal. Prefilled clicks could anchor annotators. The app and its annotations were untouched.',
                  '',
                  '| Support gap frames | Queue marks | Hybrid proposals | Hybrid frame MAE [95% CI] |',
                  '| --- | ---: | ---: | ---: |'])
    for r in a['queue']:
        label=f'{r["lo"]}–<{r["hi"]}' if r['hi'] is not None else f'≥{r["lo"]}'
        e=r['error']
        report.append(f'| {label} | {r["n"]} | {r["proposals"]} | {with_ci(e["mean"],e["mean_ci"]) if e else "—"} |')
    noise=a['click_noise']
    report.extend(['', '### Click revision proxy',
                  '',
                  f'The audit history contains **{noise["n"]}** geometrically matched same-line revision across {noise["videos"]} video. '
                  f'{noise["excluded_line_swaps"]} other slot edits changed physical line or failed the same-line check. '
                  'The surviving revision moved 2.83 pixels and zero frames. This is a lower-bound observation in one case, '
                  'with no independent re-annotation. The share of remaining timing error attributable to click noise is unidentifiable.',
                  '',
                  '[All additions and uncertainty intervals](b2/additions.json) · [Edge records](b2/image_edge_records.json) · '
                  '[Audit revision pairs](b2/click_revision_pairs.json)',
                  '',
                  '### Gate B2 decision',
                  '',
                  'The learning curves and additions are complete. Task 5’s one-factor diagnostics remain pending. '
                  'The [prepared final scoring entry point](b2/final_holdout_score.py) and [evaluation design](b2/final_evaluation_design.json) '
                  'were not run. Final model artifacts and policy thresholds are to be frozen on development data before separate authorization.',
                  '',
                  '[Plain-language summary](b2/SUMMARY_B2.md)'])
    previous=(ROOT/'ROUND3.md').read_text().split('\n## Gate B2 —',1)[0].rstrip()
    (ROOT/'ROUND3.md').write_text(previous+'\n\n'+'\n'.join(report)+'\n')
    verdicts=curves['results']['all_eligible']['Overall']
    plain=', '.join(f'{key} {v["inference"]["verdict"]}' for key,v in verdicts.items())
    best=a['policies']['2.0']['0.9']
    edge=a['edge_bins'][0]
    open_line=f'On development data, the learning-curve decisions were {plain}.'
    summary=['# What limits tire-contact timing?',
             '',
             '**Development, exploratory.** '+open_line,
             '',
             f'The combined speed score at the 90% target and ±2 mph tolerance accepted {best["n"]} of 95 riders '
             f'with two automatic crossings ({best["counts"].get("accepted_correct",0)} correct). '
             'This is an exploratory setting for prioritizing review. The uncertainty interval does not establish 90% reliability.',
             '',
             f'Near image edges, {edge["missing"]} of {edge["n"]} marks lacked the original box crop. '
             'Adding fitted trajectories recovered proposals but left larger timing errors. The combined confidence score improved some '
             'ranking metrics, while the gap to the oracle leaves room to improve confidence. A single same-line edit does not separate reviewer variation from model error.',
             '',
             'The cheapest next step is a development-only comparison of the existing direction shift and larger or temporally stacked crops, '
             'stratified by edge distance. Keep clipped and fitted-only cases in manual review. '
             'For a group mean, a probability sample of riders gives a defensible residual correction on the paired population.',
             '',
             'The holdout stays sealed. See the [technical report](../ROUND3.md#gate-b2--learning-curves-and-speed-first-analyses) for sample sizes and intervals.']
    (HERE/'SUMMARY_B2.md').write_text('\n'.join(summary)+'\n')


if __name__=='__main__':
    main()
