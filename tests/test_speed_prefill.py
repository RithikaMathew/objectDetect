"""Ensure all eligible cyclists are queued without opening a rider view."""
import json
from threading import Event

from cyclescope.service import gate_speed, speed_method_jobs as jobs


def test_prefill_discovers_multiple_videos_and_skips_protected_jobs(tmp_path, monkeypatch):
    gate = {'lines': [[[0, 0], [0, 1]], [[1, 0], [1, 1]]]}
    monkeypatch.setattr(gate_speed, 'config', lambda root, state: state.get('timing_gate'))
    monkeypatch.setattr(jobs, 'versions', lambda: {'fixture': '1'})
    monkeypatch.setattr(jobs.speed_methods, 'partition',
                        lambda video: 'test' if video == 'b-holdout' else None)

    def write(video, **options):
        folder = tmp_path / video
        folder.mkdir()
        state = {'status': 'ready', 'id': video, 'timing_gate': gate, 'tracks': [
            {'id': 1, 'cls': 'cyclist'},
            {'id': 2, 'cls': 'cyclist'},
            {'id': 3, 'cls': 'cyclist', 'suppressed': True},
            {'id': 4, 'cls': 'car'},
        ], **options}
        (folder / 'state.json').write_text(json.dumps(state))

    write('a-reviewed')
    write('b-holdout')
    write('c-baxter', camera_view_name='Baxter')
    write('cc-blind', speed_review_protocol='manual_first')
    write('d-new-location')
    write('e-no-gate', timing_gate=None)
    write('f-research', research_label_only=True)
    stop = Event()
    calls = []

    def enqueue(folder, state, track, saved_gate, *, background):
        assert background and saved_gate == gate
        calls.append((state['id'], track['id']))
        if state['id'] == 'd-new-location' and track['id'] == 2:
            stop.set()
        return {'status': 'ready'}

    monkeypatch.setattr(jobs, 'enqueue', enqueue)
    jobs.prefill(tmp_path, stop, idle_interval=0)
    assert calls == [('a-reviewed', 1), ('a-reviewed', 2),
                     ('c-baxter', 1), ('c-baxter', 2),
                     ('d-new-location', 1), ('d-new-location', 2)]
