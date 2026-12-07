"""Freeze the selected candidate using development settings only."""
import json,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT.parent)]
from dev_guard import load,log,sha,SPLIT_SHA

def main():
    allow,marks=load()
    compare=json.loads((HERE/'candidate_results.json').read_text())
    raw=json.loads((ROOT.parent/'round2/development_baselines.json').read_text())
    passed=compare['direction_shift']['pooled_development_best']
    if passed is None:
        raise ValueError('No full-development threshold to freeze')
    cfg=dict(model='direction_shift',box_width_fraction=raw['frozen_development_fit']['box_width_fraction'],
        anchor_near_line_px=40,anchor_support_frames=24,maximum_crossing_bracket_frames=12,
        max_detected_distance_frames=8,minimum_edge_clearance_px=48,maximum_track_gap_frames=passed['threshold'],
        target_precision=.9,speed_tolerance_mph=2,minimum_development_accepts=10,
        edge_reference='Nearest detected bottom center projected onto physical line',
        route_fitted_support_to_manual=True,route_missing_support_to_manual=True,
        timing_clock='PTS when available for both crossings, nominal FPS otherwise for both',
        development_rule='Highest coverage among thresholds with at least ten development riders and >=90% within tolerance',
        choice_reason='Two fewer accepts than the hybrid; no learned model or multi-model confidence stack.')
    path=HERE/'frozen_direction_shift.json'
    path.write_text(json.dumps(cfg,indent=2)+'\n')
    files=[path,HERE/'candidate_model.py',HERE/'final_evaluator.py',
           ROOT/'trajectory_b0b.py',ROOT/'dev_guard.py',ROOT.parent/'round2/gate_a.py',
           ROOT.parent/'prepare_experiment.py',ROOT.parent/'experiment_config.json',
           ROOT.parent/'extract_ground_truth.py',ROOT.parent/'evaluate_experiment.py',
           ROOT.parents[3]/'cyclescope/service/gate_speed.py']
    output=dict(status='frozen; future final evaluation requires separate approval',split_sha256=SPLIT_SHA,
                seed=20261204,bootstraps=2000,chosen_model='direction_shift',
                settings=cfg,hashes={str(p.relative_to(ROOT.parents[3])):sha(p) for p in files},
                development_inputs={str(p.relative_to(ROOT.parents[3])):sha(p) for p in
                    (HERE/'candidate_results.json',ROOT.parent/'round2/development_baselines.json',ROOT/'physical_marks.json')},
                final_tables=[
                    'Eligible crossings and rider pairs, with proposal and accept counts, edge and support review reasons',
                    'Crossing error mean absolute, median absolute, bias, and within 1, 2, and 3 frames with video intervals',
                    'Rider speed acceptance correct and wrong, coverage over all reference riders, precision within ±2 mph and video interval',
                    'Speed mean, median, and 85th percentile for accepted paired manual and automatic estimates, with speed MAE and bias',
                    'Candidate versus fully manual cohort and paired automatic speed distributions with video intervals',
                    'Site, physical line, and detected-box/edge breakdown as descriptive subgroup counts'
                ])
    target=ROOT/'b2/final_evaluation_design.json'
    target.write_text(json.dumps(output,indent=2)+'\n')
    log('C_freeze',dict(seed=20261204,selected='direction_shift',holdout_started=False),files+[target])


if __name__=='__main__':
    main()
