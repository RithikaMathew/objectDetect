"""Verify playback and run the unchanged, frozen worker on one detector snapshot."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter

import numpy as np

HERE = Path(__file__).resolve().parent
TIRE = HERE.parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(TIRE / 'live_deployment')]


def digest(path):
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            sha.update(block)
    return sha.hexdigest()


def run(index, work):
    from infer import evaluate, load, DESIGN, windows
    from frozen_supplement import reference_boxes
    import torch

    inputs = load(work / 'inputs.json')
    item = inputs[index]
    vid = item['id']
    output = work / 'results' / f'{vid}.json'
    if output.is_file():
        return
    source = Path(item['playback'])
    video = work / 'playbacks' / f'{vid}.mp4'
    if not video.exists():
        temporary = video.with_suffix(f'.{os.getpid()}.part')
        try:
            shutil.copyfile(source, temporary)
            if digest(temporary) != item['input_sha256']:
                raise ValueError(f'Playback hash differs for {vid}')
            temporary.replace(video)
        finally:
            temporary.unlink(missing_ok=True)
    if digest(video) != item['input_sha256']:
        raise ValueError(f'Playback hash differs for {vid}')

    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_packets',
        '-show_streams', '-show_entries', 'stream=width,height,nb_frames:packet=pts_time',
        '-of', 'json', str(video)]))
    stream = probe['streams'][0]
    meta = item['meta']
    times = np.sort([float(packet['pts_time']) for packet in probe['packets']])
    if (len(times) != meta['frames'] or int(stream['nb_frames']) != meta['frames']
            or [stream['width'], stream['height']] != [meta['width'], meta['height']]
            or not np.all(np.isfinite(times)) or not np.all(np.diff(times) > 0)):
        raise ValueError(f'Playback frame alignment failed for {vid}')
    times -= times[0]
    expected = item['saved_pts']
    difference = None
    if expected:
        if len(expected) != len(times):
            raise ValueError(f'Saved timestamp count differs for {vid}')
        difference = float(np.max(np.abs(times - (np.asarray(expected) - expected[0]))))
        if difference > .001:
            raise ValueError(f'Playback timestamps differ by {difference:g}s for {vid}')
        # Preserve the pinned clock when it agrees with playback.
        times = expected
    else:
        times = times.tolist()
    torch.set_num_threads(2)
    supplement = load(DESIGN)['support_upgrade']
    gate = item['gate']
    tracks = item['tracks']
    results = {}
    start = perf_counter()
    for track in tracks:
        if track['cls'] != 'cyclist':
            continue
        rider_start = perf_counter()
        active_frames = {frame for window in windows(track, gate['lines'], meta, supplement)
                         for frame in window['slots']}
        peers = reference_boxes(tracks, active_frames, exclude_track=track['id'])
        estimates = evaluate(dict(protected=False, track=track, gate=gate, meta=meta,
                                  video=str(video), times=times, site=item['site'],
                                  other_boxes=peers))
        results[str(track['id'])] = dict(methods=estimates['methods'], components=estimates['timings'],
                                         elapsed_s=perf_counter()-rider_start)
        print(vid, track['id'], 'done', flush=True)
    report = dict(video=vid, site=item['site'], sha256=item['input_sha256'], frames=meta['frames'],
                  max_saved_pts_difference_s=difference, clock='saved PTS' if expected else 'playback PTS',
                  cpu=next((line.partition(':')[2].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                            if line.startswith('model name')), 'unavailable'),
                  torch=torch.__version__, elapsed_s=perf_counter()-start, tracks=results)
    temporary = output.with_suffix(f'.{os.getpid()}.part')
    temporary.write_text(json.dumps(report, allow_nan=False)+'\n')
    temporary.replace(output)


if __name__ == '__main__':
    run(int(sys.argv[1]), Path(sys.argv[2]))
