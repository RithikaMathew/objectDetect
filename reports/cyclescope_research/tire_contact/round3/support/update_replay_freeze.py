"""Record the fixed development replay and frozen inference procedure."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log,sha


def read(p):
    return json.loads(p.read_text())


def err(x):
    lo,hi=x['interval']
    return f'{x["mean"]:.2f} [{lo:.2f}, {hi:.2f}]'


def main():
    load()
    replay=read(HERE/'policy_replay.json')
    target=ROOT/'b2/final_evaluation_design.json'
    design=read(target)
    repo=HERE.parents[4]
    assert all(sha(repo/path)==digest for path,digest in design['hashes'].items())
    counts=design['preflight_counts']['holdout_planning']['by_site']
    site={s:{'reference':c['historical_two_crossing_reference_riders'],
             'development_rate':replay['funnel'][s]['accepted']/replay['funnel'][s]['reference']}
          for s,c in counts.items()}
    for s in site:
        site[s]['expected_accepted']=site[s]['reference']*site[s]['development_rate']
    total=sum(x['reference'] for x in site.values())
    forecast=sum(x['expected_accepted'] for x in site.values())
    model=design['support_upgrade']
    procedure=[
        '# Frozen candidate · direction shift plus low-confidence redetection',
        '',
        'The candidate consumes original playback clips, retained cyclist tracks with saved boxes and detector observations, '
        'physical timing-line geometry, and playback timestamps. It enumerates both physical lines for each eligible track. '
        'The reference crossing annotations are loaded only after the independent prediction file has been written.',
        '',
        '1. **Original candidate.** Shift the box bottom center forward along travel by 40% of box width. Find a '
        'direction-consistent line crossing by interpolating the signed distances, using a bracket of at most 12 frames. '
        'Use the nearest verified detector observation within eight frames of each estimate to project a crossing point onto '
        'the physical line. Both projections must be at least 48 px from the frame boundary.',
        '2. **Redetection supplement.** For pairs without original support through the edge gate, use track geometry to '
        'center a ±18-frame window around each coarse crossing. If the unshifted trajectory has no crossing, anchor on the '
        'stored box nearest the line. Run the frozen RT-DETR v3 checkpoint at image size 640 and confidence 0.05. '
        'Match candidates against expected track boxes using IoU ≥0.22, rejecting a stronger match to another verified track. '
        'Keep at most one association per target and frame. Confirm a new box with a nearby assignment or original observation '
        'within two frames. Interpolate the shifted crossing using confirmed and verified boxes. Both estimates must have '
        'a verified or confirmed box within two frames and pass the same 48 px edge gate.',
        '3. **Review policy.** Preserve the original pair whenever it passes the original support and edge rules. '
        'Use the supplement only if both crossings qualify. Apply a maximum track gap of 28 frames to the resulting pair. '
        'Missing support, edge proximity, and larger gaps go to human review. The original branch keeps its eight-frame rule. '
        'The two-frame rule applies to the supplement.',
        '4. **Speed and evaluation.** Divide the physical gate distance by the absolute elapsed time between estimates. '
        'Use PTS for both crossings when present, otherwise use nominal FPS for both. The ±2 mph criterion is used for scoring '
        'and was used with the 90% development target to choose the gap cutoff. At inference time there is no human speed, '
        'click coordinate, or reference frame available to the candidate.',
        '',
        'Development replay used the previously selected fold thresholds of 9, 28 and 28 frames. The final full-development '
        'threshold is 28. The evaluation design records the detector checkpoint, thresholds, code and artifact SHA-256 hashes.',
        '',
        f'Existing aggregate counts show {total} two-crossing holdout reference riders. Applying site-specific development rates '
        f'projects {forecast:.2f} accepts, approximately seven. This extrapolation uses historical counts and is not a holdout result.',
    ]
    doc=HERE/'FROZEN_CANDIDATE.md'
    doc.write_text('\n'.join(procedure)+'\n')
    design['fixed_policy_replay']=replay
    design['updated_aggregate_planning']=dict(by_site=site,two_crossing_reference_riders=total,
        expected_accepts_site_weighted=forecast,expected_accepts_pooled=total*27/124,
        source='Existing aggregate Round 2 per-site reference counts and fixed development replay site rates only.')
    for p in (doc,HERE/'policy_replay.py',HERE/'policy_replay.json'):
        design['hashes'][str(p.relative_to(repo))]=sha(p)
    target.write_text(json.dumps(design,indent=2)+'\n')
    log('support_policy_replay_refreeze',dict(seed=20261204,no_tuning=True,holdout_started=False),
        [doc,HERE/'policy_replay.json',target])
    lines=['# Fixed-policy support funnel',
           '',
           '**Development, exploratory.** This is a replay with the existing fold thresholds. '
           'Verified evidence means matched original or confirmed new boxes in both line-local windows. '
           'This first stage does not require that a box be close to a usable estimate.',
           '',
           '| Site | Reference | Verified evidence at both lines | Both estimates within 2 frames of a box | Edge gate | Track-gap gate | Strict ≤2 accepts |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    upper=tuple(replay['funnel'].items())+(('Total',replay['totals']),)
    for s,c in upper:
        fields=('reference','verified_both','strict_estimated_within2','strict_edge','strict_track_gap','strict_accepted')
        lines.append(f'| {s} | '+' | '.join(str(c[k]) for k in fields)+' |')
    lines+=['','The strict two-frame view is a diagnostic. The original branch of the selected policy retains up to eight '
           'frames of support distance. The next table shows the policy actually frozen.',
           '',
           '| Site | Estimated support using branch rule | Edge gate | Track-gap gate | Accepted | Accepted via original rule outside strict ≤2 |',
           '| --- | ---: | ---: | ---: | ---: | ---: |']
    for s,c in upper:
        fields=('policy_estimated_support','policy_edge','policy_track_gap','accepted','accepted_preserved_outside2')
        lines.append(f'| {s} | '+' | '.join(str(c[k]) for k in fields)+' |')
    lines+=['','## Timing error by support definition','',
            '| Scoring cohort | Crossings | Frame MAE [95% video-bootstrap CI] |',
            '| --- | ---: | ---: |']
    names={'accepted':'All accepted rider crossings',
           'accepted_reference_within2':'Accepted crossings with support within ±2 of the reference',
           'accepted_estimated_within2':'Accepted crossings with support within ±2 of the estimate',
           'newly_supported_reference_frame':'New support judged at the reference frame',
           'newly_supported_estimated_frame':'New support judged at the estimated frame',
           'newly_supported_estimate_only':'New estimate-supported cases unavailable in the reference-filtered comparison'}
    timing=replay['timing']
    for key,name in names.items():
        x=timing[key]
        lines.append(f'| {name} | {x["n"]} | {err(x)} |')
    lines+=['','With the estimate-frame support definition, accepted-crossing MAE rose by 0.17 frames compared with '
            'the reference-filtered accepted subset. Newly supported MAE rose by 1.00 frames because the estimate-based '
            'criterion also includes detections that support estimates farther from the reference. On the same 34 crossings, '
            'the predicted times and MAE remained identical.',
            '',
            f'Counts-only planning estimate: {forecast:.2f} accepted out of {total} historical holdout reference riders '
            f'using site rates, versus {total*27/124:.2f} using the pooled rate. No holdout inference or scoring was run.',
            '',
            '[Frozen candidate description](FROZEN_CANDIDATE.md) · [Frozen design and hashes](../b2/final_evaluation_design.json)']
    (HERE/'FUNNEL_REPORT.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
