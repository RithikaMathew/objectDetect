"""Write the Gate B1 research tables from frozen development artifacts."""
import json
import sys

from dev_guard import HERE,load,log
sys.path.insert(0,str(HERE.parent))


def read(name):
    return json.loads((HERE/name).read_text())


def value(x,digits=2):
    return '—' if x is None else f'{x:.{digits}f}'


def pct(x):
    return '—' if x is None else f'{x:.1%}'


def ci(x,iv,formatter=value):
    return f'{formatter(x)} [{formatter(iv[0])}, {formatter(iv[1])}]' if x is not None and iv else formatter(x)


def summary(group):
    lines=['| Method | Predicted / eligible | Frame MAE [95% CI] | Within ±2 frames | Rider pairs | Speed MAE [95% CI], mph |',
           '| --- | ---: | ---: | ---: | ---: | ---: |']
    for name,o in group.items():
        f,s=o['frames'],o['speed']
        lines.append(f'| {name} | {f["n"]}/{f["eligible"]} | {ci(f.get("mae"),o["frame_mae_ci"])} | '
                     f'{pct(f.get("within_2"))} | {s["n"]} | {ci(s.get("mae"),o["speed_mae_ci"])} |')
    return lines


def main():
    load()
    methods=read('b1_models.json')
    signals=read('b1_triage.json')
    log('B1_report',dict(seed=20261204),[HERE/n for n in ('b1_models.json','b1_triage.json','b1_predictions.json')])
    from write_b0b import avg_ci
    from evaluate_experiment import speed_rows
    _,records=load()
    estimates=read('b1_predictions.json')
    raw=estimates['direction_shift']
    blended=estimates['hybrid']
    residual=[r for r in records if blended.get(str(r['id']),{}).get('hybrid_source')=='residual']
    frame_change=avg_ci([(r['video'],abs(blended[str(r['id'])]['frame']-r['human_frame'])-
                         abs(raw[str(r['id'])]['frame']-r['human_frame'])) for r in residual])
    pairs_before={(r['video'],r['track']):r for r in speed_rows(residual,{int(k):v for k,v in raw.items()})
                  if r['automatic'] is not None}
    pairs_after={(r['video'],r['track']):r for r in speed_rows(residual,{int(k):v for k,v in blended.items()})
                 if r['automatic'] is not None}
    speed_change=avg_ci([(key[0],abs(pairs_after[key]['automatic']-p['human'])-abs(p['automatic']-p['human']))
                         for key,p in pairs_before.items() if key in pairs_after])
    (HERE/'b1_paired_changes.json').write_text(json.dumps(dict(frame_mae_change=frame_change,
                                                               speed_mae_change=speed_change),indent=2)+'\n')
    missing=methods['missing']
    n=signals['hybrid_proposals']
    target=signals['policies']['within_2_frames']['0.95']
    oracle=signals['oracle']['0.95']
    lines=['## Gate B1 — hybrid residual and review triage','',
      '**Development, exploratory.** All estimates use the existing video-grouped development folds. The holdout stayed sealed.',
      '',
      f'The hybrid proposed {n}/251 crossings. The 95% ±2-frame policy accepted {target["n"]}/251 using calibrated '
      f'signals, and perfect ranking by true error could accept {oracle["n"]}/251 at that precision. '
      f'{signals["exact_correct"]}/251 proposed crossings were actually within two frames.',
      '',
      '### Hybrid residual model','',
      'The prior is the fitted or observed direction-shifted crossing. Ridge regression estimates the signed timing residual using '
      'appearance and edges from five crops near the prior, box position and size, travel direction, model-estimated gate speed, '
      'line and camera, and track support. The input windows and speed estimates are based on geometry and model predictions. '
      'The saved crossing frame is used for the training residual and for scoring. The fitted correction is capped at ±12 frames. '
      'The ridge penalty was selected inside the other video folds.',
      '',
      'The fallback uses the pixel classifier if it has a supported crop and the shift cannot propose a crossing. '
      'If the shift exists without a usable crop, it passes through as the prior. '
      f'An absent usable observed or projected box still routes to review. The hybrid abstained on {missing} eligible marks.',
      '',
      'Video bootstrap intervals resample whole videos. All scores below are from development validation folds.',
      '', '#### All eligible marks','',*summary(methods['all']),
      '', '#### Marks predicted by every method','',*summary(methods['common']),
      '', '#### Residual and fallback subsets','',*summary(methods['residual_pairs']),
      '', 'Branch counts and errors below retain the full eligible denominator. The branch speed counts require both crossings in that branch.',
      '',*summary(methods['branches'])]
    lines.extend(['',f'On the same residual cases, applying the correction changed timing MAE by '
                  f'{ci(frame_change["mean"],frame_change["interval"])} frames and paired speed MAE by '
                  f'{ci(speed_change["mean"],speed_change["interval"])} mph. Negative values favor the hybrid.'])
    res=methods['training_video_resampling']
    if res['mae_range']:
        lines.extend(['',f'Across {res["replicates"]} training-video resamples, residual-subset MAE ranged '
                      f'from {res["mae_range"][0]:.2f} to {res["mae_range"][1]:.2f} frames '
                      f'(SD {res["mae_sd"]:.2f}). This measures variation from the training videos, with the validation videos fixed.'])
    lines.extend(['','### Uncertainty signal ranking','',
      'Each signal ranks absolute hybrid error. Error-positive means outside ±2 frames. '
      'The agreement measures compare available direction shift, classifier, pose, strip and hybrid proposals. '
      'The hybrid shares a prior with direction shift, so two agreeing estimates can share the same error. '
      'The per-mark diagnostics retain both the number of methods and the number within two frames of the median.',
      '',
      'The augmentation signal compares the classifier’s original and horizontally reflected crop, reflecting its geometry mask as well. '
      'The probability margin is measured in a ±12-frame neighborhood of the predicted transition. '
      'A transition width requires both the 0.1 and 0.9 levels in that neighborhood. '
      'Missing uncertainty scores abstain from that signal’s ranking.',
      '',
      'AUROC, Spearman correlation and normalized area under the risk–coverage curve (AURC) use the marks where each signal exists. '
      'Lower AURC is better. Signal availability differs, so the plot shows coverage against all 251 marks. '
      'Intervals resample whole development videos. Plot points are attainable cutoffs, with connecting lines for readability.',
      '',
      '| Signal | Scored marks | Error AUROC [95% CI] | Spearman ρ [95% CI] | AURC [95% CI] |',
      '| --- | ---: | ---: | ---: | ---: |'])
    for key,v in signals['signals'].items():
        lines.append(f'| {key} | {v["n"]} | {ci(v["auroc"],v["auroc_ci"])} | {ci(v["spearman"],v["spearman_ci"])} | {ci(v["aurc"],v["aurc_ci"])} |')
    lines.extend(['', '[Risk–coverage and oracle curves](b1_oracle_risk.png) · [Per-mark signals](b1_signals_per_mark.json)',
                  '',
                  '### Oracle and acceptance policies','',
                  'The oracle accepts correct proposals first, then can add errors up to the stated risk. It cannot accept missing predictions.',
                  '',
                  '| Target precision | Oracle accepts | Coverage [95% video bootstrap CI] |',
                  '| ---: | ---: | ---: |'])
    for k,v in signals['oracle'].items():
        lines.append(f'| {float(k):.0%} | {v["n"]}/251 | {ci(v["coverage"],signals["oracle_ci"][k],pct)} |')
    lines.extend(['','The 95% oracle estimates an upper bound on the value of better ranking on these proposals. '
                  'The gap to actual acceptance indicates uncertainty scores lack separation. The oracle’s remaining rejection '
                  'also shows that proposal accuracy and availability limit automatic acceptance.',
                  '',
                  'For each target, the rule selects the highest-coverage signal and cutoff on the other validation folds, '
                  'requiring at least ten accepted calibration cases. The accept/reject columns pool the evaluated fold decisions. '
                  'The pooled best is the maximum calibration coverage fitted on all development predictions and is optimistic. '
                  'Upstream proposals were already grouped out of fold, but their training sets overlap the threshold calibration folds. '
                  'These are exploratory policy estimates.',
                  '',
                  'A rider qualifies for the speed criterion only with two automatic crossings and a shared signal. The less confident '
                  'of its two scores determines acceptance.',
                  '',
                  '| Criterion | Target | Accepted correct | Accepted wrong | Rejected correct | Rejected wrong | No proposal | Coverage [95% CI] | Precision [95% CI] | Pooled best accepted |',
                  '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |'])
    counts=('accepted_correct','accepted_wrong','rejected_correct','rejected_wrong','no_proposal')
    for criterion,policies in signals['policies'].items():
        for t,v in policies.items():
            outcomes=' | '.join(str(v['counts'].get(k,0)) for k in counts)
            pooled=v['pooled_development_best']
            lines.append(f'| {criterion} | {float(t):.0%} | {outcomes} | {ci(v["coverage"],v["coverage_ci"],pct)} | '
                         f'{ci(v["precision"],v["precision_ci"],pct)} | '
                         +(f'{pooled["n"]}/{v["eligible"]}' if pooled else '—')+' |')
    c=signals['calibration']
    lines.extend(['', '### Classifier probability calibration','',
                 f'The reliability diagram uses {c["n_frames"]:,} validation crops outside the ±2-frame training exclusion band. '
                 'Each temperature was fitted on the other development folds. This calibrates frame-level before/after probabilities. '
                 'Crossing acceptance is evaluated separately.',
                 '',
                 f'Ten-bin expected calibration error was **{ci(c["before"]["ece"],c["before"]["ece_ci"],lambda x:value(x,3))}** before scaling '
                 f'and **{ci(c["after"]["ece"],c["after"]["ece_ci"],lambda x:value(x,3))}** after scaling.',
                 '',
                 '[Reliability diagram](b1_probability_calibration.png) · [Full Triage and calibration results](b1_triage.json) · '
                 '[Model and resampling results](b1_models.json)',
                 '', 'Gate B1 stops here. The learning curves are pending.'])
    report=HERE/'ROUND3.md'
    previous=report.read_text().split('\n## Gate B1 —',1)[0].rstrip()
    report.write_text(previous+'\n\n'+'\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
