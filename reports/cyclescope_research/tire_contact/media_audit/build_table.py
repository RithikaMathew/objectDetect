"""Join the completed media metadata audit to the frozen 153-video manifest."""
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
METADATA = {
    'r_frame_rate':'r_frame_rate', 'avg_frame_rate':'avg_frame_rate', 'nb_frames':'frame_count',
    'duration':'video_stream_duration_s', 'format_duration':'container_duration_s', 'codec_name':'codec',
    'packets':'video_packets', 'pts_count':'pts_count', 'missing_pts':'missing_packet_pts',
    'min_s':'min_pts_interval_s', 'median_s':'median_pts_interval_s', 'max_s':'max_pts_interval_s',
    'regular':'pts_regular', 'duplicate_pts':'repeated_pts', 'gap_over_1_5_frame':'gaps_over_1_5_nominal_frames',
    'short_positive_intervals':'gaps_under_half_nominal_frame', 'error':'probe_error'
}


def interval(value):
    return f'{value:.9f}' if value is not None else ''


def main():
    catalog = json.loads((HERE/'inputs.json').read_text())
    records = [json.loads(line) for path in sorted(HERE.glob('part-*.jsonl'))
               for line in path.read_text().splitlines()]
    probes = {r['video_id']:r for r in records}
    assert len(catalog)==len(records)==len(probes)==153
    table = []
    for entry in catalog:
        video = probes[entry['video_id']]
        row = {k:entry[k] for k in ('site','video_id')}
        row['original_file'] = entry['archive_recording'].rsplit('/',1)[1]
        row['original_origin'] = video['original_origin']
        for origin in ('original','playback'):
            metadata = video[origin]
            for key, label in METADATA.items():
                value = metadata.get(key,'')
                row[f'{origin}_{label}'] = interval(value) if key in ('min_s','median_s','max_s') and value != '' else value
            for rate, label in (('r_frame_rate','nominal'),('avg_frame_rate','average')):
                value = metadata.get(rate)
                row[f'{origin}_{label}_seconds_per_frame'] = (f'{float(1/Fraction(value)):.12f}'
                    if value and value!='0/0' else '')
        a,b = video['original'],video['playback']
        receipt = video['window']
        alignment = video['alignment']
        clip_matches = bool(b.get('sha256') and b['sha256']==entry['input_video_sha256'])
        original_matches = bool(receipt and a.get('sha256') and receipt['source_sha256']==a['sha256'])
        identical = bool(a.get('sha256') and a['sha256']==b.get('sha256'))
        verified_reencode = bool(original_matches and clip_matches and b['sha256']==receipt['clip_sha256'])
        row['playback_matches_inference_sha256'] = clip_matches
        row['original_matches_trim_receipt_sha256'] = original_matches if receipt else ''
        row['playback_preparation'] = ('byte-identical source file' if identical else
            'trimmed and H.264 re-encoded, PTS rebased, frame passthrough' if verified_reencode else 'unverified')
        start = receipt.get('selected_start_s',entry['selection_start_s'])
        row['source_selection_start_s'] = start
        row['source_selection_end_s'] = receipt.get('selected_end_s',a.get('duration','') if identical else '')
        row['source_selection_truncated_end_s'] = receipt.get('truncated_end_s','')
        row['aligned_original_start_s'] = interval(alignment.get('aligned_source_start_s'))
        row['compared_frames'] = alignment.get('compared_frames','')
        row['max_elapsed_pts_difference_s'] = interval(alignment.get('pts_max_abs_difference_s'))
        row['end_elapsed_pts_difference_s'] = interval(alignment.get('pts_end_drift_s'))
        verified = bool(alignment and clip_matches and (identical or verified_reencode)
                     and a['pts_count']==int(a['nb_frames']) and b['pts_count']==int(b['nb_frames'])
                     and alignment['pts_max_abs_difference_s']<=.001)
        row['playback_elapsed_time_matches_original_within_1ms'] = verified
        row['playback_slowed_or_sped_up'] = 'no, compared with original' if verified else 'not verified'
        row['playback_resampled'] = ('no, byte-identical' if identical else
            'no intentional rate conversion, frame passthrough' if verified_reencode else 'not verified')
        row['speed_clock'] = f'playback PTS ({entry["pts_source"]}); frame difference / {entry["fps"]} fps if either endpoint lacks PTS'
        row['website_gate_speed_clock'] = f'frame difference / {entry["fps"]} fps'
        table.append(row)
    with (HERE/'video_timebases.csv').open('w',newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=table[0].keys())
        writer.writeheader()
        writer.writerows(table)
    print('Elapsed time verified:',Counter(r['playback_elapsed_time_matches_original_within_1ms'] for r in table))
    print('Media preparation:',Counter(r['playback_preparation'] for r in table))
    for side in ('original','playback'):
        print(side,'rates',Counter((r[f'{side}_r_frame_rate'],r[f'{side}_avg_frame_rate']) for r in table))
        print(side,'regular',Counter(r[f'{side}_pts_regular'] for r in table))
        print(side,'gap / dup',Counter((r[f'{side}_repeated_pts'],r[f'{side}_gaps_over_1_5_nominal_frames']) for r in table))
    for r in table:
        if not r['playback_elapsed_time_matches_original_within_1ms']:
            print('Unverified',r['video_id'],r['original_origin'],r['original_probe_error'],r['playback_probe_error'],
                  r['playback_preparation'],r['max_elapsed_pts_difference_s'])


if __name__ == '__main__':
    main()
