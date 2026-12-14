"""Read video stream metadata and packet timestamps, without running models."""
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import tempfile
import zipfile

ARCHIVE = '/orange/xiangyan/rithika/vision/MioVision_Data.zip'
SHARDS = 8


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            result.update(block)
    return result.hexdigest()


def probe(path):
    args = ['ffprobe', '-v', 'error', '-select_streams', 'v:0']
    metadata = subprocess.check_output(args + ['-show_entries',
        'stream=codec_name,r_frame_rate,avg_frame_rate,nb_frames,duration,time_base,start_time:format=duration',
        '-of', 'json', str(path)], text=True)
    doc = json.loads(metadata)
    stream = doc['streams'][0]
    packets = subprocess.check_output(args + ['-show_packets', '-show_entries', 'packet=pts',
        '-of', 'csv=p=0', str(path)], text=True)
    keys = [line.split(',')[0] for line in packets.splitlines() if line.strip()]
    ticks = sorted(int(key) for key in keys if key not in ('N/A', ''))
    unit = float(Fraction(stream['time_base']))
    rate = stream['r_frame_rate']
    if rate == '0/0':
        rate = stream['avg_frame_rate']
    expected = float(1 / Fraction(rate))
    gaps = [(b-a)*unit for a,b in zip(ticks,ticks[1:])]
    doc = dict(stream, format_duration=doc['format'].get('duration'), packets=len(keys),
               pts_count=len(ticks), missing_pts=len(keys)-len(ticks), first_pts_s=ticks[0]*unit,
               min_s=min(gaps), median_s=median(gaps), max_s=max(gaps),
               duplicate_pts=sum(gap==0 for gap in gaps),
               gap_over_1_5_frame=sum(gap>1.5*expected for gap in gaps),
               short_positive_intervals=sum(0<gap<.5*expected for gap in gaps),
               regular=all(abs(gap-expected)<=max(unit*1.01,0.000002) for gap in gaps),
               sha256=digest(path))
    return doc, [(value-ticks[0])*unit for value in ticks]


def compare(source, playback, selection_start):
    # Search around the requested trim boundary. Compare every relative PTS
    # in the playback with the equally indexed original presentation sample.
    from bisect import bisect_left
    anchor = bisect_left(source, selection_start)
    starts = range(max(0, anchor-3), min(anchor+4, len(source)-len(playback)+1))
    if not starts:
        return {}
    def test(i):
        offset = source[i]
        errors = [received-(actual-offset) for received,actual in zip(playback, source[i:i+len(playback)])]
        return (max(map(abs,errors)), abs(offset-selection_start), offset, errors[-1])
    peak, _, offset, drift = min(test(i) for i in starts)
    return dict(aligned_source_start_s=offset, pts_max_abs_difference_s=peak,
                pts_end_drift_s=drift, compared_frames=len(playback))


def main():
    groups = defaultdict(list)
    for row in json.loads(Path('inputs.json').read_text()):
        groups[row['archive_recording']].append(row)
    shard = int(os.environ['SLURM_ARRAY_TASK_ID'])
    with Path(f'part-{shard}.jsonl').open('w') as out, tempfile.TemporaryDirectory(
            dir=os.environ.get('SLURM_TMPDIR') or None) as temp, zipfile.ZipFile(ARCHIVE) as archive:
        for name in sorted(groups)[shard::SHARDS]:
            original = Path(name)
            source = 'HiPerGator source file'
            try:
                if not original.is_file():
                    member = name.split('/pilot_clips/',1)[1]
                    original = Path(temp)/'source.mp4'
                    with archive.open(member) as reader, original.open('wb') as dest:
                        shutil.copyfileobj(reader, dest, 1048576)
                    source = 'Original ZIP member'
                original_info, original_times = probe(original)
            except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
                original_info, original_times = {'error':str(exc)}, []
            for row in groups[name]:
                playback = Path(row['remote_playback'])
                receipt = playback.with_name('source-window.json')
                try:
                    clip_info, clip_times = probe(playback)
                    window = json.loads(receipt.read_text()) if receipt.is_file() else {}
                    start = window.get('selected_start_s', row['selection_start_s'])
                    aligned = compare(original_times, clip_times, start) if original_times else {}
                except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
                    clip_info, window, aligned = {'error':str(exc)}, {}, {}
                out.write(json.dumps(dict(video_id=row['video_id'],original_origin=source,
                    original=original_info,playback=clip_info,window=window,alignment=aligned))+'\n')
                out.flush()


if __name__ == '__main__':
    main()
