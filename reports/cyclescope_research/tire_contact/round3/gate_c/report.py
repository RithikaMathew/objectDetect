"""Render the Gate C report from development-only artifacts."""
import json,sys
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log


def read(path):
    return json.loads(path.read_text())


def num(x):
    return f'{x:.2f}' if x is not None else '—'


def pct(x):
    return f'{x:.1%}' if x is not None else '—'


def ci(val,bounds,fn=num):
    return f'{fn(val)} [{fn(bounds[0])}, {fn(bounds[1])}]' if val is not None and bounds else fn(val)


def stat(data):
    return ci(data['mean'],data['interval']) if data else '—'


def main():
    load()
    diag=read(HERE/'diagnostics.json')
    comparison=read(HERE/'candidate_results.json')
    group=read(HERE/'group_statement.json')
    design=read(ROOT/'b2/final_evaluation_design.json')
    smoke=read(HERE/'frozen_development_smoke.json')
    packets=sum((read(HERE/f'blind_{i}.json') for i in range(3)),[])
    keys=read(HERE/'repeat_scoring_key.json')
    site=Counter(r['site'] for r in packets)
    paired=sum(n==2 for n in Counter((r['video'],r['track']) for r in keys).values())
    near=sum(min(min(x,r['size'][0]-x,y,r['size'][1]-y) for x,y in r['geometry'])<48 for r in packets)
    log('C_report',dict(seed=20261204,holdout_started=False),
        [HERE/n for n in ('diagnostics.json','candidate_results.json','group_statement.json','frozen_direction_shift.json','frozen_development_smoke.json')]
        +[ROOT/'b2/final_evaluation_design.json'])
    lines=['## Gate C — final development decisions',
        '',
        '**Development, exploratory.** The split was held fixed and the holdout stayed sealed. '
        'The findings apply to the three recorded camera sites and the annotated development riders.',
        '',
        '### 1. Blind repeat-click packet',
        '',
        f'The standalone reviewer contains {len(packets)} clips, with {", ".join(f"{n} at {s}" for s,n in sorted(site.items()))}. '
        f'{near} use a physical line within 48 pixels of the image border and {paired} riders have both lines available. '
        'The order is shuffled. The clips start at a randomized offset from a track-geometry anchor. '
        'The page displays the physical line and original playback frames. The scorer’s earlier clicks and model suggestions stay outside the reviewer page.',
        '',
        'Open the reviewer, re-mark independently, and download the JSON when finished. '
        'The scorer can join that export to the separate reference key and report mean and median absolute timing difference, signed SD, '
        'agreement within one and two frames, and paired rider speed difference. The model comparison uses the same repeat-marked cases.',
        '',
        '[Open the blind reviewer](gate_c/blind_review/index.html)',
        '',
        'No independent repeats have been returned. The noise floor and the fraction of model error attributable to clicking remain unmeasured.',
        '',
        '### 2. Crop size, padding and temporal context',
        '',
        'All variants use the same development video folds, proposal windows, training labels and support policy. '
        'Sizes are regenerated from the playback pixels before feature extraction. The classifier and ridge hybrid retain their original descriptor sizes. '
        'The padding comparison holds resolution at 64 pixels. The temporal variant stacks the frame and its immediate neighbors, '
        'with a center-frame fallback when a neighbor is unavailable. Directions and crop placement use track geometry, independent of the review click.',
        '',
        'MAE is in frames. Paired differences are variant error minus comparator error on their common predicted marks. '
        'Intervals resample videos. The training SD describes variation in the base-relative effect across 12 paired training-video resamples. '
        'Edge strata use the saved click for scoring only.',
        '',
        '| Population | Direction-shift proposals | Direction-shift MAE [95% CI] |',
        '| --- | ---: | ---: |']
    repeat=HERE/'repeat_measurement.json'
    if repeat.exists():
        m=read(repeat)
        d=m['model_comparison']['direction_shift']
        at=lines.index('No independent repeats have been returned. The noise floor and the fraction of model error attributable to clicking remain unmeasured.')
        lines[at:at+1]=[
            'The reviewer returned 28 marks. C05 and C24 were unsubmitted. C13 was excluded because multiple cyclists were present and the repeat click was closer to other tracks than to the intended rider.',
            '',
            f'On {m["n"]} scored repeats, mean absolute difference was {ci(m["mean_absolute_frames"],m["mean_absolute_frames_ci"])} frames, median {num(m["median_absolute_frames"])} frame, and signed SD {num(m["signed_sd_frames"])} frames. '
            f'{pct(m["within_1"])} were within one frame and {pct(m["within_2"])} within two. '
            f'Mean absolute speed difference across {len(m["speed_pairs"])} riders with both crossings was {ci(m["speed_mae"],m["speed_mae_ci"])} mph.',
            '',
            f'On the same {d["n"]} cases with a direction-shift proposal, repeat-click MAE was {num(d["repeat_click_mae"])} frame. The model differed from the original by {num(d["model_vs_original_mae"])} frames and from the repeat by {num(d["model_vs_repeat_mae"])} frames. '
            f'Under independent, equally variable click errors, about {pct(d["noise_variance_share_sensitivity"])} of the model’s squared timing discrepancy on these cases could be attributed to click noise. This is a sensitivity estimate, not an identified share.',
            '',
            '[Repeat-mark results](gate_c/repeat_measurement.json) · [All submitted marks sensitivity analysis](gate_c/repeat_measurement_all_submitted.json)'
        ]
    for g,o in diag['direction'].items():
        lines.append(f'| {g} | {o["n"]}/{o["eligible"]} | {stat(o["mae"])} |')
    for g in ('all','under_48px','at_least_48px'):
        lines.extend(['',f'#### {g.replace("_"," ")}','',
          '| Variant | Model | Proposals | Frame MAE [95% CI] | Paired Δ vs 64 px / .35 [95% CI] | Training-resample Δ SD | Paired Δ vs direction shift [95% CI] |',
          '| --- | --- | ---: | ---: | ---: | ---: | ---: |'])
        for variant,methods in diag['results'].items():
            for method,data in methods.items():
                s=data[g]
                r=s['result']
                lines.append(f'| {variant} | {method} | {r["n"]}/{r["eligible"]} | {stat(r["mae"])} | '
                             f'{stat(s["against_base"])} | {num(s["resample_change_sd"])} | {stat(s["against_direction"])} |')
    temporal=diag['results']['64px_temporal']['classifier_a']['all']
    lines.extend(['',
        f'Temporal stacking improved classifier timing by {abs(temporal["against_base"]["mean"]):.2f} frames on common proposals '
        f'(signed change {stat(temporal["against_base"])}). The hybrid did not improve from stacking. '
        'No resolution or padding gain clearly exceeded training-resample variability and the video-bootstrap uncertainty. '
        'The two requested diagnostics did not both improve performance, so the architecture and training-strategy sweeps were skipped.',
        '',
        '[Diagnostic metrics and intervals](gate_c/diagnostics.json)',
        '',
        '### 3. Final candidate and operating point',
        '',
        'The development comparison fixed ±2 mph tolerance and a 90% calibration target with at least ten accepted training-fold riders. '
        'Both crossings must have detected-box support within eight frames. The detected bottom center is projected onto the physical line to estimate edge clearance. '
        'Either crossing under 48 pixels from the edge, fitted-only support, missing detection, or a failed threshold sends the rider to review. '
        'The saved click is used for scoring only. Only the reference speed uses the human timings.',
        '',
        '| Candidate | Estimated speeds before routing | Accept eligible after routing | Accepted / all reference riders | Observed precision [95% video CI] |',
        '| --- | ---: | ---: | ---: | ---: |'])
    for name in ('direction_shift','hybrid'):
        d=comparison[name]
        missing=d['bypass'].get('no_pair',0)
        lines.append(f'| {name} | {d["eligible"]-missing}/{d["eligible"]} | {d["eligible_for_triage"]} | '
                     f'{d["n"]}/{d["eligible"]} ({pct(d["coverage"])}) | {ci(d["precision"],d["precision_ci"],pct)} |')
    lines.extend(['','For the simple model, all 18 accepted cases were correct. Resampling these observed videos returns 100% in every replicate. '
                  'This degenerate interval cannot establish perfect reliability on future riders.',
                  '',
                  '| Candidate | Accepted speed source | Mean [95% CI], mph | Median [95% CI], mph | 85th percentile [95% CI], mph |',
                  '| --- | --- | ---: | ---: | ---: |'])
    for name in ('direction_shift','hybrid'):
        for source in ('automatic','human'):
            d=comparison[name]['accepted_summary'][source]
            cells=[ci(d[k]['value'],d[k]['ci']) if d else '—' for k in ('mean','median','p85')]
            lines.append(f'| {name} | {source} | '+' | '.join(cells)+' |')
    settings=design['settings']
    lines.extend(['',
                  '**Selected system: direction shift plus detected track gap.** The hybrid accepted two more riders under the same routing policy, '
                  'with one miss outside ±2 mph. The simple model uses box geometry and one transparent confidence variable. '
                  'Its small coverage cost is preferable to the added dependencies of the hybrid and combined scorer.',
                  '',
                  f'The frozen candidate shifts the box bottom center forward by {settings["box_width_fraction"]:.0%} of its width. '
                  f'It uses a {settings["maximum_crossing_bracket_frames"]}-frame crossing bracket and accepts detected gaps up to '
                  f'{settings["maximum_track_gap_frames"]:g} frames after the support and edge gates. '
                  f'The full-development refit smoke test returned {smoke["accepted"]}/{smoke["eligible_riders"]} accepts. '
                  'The comparison table above uses the out-of-fold policy results.',
                  '',
                  '[Coverage removals, fold thresholds and speed summaries](gate_c/candidate_results.json)',
                  '',
                  '### 4. Random-review group speed statement',
                  '',
                  'This estimates the mean and median of the 95 development riders with both hybrid speed proposals, separately from the selected '
                  'direction-shift review policy. Subsetting to paired riders changes which riders the estimate represents. The all-human 124-rider '
                  'summary is displayed for context. The correction uses a fixed random permutation of paired riders, with nested samples and '
                  'no uncertainty-ranked sampling.',
                  '',
                  '| Population | Riders | Mean mph [95% video CI] | Median mph [95% video CI] |',
                  '| --- | ---: | ---: | ---: |'])
    for k,label in [('all_human','All human reference riders'),('paired_human','Paired human riders'),
                    ('uncorrected_automatic','Paired automatic speeds')]:
        d=group[k]
        lines.append(f'| {label} | {d["n"]} | {ci(d["mean"],d["mean_ci"])} | {ci(d["median"],d["median_ci"])} |')
    lines.extend(['','| Randomly reviewed riders | Reviewed videos | Corrected mean mph [95% interval] | Corrected median mph [95% interval] |',
                  '| ---: | ---: | ---: | ---: |'])
    for d in group['corrections']:
        lines.append(f'| {d["k"]} | {d["reviewed_videos"]} | {ci(d["mean"],d["mean_ci"])} | {ci(d["median"],d["median_ci"])} |')
    lines.extend(['','The mean correction adds the sampled human-minus-automatic speed residual to the automatic mean. '
                  'The median correction adjusts the automatic empirical distribution using the sampled human and automatic values. '
                  'The approximate intervals resample reviewed video groups and apply a finite-population adjustment. '
                  'A random reviewer sample gives a defensible uncertainty statement even when the uncorrected mean is already close. '
                  'The small-sample interval can be wide and its corrected point estimate can move away from the human mean. '
                  'The 20- and 40-rider median intervals miss the known paired median in this simulated draw, '
                  'so the nominal intervals should not be read as a calibration guarantee.',
                  '',
                  '[Random-review estimates](gate_c/group_statement.json)',
                  '',
                  '### 5. Frozen evaluation package',
                  '',
                  'The selected model is deterministic. Its inference code, configuration, split and dependencies are fingerprinted. '
                  'The final scorer generates proposals for both physical lines from the saved tracks before opening scoring annotations. '
                  'A final-run marker prevents a second scoring run.',
                  '',
                  'The frozen report will include:',
                  ''])
    lines.extend(f'- {name}.' for name in design['final_tables'])
    lines.extend(['',
                  '[Frozen evaluation design](b2/final_evaluation_design.json) · [Candidate settings](gate_c/frozen_direction_shift.json) · '
                  '[Prepared final scorer](gate_c/final_evaluator.py)',
                  '',
                  '**Gate C stops here.** No final holdout inference or scoring was run.'])
    report=ROOT/'ROUND3.md'
    old=report.read_text().split('\n## Gate C —',1)[0].rstrip()
    report.write_text(old+'\n\n'+'\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
