"""Write Gate B0's development report from the guarded experiment outputs."""
from collections import Counter
import csv
import json

import numpy as np

from dev_guard import HERE,load,log


def read(name):
    return json.loads((HERE/name).read_text())


def pct(v):
    return '—' if v is None else f'{v:.1%}'


def error(m,which):
    kind='frames' if which=='frame' else 'speed'
    event=m[kind]
    if not event['n']:
        return '—'
    low,high=m[f'{which}_mae_ci']
    return f'{event["mae"]:.2f} [{low:.2f}, {high:.2f}]'


def main():
    load()
    bias=read('selection_bias.json')
    strip=read('strip_results.json')
    job=read('job.json')
    with (HERE/'missing_crops.csv').open() as stream:
        missing=list(csv.DictReader(stream))
    site_counts=Counter((r['site'],r['reason']) for r in missing)
    sites=sorted({r['site'] for r in missing})
    causes={
        'manual_keyframes_only':'Manual keyframes only',
        'track_gap':'Gap around click exceeds interpolation support',
        'old_track_id':'Saved click linked to old ID in merged lineage',
        'box_unsupported_near_click':'Unsupported box near click',
        'decode_or_other_crop_failure':'Decode or crop-generation failure',
        'other_duplicate_same_line':'Two saved clicks on the same line',
        'other_no_crossing_anchor':'Box available, missing crossing anchor',
    }
    lines=[
      '# Round 3 — Gate B0',
      '',
      '**Development, exploratory.** Reported metrics use the existing video-grouped development folds. '
      'The data loader checks every video request against the frozen development allowlist. '
      'The nine holdout marks without crops are an existing aggregate supplied in do2.md. '
      'No holdout labels, crops, predictions or metrics were used.',
      '',
      '## Why crops were missing',
      '',
      f'{len(missing)} development marks lacked original box crops. That includes two excluded duplicate-line marks, '
      'so the comparison denominator is 59 eligible missing marks and 192 crop-covered marks.',
      '',
      '| Reason | '+' | '.join(sites)+' | Total |',
      '| --- | '+' | '.join('---:' for _ in [*sites,'total'])+' |',
    ]
    for reason,label in causes.items():
        counts=[site_counts[s,reason] for s in sites]
        lines.append(f'| {label} | '+' | '.join(map(str,[*counts,sum(counts)]))+' |')
    lines.extend(['','The per-mark audit contains secondary evidence such as the distance in frames to the nearest box, '
                  'exact-box status, manual keyframes and old-lineage matches. [Missing crop inventory](missing_crops.csv)',
                  '', '## Selection bias',
                  '', '| Characteristic | With crop | Without crop |','| --- | ---: | ---: |'])
    a,b=(bias[k] for k in ('with_crops','without_crops'))
    for site in sites:
        lines.append(f'| {site} | {a["site"].get(site,0)}/{a["n"]} | {b["site"].get(site,0)}/{b["n"]} |')
    for key in ('image_right','image_left','unknown'):
        lines.append(f'| Direction, {key.replace("_"," ")} | {a["direction"].get(key,0)}/{a["n"]} | {b["direction"].get(key,0)}/{b["n"]} |')
    for key in ('original','manually_added','merged','reidentified'):
        lines.append(f'| Annotation, {key.replace("_"," ")} | {a["category"].get(key,0)}/{a["n"]} | {b["category"].get(key,0)}/{b["n"]} |')
    lines.append(f'| Mean human gate speed, mph (marks with a rider speed) | {a["speed_mean"]:.2f} (N={a["speed_n"]}) | {b["speed_mean"]:.2f} (N={b["speed_n"]}) |')
    lines.extend(['','The speed comparison is descriptive and weights each mark equally. Both clicks can contribute the same rider speed.',
                  '', '| Crop stratum | Method | Predictions | Frame MAE [95% video bootstrap CI] | Speed pairs | Speed MAE [95% CI], mph |',
                  '| --- | --- | ---: | ---: | ---: | ---: |'])
    for name,v in bias.items():
        for method,m in v['metrics'].items():
            f,s=m['frames'],m['speed']
            lines.append(f'| {name} | {method} | {f["n"]}/{f["eligible"]} | {error(m,"frame")} | {s["n"]} | {error(m,"speed")} |')
    lines.extend(['','The missing subset tilts toward image-right travel and has a larger Pleasant Hill share. '
                  'Speed and the share of manually added tracks are closer. The major difference is geometric support. '
                  'Only one of the 59 missing eligible marks has a shifted-box result, so its error cannot characterize this group.',
                  '', '## Recovery options',
                  '', f'**Detector and tracker.** Slurm array {job["job"]} reran the CycleScope RT-DETR checkpoint at the saved review frame. '
                  'The click selected a nearby candidate box, so rider identity uses label information. '
                  'The known click frame also indexes the detector seed. This tests box availability and local track support only. '
                  'It cannot validate independently estimated crossing times. The existing forward/backward optical-flow tracker '
                  'needed at least two neighboring boxes on each side for the supported result.',
                  '', '| Detector outcome | Marks |','| --- | ---: |'])
    for status,n in sorted(strip['detector'].items()):
        lines.append(f'| {status.replace("_"," ")} | {n} |')
    lines.extend(['','[Detector proposals and flow outcomes](detector_recovery.json)',
                  '', f'**Line strip.** An 80 px strip around the physical line supplies {strip["strip_windows"]} '
                  f'geometry-timed windows and {strip["strip_samples"]:,} crops, including {strip["missing_windows"]} '
                  'marks that lacked the original box crop. The strip uses no bounding box to select pixels. '
                  'A coarse track-derived passage window and travel direction are still required for associating a rider. '
                  'The candidate window excludes click-frame information at inference. Training uses existing before/after labels.',
                  '', '**Human review.** All cases with no proposal remain in the eligible denominator and route to review.',
                  '', '## Development comparison',
                  '', 'Three initializations of the convex before/after classifier use the same features, folds and regularization. '
                  'The tables show the first fixed seed. Seed variability below uses all three. Prediction error conditions on a proposal.',
                  ''])
    primary=strip['results'][str(strip['seeds'][0])]
    for key,title in [('all','All eligible marks'),('common','Marks every method predicted'),('missing_box_crop_subset','Previously missing box-crop marks')]:
        values=primary[key] if key!='missing_box_crop_subset' else {'line_strip':primary[key]}
        lines.extend([f'### {title}','',
           '| Method | Predictions | Frame MAE [95% video bootstrap CI] | Within ±2 frames | Speed pairs | Speed MAE [95% CI], mph |',
           '| --- | ---: | ---: | ---: | ---: | ---: |'])
        for name,stats in values.items():
            f,s=stats['frames'],stats['speed']
            lines.append(f'| {name} | {f["n"]}/{f["eligible"]} | {error(stats,"frame")} | {pct(f.get("within_2"))} | {s["n"]} | {error(stats,"speed")} |')
        lines.append('')
    fstats=[v['all']['line_strip']['frames'] for v in strip['results'].values()]
    maes=[v['mae'] for v in fstats if v['n']]
    if maes:
        lines.append(f'Line-strip seed variability: frame MAE {min(maes):.3f}–{max(maes):.3f} frames '
                     f'(sample SD {np.std(maes,ddof=1):.3f}), with {min(v["n"] for v in fstats)}–{max(v["n"] for v in fstats)} proposals.')
    lines.extend(['','[Full seed metrics and counts](strip_results.json) · [Run provenance](runs.jsonl) · [Slurm compute log](compute_log.txt)',
                  '', 'Gate B0 stops here for review. These results address selection and recovery. '
                  'They do not yet establish whether the learning curves are data-limited.'])
    log('B0_report',dict(seed=20261204),[HERE/n for n in ('strip_results.json','missing_crops.csv','selection_bias.json','job.json')])
    (HERE/'ROUND3.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
