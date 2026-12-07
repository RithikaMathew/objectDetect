"""Re-freeze the best observed detector arm and publish the development comparison."""
import json,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from dev_guard import load,log,sha


def read(p):
    return json.loads(p.read_text())


def main():
    load()
    root=HERE.parents[4]
    results=read(HERE/'results.json')
    table=results['results']
    best=max(table,key=lambda k:(sum(table[k]['observed_within2_both'].values()),table[k]['policy']['n']))
    assert best=='lower_confidence'
    selected=table[best]
    assert selected['policy']['n']==27 and selected['policy']['precision']==1
    target=ROOT/'b2/final_evaluation_design.json'
    design=read(target)
    checkpoint=root/'vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt'
    design['support_upgrade']=dict(variant=best,checkpoint=str(checkpoint.relative_to(root)),
         detector_confidence=.05,detector_imgsz=640,window_radius_frames=18,maximum_track_gap_frames=28,
         edge_clearance_px=48,retain_original_when_eligible=True,added_detection_confirmation_frames=2,
         candidate_iou=.22,gate_crossing_width_fraction=.4,
         full_development_calibration=selected['policy']['pooled_development_best'],
         development_evaluation=dict(reference=124,accepted=27,precision=1.0,by_site=selected['by_site'],
                                     observed_box_support_at_both=77,original_observed_box_support_at_both=35),
         scope='Supplement original supported proposals only when both independent redetections support the pair and pass the existing edge gate.')
    files=[checkpoint,*[HERE/k for k in ('frozen_supplement.py','worker.py','score.py')],
           ROOT/'gate_c/final_evaluator.py',ROOT.parent/'round2/extract_pixels.py',
           ROOT/'write_b0b.py',ROOT/'b1_triage.py']
    for path in files:
        design['hashes'][str(path.relative_to(root))]=sha(path)
    design['development_inputs'][str((HERE/'results.json').relative_to(root))]=sha(HERE/'results.json')
    design['chosen_model']='direction_shift_with_low_confidence_supplement'
    design['status']='re-frozen after development-only support experiments; final evaluation requires separate authorization'
    design['preflight_counts']['scope']='Historical Gate C counts for the original candidate, before redetection.'
    historical=design['preflight_counts']['holdout_planning']['by_site']
    forecast={site:historical[site]['historical_two_crossing_reference_riders']*v['accepted']/v['riders']
              for site,v in selected['by_site'].items()}
    design['updated_aggregate_planning']=dict(expected_accepts_site_weighted=sum(forecast.values()),
                      by_site=forecast,source='Previously published holdout counts and new development acceptance rates only.')
    target.write_text(json.dumps(design,indent=2)+'\n')
    log('support_refreeze',dict(seed=20261204,selected=best,holdout_started=False),[HERE/'results.json',target,*files])
    audits=results['audit']
    a=audits['support_routed']; b=audits['accepted']
    sites=('Pleasant Hill Path','Rinehart Path','West Orange Path')
    site_n={site:selected['by_site'][site]['riders'] for site in sites}
    lines=['# Development support recovery',
           '',
           '**Development, exploratory.** The holdout stayed sealed. The audit covers the 101 original support-routed riders '
           'and the 18 accepted riders. The experiment compares all 124 reference riders.',
           '',
           '## Edge and original box support',
           '',
           'The audit CSV records the physical segment endpoint clearance, the track-bottom-center projection onto the line, '
           'the nearest observed box position and size, and whether a verified detector box exists within two frames of each reference crossing. '
           'The reference frame is used only to score temporal support.',
           '',
           '| Cohort | Riders | Both lines have a box within ±2 frames | Median projected clearance | Missing boxes near edge | Median nearest detected box (width × height) |',
           '| --- | ---: | ---: | ---: | ---: | --- |']
    for label,x in [('Support-routed',a),('Accepted',b)]:
        m=x['medians']
        lines.append(f'| {label} | {x["riders"]} | {x["riders_with_both_within2"]} | {m["projected_clearance_px"][0]:.1f} px | '
                     f'{x["missing_within48"]}/{x["missing_within2"]} | {m["nearest_detected_width"][0]:.1f} × {m["nearest_detected_height"][0]:.1f} px (N={m["nearest_detected_width"][1]}) |')
    lines.extend(['',
        f'{a["missing_within48"]} of {a["missing_within2"]} unsupported crossings ({a["missing_within48"]/a["missing_within2"]:.1%}) '
        f'were within 48 pixels of the image edge, affecting {a["riders_with_edge_and_missing"]} of the 101 riders. '
        'This is an association. The remaining misses show that proximity to an edge cannot account for the entire support problem. '
        'A box at a reference crossing also does not guarantee a usable automatic crossing estimate.',
        '',
        '[Per-crossing edge, position, size and detection audit](crossing_audit.csv)',
        '',
        '## Detector and tracker changes',
        '',
        f'All {results["video_count"]} development clips decoded. Detection windows and identity association use existing track '
        'geometry. No click or reference frame is supplied to detector inference or association. The control re-detects using v3 at 0.25. '
        'One factor changes in each arm: v2 weights, v3 at 0.05, track-centered tiles, or constant-velocity association. '
        'New boxes need neighboring detections or a nearby original observation to contribute support.',
        '',
        '| Variant | Pleasant Hill | Rinehart | West Orange | All riders | Newly supported crossings with timing / newly supported | Frame MAE [95% video CI] |',
        '| --- | ---: | ---: | ---: | ---: | ---: | --- |'])
    values=[('Stored detector boxes',results['original_observed_within2_both'],None)]+[
        (k,v['observed_within2_both'],v) for k,v in table.items()]
    for name,s,v in values:
        cells=[f'{s.get(site,0)}/{site_n[site]} ({s.get(site,0)/site_n[site]:.1%})' for site in sites]
        timing=v['newly_supported_mae'] if v else None
        err=(f'{timing["mean"]:.2f} [{timing["interval"][0]:.2f}, {timing["interval"][1]:.2f}]' if timing else '—')
        n=f'{timing["n"] if timing else 0}/{v["newly_supported_crossings"]}' if v else '—'
        lines.append(f'| {name} | '+' | '.join(cells)+f' | {sum(s.values())}/124 ({sum(s.values())/124:.1%}) | {n} | {err} |')
    lines.extend(['',
        '| Variant | Added unique rider-frame boxes | Added boxes overlapping another verified track | Wrong-track candidate events rejected | Duplicate candidate events |',
        '| --- | ---: | ---: | ---: | ---: |'])
    for name,v in table.items():
        q=v['box_qa']
        lines.append(f'| {name} | {v["added_boxes"]} | {v["added_other_track_overlap"]} | {q.get("wrong_track",0)} | {q.get("duplicate",0)} |')
    lines.extend(['',
        'The overlap and duplicate counts are box-quality diagnostics, not exhaustive false-positive labels. '
        'A candidate event can recur in overlapping windows. Assignment keeps one detection per target and frame, and does not treat '
        'an unassigned detection as false when ground truth is absent. The accepted new box count deduplicates by rider and frame.',
        '',
        '## Selected change and routing',
        '',
        'Lower confidence recovered the most two-crossing detector support. The same edge rule and ±2 mph criterion were kept. '
        'Track-gap thresholds were calibrated on the other development folds at a 90% target with at least ten calibration accepts. '
        'Both rerouted crossings need a proposal supported within two frames of its estimated crossing, and clear the 48 px edge gate.',
        '',
        '| Site | Accepted / reference | Within ±2 mph | Precision [95% video bootstrap CI] |',
        '| --- | ---: | ---: | ---: |'])
    for site in [*sites,'Overall']:
        if site=='Overall':
            accepted,correct,n=selected['policy']['n'],selected['policy']['counts']['accepted_correct'],124
            interval=selected['policy']['precision_ci']
        else:
            v=selected['by_site'][site]
            accepted,correct,n=v['accepted'],v['accepted_correct'],v['riders']
            interval=v['precision_ci']
        lines.append(f'| {site} | {accepted}/{n} | {correct}/{accepted} | {correct/accepted:.1%} [{interval[0]:.1%}, {interval[1]:.1%}] |')
    lines.extend(['',
        'All observed accepts were correct, so the video bootstrap interval degenerates. This does not establish perfect reliability for future riders. '
        'The frozen design retains the original candidate where it had eligible support and uses lower-confidence redetection as a supplement.',
        '',
        '[Raw development metrics](results.json) · [Frozen evaluation design](../b2/final_evaluation_design.json)',
        '',
        'The final evaluator was not executed.'])
    (HERE/'REPORT.md').write_text('\n'.join(lines)+'\n')


if __name__=='__main__':
    main()
