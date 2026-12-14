"""Render the frozen round-two results and a plain-language summary."""
from collections import Counter
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/name).read_text())


def num(x):
    return f'{x:.2f}' if x is not None else '—'


def pct(x):
    return f'{x:.1%}' if x is not None else '—'


def comparisons(title,group):
    lines=['',f'### {title}','',
           '| Method | Marks predicted | Frame bias | Frame MAE [95% CI] | Within ±2 frames | Paired speeds | Speed MAE [95% CI], mph |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    def interval(data,ci):
        if not data['n']:
            return '—'
        return f'{num(data["mae"])} [{num(ci[0])}, {num(ci[1])}]'
    for key,value in group.items():
        if value is None:
            lines.append(f'| {key} | 0 | — | — | — | 0 | — |')
            continue
        f,s=value['frames'],value['speed']
        lines.append(f'| {key} | {f["n"]}/{f["eligible"]} | {num(f.get("bias"))} | '
                     f'{interval(f,value["frame_mae_ci"])} | {pct(f.get("within_2"))} | {s["n"]} | '
                     f'{interval(s,value["speed_mae_ci"])} |')
    return lines


def main():
    pilot=read('pilot_diagnostics.json')
    dev=read('development_results.json')
    final=read('final_results.json')
    rows=read('physical_marks.json')
    pose=read('pose_development.json')
    motion=Counter(r['status'] for r in read('pose_motion.json'))
    job=read('pose_job.json')
    changed=sum(r['line']!=r['stored_line'] for r in rows)
    pilot_frames=sum(r['frames'] for r in pilot.values())
    adopted=dev['calibration']['within_2_frames']['targets']['0.95']
    triage=final['triage']['within_2_frames']['0.95']
    model=final['model']
    report=[
        '# Tire-contact timing — round 2 results','',
        f'The development folds selected **{model}**. The 95% review target would accept '
        f'**{triage["n_accepted"]} of {triage["eligible"]} final holdout marks**.',
        '',
        '## Physical line IDs and coverage','',
        'Line 1 is the left physical stripe and Line 2 is the right. The calibrated vertical span defines left and right. '
        'Each click goes to the nearest stripe by perpendicular pixel distance, subject to a 28 px distance limit and a 6 px separation margin. '
        'Crossing order is the order of the saved frame indices within the track. '
        'The original stored IDs, clicks and frames remain in the research records and the app.',
        '',
        f'The coordinate rule assigned all {len(rows)} marks and changed {changed} stored IDs under the left/right convention. '
        'Pleasant Hill’s two saved geometry line names were ordered right-to-left, so the final physical IDs differ from the Gate A geometry labels there. '
        'One track has two clicks on the same stripe. Its two marks are the entire [line review queue](line_review_queue.csv). '
        'A visual audit is optional for unambiguous line identity. Visual review can still help judge tire contact in glare or at an image edge.',
        '',
        'Crop coverage rose from 105 to 253 marks after reading existing HiPerGator playback clips. '
        'A crop at the exact click frame exists for 243 marks. The 20-frame alignment sample had no discrepancy greater than half a frame. '
        'No playback clip was re-encoded or transferred. See [Gate A](GATE_A.md) for the site table and audit sheets.',
        '',
        '## Exploratory development',
        '',
        f'The scratch pose pilot produced zero detections at confidence ≥0.05 across {pilot_frames:,} development crops. '
        'No candidates reached keypoint confidence, bracket or jump filtering. [Pilot diagnostics](pilot_diagnostics.json)',
        '',
        f'HiPerGator job {job["job"]} fine-tuned the pretrained YOLO11n Pose checkpoint for {pose["epochs"]} epochs in each of three video-grouped folds. '
        'The transfer model learns one front-tire keypoint. The final pose checkpoint refits on development labels only. '
        f'The before/after classifier refit used {dev["classifier_training_frames"]:,} development crops after excluding frames within ±2 of each click. '
        'Model selection used capped absolute frame error with a 24-frame penalty for a missing proposal. '
        'All thresholds and model choices were frozen using development videos. [Ultralytics YOLO11](https://docs.ultralytics.com/models/yolo11)',
        '',
        f'Out-of-fold pose motion within ±3 frames tracked the box’s direction and displacement in {motion["motion_consistent"]} cases. '
        f'Motion differed from the tracked box in {motion["inspect_motion"]} cases. '
        f'{motion["missing_supported_points_on_both_sides"]} lacked supported points on both sides. '
        'This check uses tracked motion as a proxy. It cannot establish the identity of the front tire off the marked frame.',
    ]
    if (HERE/'pose_extra_labels.jpg').exists():
        report.extend(['','A small [optional extra-label sheet](pose_extra_labels.jpg) and '
                       '[coordinate template](pose_extra_labels.csv) cover selected development tracks with doubtful motion. '
                       'Those proposed labels did not enter this experiment.'])
    report+=comparisons('All eligible development marks',dev['all'])
    report+=comparisons(f'Development marks predicted by every method (N={dev["common_marks"]})',dev['intersection'])
    report+=['','## Final holdout','',
             'Holdout videos retained their original split assignment. The pilot evaluated them once and this round evaluated them once more. '
             'Confidence intervals bootstrap whole videos. Rider counts vary with the availability of both predicted crossings.']
    report+=comparisons('All eligible holdout marks',final['all'])
    report+=comparisons(f'Same pixel-eligible holdout marks (N={final["pixel_marks"]})',final['pixel_subset'])
    report+=comparisons(f'Holdout marks predicted by every method (N={final["common_marks"]})',final['intersection'])
    report+=['','Full speed metrics include median absolute error, bias, RMSE and agreement within ±1 and ±2 mph. '
             'See [final metrics by site and line](final_results.json), [per-crossing predictions](final_crossings.csv), '
             'and [rider pairs](final_rider_pairs.csv). Speed comes from the saved distance in feet divided by elapsed PTS between crossings.',
             '', '## Review triage','',
             '| Correctness criterion | Development target | Dev accepted | Final accepted correct | Final accepted wrong | Final rejected correct | Final rejected wrong | Final no proposal | Final coverage |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for key,defs in final['triage'].items():
        for target in ('0.7','0.8','0.9','0.95','0.99'):
            r=defs[target]
            d=dev['calibration'][key]['targets'][target]
            values=[r[k] for k in ('accepted_correct','accepted_wrong','rejected_correct','rejected_wrong','unpredicted')]
            report.append(f'| {key} | {float(target):.0%} | '+(str(d['n_accepted']) if d else '—')+
                          ' | '+' | '.join(map(str,values))+f' | {pct(r["coverage"])} |')
    report+=['','The speed criterion accepts a rider only when both crossings pass the threshold. Threshold selection required '
             'at least ten accepted development marks or rider pairs, depending on criterion. '
             'A dash indicates that no threshold qualified.']
    broad=[point for point in dev['calibration']['within_2_frames']['risk'] if point['n_accepted']>=10]
    if broad:
        best=max(broad,key=lambda point:(point['precision'],point['coverage']))
        report+=['',f'For the ±2-frame criterion, the most precise development threshold with at least ten '
                 f'accepted marks reached {pct(best["precision"])} precision at {pct(best["coverage"])} '
                 f'coverage ({best["n_accepted"]}/{best["eligible"]}).']
    hybrid=final['hybrid']
    if hybrid['status']=='applicable':
        report+=['',f'At the 95% frame target, hybrid speed MAE was {num(hybrid["error"].get("mae"))} mph on '
                 f'{hybrid["riders_with_accepted_mark"]} rider pairs with at least one accepted click. Other crossings used the human marks.']
    else:
        report+=['','Hybrid speed at the 95% frame target is **not applicable**. '
                 'No paired rider speed used an accepted automatic crossing.']
    report+=['','[Frame histograms](frame_error_histogram.png) · [Speed scatter, Bland–Altman and error versus speed](rider_speed_validation.png) · '
             '[Risk versus coverage](risk_coverage.png) · [Workbook distributions](excel_speed_distributions.png)',
             '', '## Limits','',
             'Rithika confirmed that she marked crossings independently without seeing automatic predictions. '
             'There was one reviewer and no measurement of repeat marking variability or independent physical speed. '
             'The model comparison concerns annotated crossings and reviewed tracks at the same three camera sites. '
             'It cannot establish end-to-end rider recall, speed accuracy against physical ground truth, or transfer to an unseen camera. '
             'The workbook has no recording windows, so its speed distributions are descriptive and no time-matched equivalence test was possible.']
    (HERE/'RESULTS.md').write_text('\n'.join(report)+'\n')
    f=final['all'][model]['frames']
    sp=final['all'][model]['speed']
    summary=[
        '# Tire-contact timing in plain language','',
        'We used existing manual clicks to test whether CycleScope could locate a cyclist’s front tire crossing '
        'the two timing lines. The left stripe is always Line 1 and the right stripe is always Line 2. '
        'The order in which a cyclist crosses them is recorded separately.',
        '',
        'We recovered usable crop windows for 253 of 323 clicks. One track has two clicks on the same stripe and is flagged for review. '
        'Every other click has a clear physical line assignment.',
        '',
        f'On the final holdout, the **{model}** method selected on development videos returned {f["n"]} of {f["eligible"]} '
        f'crossings, with {num(f.get("mae"))} frames of average absolute difference from the human click. '
        f'Its speed calculation agreed within {num(sp.get("mae"))} mph on average across {sp["n"]} rider pairs.',
        '',
        f'The review policy targeted 95% agreement within two frames. It would automate {triage["n_accepted"]} of '
        f'{triage["eligible"]} final clicks. '+('The development data did not qualify a threshold at that target.'
                                              if adopted is None else 'The threshold was frozen before the final run.'),
        '',
        'The marks were made independently of model predictions. These results measure agreement with those marks. '
        'The study includes three existing camera sites and lacks independently measured physical speeds. '
        'See the [full report](RESULTS.md) for uncertainty intervals, model coverage, and review tradeoffs.',
    ]
    (HERE/'SUMMARY.md').write_text('\n'.join(summary)+'\n')


if __name__=='__main__':
    main()
