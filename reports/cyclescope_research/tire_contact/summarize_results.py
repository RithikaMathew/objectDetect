"""Translate frozen holdout outputs into a compact research report."""
from collections import Counter
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def read(name):
    return json.loads((OUT/name).read_text())


def number(value):
    return f'{value:.2f}' if value is not None else '—'


def percent(value):
    return f'{value:.1%}' if value is not None else '—'


def main():
    result=read('heldout_results.json')
    policy=read('frozen_policy.json')
    records=read('experiment_marks.json')
    pose=read('pose_development.json')
    split=read('split_manifest.json')['videos']
    partitions=Counter(v['split'] for v in split)
    changed=sum(r['line'] is not None and r['line']!=r['stored_line'] for r in records)
    origins=Counter(r['label_box_origin'] for r in records)
    selected=result['policy']['model']
    triage=result['policy']['triage']
    total=result['test_crossings']
    skipped=triage['accepted_correct']+triage['accepted_wrong']
    pose_labels=next(iter(pose['runs'].values()))['labels']
    lines=[
        '# Tire-contact timing results',
        '',
        f'The development comparison selected **`{selected}`**. The policy calibrated for 95% within '
        f'±2 frames would have skipped **{skipped} of {total} held-out clicks**. '
        'Click savings are simulated. Review time was unavailable.',
        '',
        '## Labels and split',
        '',
        f'Assigned line IDs by distance to the saved timing-line coordinates. This reassigned {changed} of '
        f'{len(records)} stored line IDs. Preserved both distances and the original IDs. '
        f'Excluded {sum(r["duplicate_line"] for r in records)} marks in a track with two marks assigned to the same line. '
        f'At the marked frames, {origins["saved"]} boxes existed, {origins["interpolated"]} were interpolated and '
        f'{origins["extrapolated"]} were extrapolated using nearby observations. '
        f'{sum(origins[k] for k in ("unsupported","long_gap","invalid_estimate"))} estimates lacked adequate support.',
        '',
        f'Grouped the {len(split)} reviewed videos by site and mark availability before splitting. '
        f'{partitions["development"]} videos went to development and {partitions["test"]} to the holdout. '
        f'{result["test_videos"]} held-out videos contributed {total} eligible marks. '
        f'The pixel models had crops for {result["pixel_eligible"]} held-out marks and '
        f'{policy["development_video_model_crossings"]} development marks. Only locally available review video '
        'frames contributed pixel crops. The box baselines also used saved tracks from remote-backed videos.',
        '',
        'The baseline uses the reviewed track box bottom center and interpolates the signed distance across zero. '
        'The smoother applies a local quadratic to contiguous observations. '
        'Model A classifies before and after using a padded crop, its gradients and the timing-line geometry. '
        'Model B is an 8-epoch YOLO11n Pose pilot trained from scratch with one visible keypoint per marked crop '
        f'({pose_labels["train"]} training and {pose_labels["val"]} validation crops in fold 0, trained on `{pose["device"]}`). '
        'Its held-out inference uses the prespecified fold-0 weights. Both pixel pipelines interpolate when a supported transition exists. '
        'Pose prediction abstains on multiple candidate detections, low keypoint confidence, unsupported brackets, '
        'repeated up-crossings and abrupt jumps. This does not directly verify front versus rear wheel identity.',
        '',
        'The original-snapshot audit recovered four automatic speed pairs with two saved human marks. '
        'That audit is separate from the reviewed-box comparison below.',
        '',
        'HiPerGator accepted the same pose pilot as Slurm job 54287234 under account and QoS `xilei.zhao`. '
        'The job was queued when these results were produced. The reported fold weights came from the completed local CPU pilot.',
        '',
        '## Held-out crossing error',
        '',
        '| Method | Predictions / eligible | Bias (frames) | MAE (frames) | Median absolute (frames) | ±1 | ±2 | ±3 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]

    def frame_row(method, stats):
        return (f'| {method} | {stats["n"]}/{stats["eligible"]} | '
                f'{number(stats.get("bias"))} | {number(stats.get("mae"))} | {number(stats.get("medae"))} | '
                f'{percent(stats.get("within_1"))} | {percent(stats.get("within_2"))} | '
                f'{percent(stats.get("within_3"))} |')

    lines.extend(frame_row(method,stats['overall']) for method,stats in result['frame'].items())
    lines.extend([
        '',
        'Rates use predicted crossings as the denominator. Positive bias means the estimate was later than the click.',
        '',
        '### Same pixel-eligible marks',
        '',
        '| Method | Predictions / eligible | Bias (frames) | MAE (frames) | Median absolute (frames) | ±1 | ±2 | ±3 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ])
    names=(policy['chosen_baseline'],'classifier_a','pose_b')
    lines.extend(frame_row(method,result['frame'][method]['pixel_subset']) for method in names)
    lines.extend([
        '',
        'Per-site and per-line metrics are in [heldout_results.json](heldout_results.json). '
        'The [crossing CSV](heldout_crossings.csv) gives the prediction for each method and mark.',
        '',
        '## Review triage',
        '',
        '| Development target | Accepted and within ±2 | Accepted and outside ±2 | Rejected and within ±2 | Rejected and outside ±2 | No prediction | Coverage |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |',
    ])
    for target,stats in result['policy']['targets'].items():
        fields=('accepted_correct','accepted_wrong','rejected_correct','rejected_wrong','unpredicted')
        lines.append(f'| {float(target):.0%} | '+' | '.join(str(stats[k]) for k in fields)+f' | {percent(stats["coverage"])} |')
    if policy['threshold'] is None:
        lines.extend(['',
                      'No threshold reached the 95% development target with at least ten accepted marks. '
                      'The 95% policy therefore sends every crossing to review. Its hybrid speed exactly reproduces the manual reference by construction.'])
    lines.extend([
        '',
        '## Held-out rider speed',
        '',
        'Speed uses the saved physical gate distance divided by the absolute timestamp difference between two crossings. '
        'Sub-frame timestamps are interpolated from adjacent PTS. Both points use the same clock basis. '
        'Pixels locate the crossing. The distance in feet comes from the gate calibration.',
        '',
        '| Method | Matched riders | MAE (mph) | Median absolute (mph) | Bias (mph) | RMSE (mph) | ±1 mph | ±2 mph |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ])
    speed=[(k,v['overall']) for k,v in result['speed_methods'].items()]
    speed.append(('Hybrid 95% policy',result['speed']['hybrid']['overall']))
    for name,stats in speed:
        lines.append(f'| {name} | {stats["n"]} | '+
                     ' | '.join(number(stats.get(k)) for k in ('mae','medae','bias','rmse'))+
                     f' | {percent(stats.get("within_1"))} | {percent(stats.get("within_2"))} |')
    lines.extend([
        '',
        'Per-site rider metrics and video-bootstrap intervals for the selected method are in the results JSON. '
        'See the [rider speed plots](rider_speed_validation.png), [error histogram](frame_error_histogram.png) and '
        '[risk–coverage curve](risk_coverage.png).',
        '',
        '## Workbook speed distributions',
        '',
        '| Site | Workbook N / mean / median | Manual N / mean / median | Automatic N / mean / median | Hybrid N / mean / median |',
        '| --- | --- | --- | --- | --- | --- |',
    ])
    for site,methods in result['group_excel']['sites'].items():
        cells=[f'{m["n"]} / {number(m["mean"])} / {number(m["median"])}'
               for m in (methods[k] for k in ('excel','human','automatic','hybrid'))]
        lines.append(f'| {site} | '+' | '.join(cells)+' |')
    lines.extend([
        '',
        'The workbook speed records lack recording windows. The [distribution plot](excel_speed_distributions.png) '
        'compares sites descriptively. A time-matched confidence interval and equivalence test require the workbook recording windows.',
        '',
        '## Scope',
        '',
        'The test measures agreement with one reviewer across held-out videos from the same three camera sites. '
        'Candidate timing starts from reviewed tracks and is conditional on an annotated crossing. '
        'The experiment does not measure missed riders or false crossing alerts on unmarked tracks. '
        'Reviewers may have seen automatic overlays. Repeat annotation and independently measured physical speeds were unavailable. '
        'Results measure agreement with the saved marks and cannot establish accuracy relative to physical ground truth '
        'or a human noise floor.',
    ])
    (OUT/'RESULTS.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
