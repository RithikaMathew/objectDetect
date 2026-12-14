import numpy as np
import pytest
from rules import transition, geometry, ridge_features, fit_ridge, ridge


@pytest.fixture(autouse=True)
def temporary_directory(monkeypatch, tmp_path):
    monkeypatch.setenv("CYCLE_DEV_DIR", str(tmp_path))


def test_classifier_checks():
    frames = np.arange(8)
    assert transition(frames, [0, 0, 0, 0, 1, 1, 1, 1], "logistic")[0] == 3.5
    assert transition(frames, [0] * 8, "logistic")[1]["reason"].startswith("end median")
    assert transition(frames, np.linspace(0.1, 0.4, 8), "resnet18")[1][
        "reason"
    ].startswith("no upward")
    assert transition(np.r_[0:4, 10:14], [0] * 4 + [1] * 4, "line_strip")[1][
        "reason"
    ].startswith("all transitions")
    assert transition(np.arange(12), [0] * 3 + [1] * 3 + [0] * 3 + [1] * 3, "logistic")[
        1
    ]["reason"].startswith("multiple")
    assert transition(frames, [-20] * 4 + [20] * 4, "pose")[1]["reason"].startswith(
        "contact jump"
    )


def test_gap_is_not_a_detection():
    boxes = {0: [0, 0, 2, 2], 2: [2, 0, 4, 2]}
    line = [[2, 0], [2, 8]]
    assert geometry(boxes, line, 30, "original_box")[0] is None
    assert geometry(boxes, line, 30, "track_based")[0] == 1
    assert geometry(boxes, line, 0.5, "track_based")[0] is None


def test_direct_ridge_needs_no_other_estimator():
    boxes = {i: [i, 0, i + 2, 2] for i in range(12)}
    line = [[6, 0], [6, 8]]
    frames, features = ridge_features(boxes, line, -1)
    params = fit_ridge([features], [5.5 - frames])
    assert ridge(boxes, line, -1, params)[0] == pytest.approx(5.5)


def test_supplement_confirmation_and_isolation():
    from evidence import confirm, isolate

    assert set(confirm({1: [], 4: [], 6: [], 10: []}, {0: []})) == {1, 4, 6}
    frame = np.ones((20, 20, 3), np.uint8)
    isolated = isolate(frame, [5, 5, 12, 12], [[10, 6, 15, 12]])
    assert (isolated[5:12, 5:12] == 1).all() and (isolated[7, 13] == 114).all()
    assert (frame == 1).all()


def test_development_guard():
    from evidence import cohort, dev_guard

    with pytest.raises(PermissionError):
        dev_guard.check("not_a_development_video", dev_guard.partition())
    records = cohort()
    assert len(records) == 250
    assert not any(
        "Baxter" in r["site"] or r["split"] != "development" for r in records.values()
    )


def test_window_does_not_read_saved_contact_or_other_predictions():
    from evidence import build

    boxes = [[i, i, 0, i + 2, 2] for i in range(15)]
    track = dict(id=2, source="repository", boxes=boxes, observations=[])
    gate = dict(lines=[[[6, 0], [6, 8]], [[10, 0], [10, 8]]])
    meta = dict(fps=30)
    clean = build(track, meta, gate, 0, {})
    track.update(
        speed_contacts={"0_crossing": {"frame": 3}},
        timing_pair_contacts={"secondary": {"0_crossing": {"frame": 10}}},
        methods={"direction_shift": {"1": {"frame": 12}}},
    )
    assert clean == build(track, meta, gate, 0, {})
    assert clean["anchor"] == 5


def test_recovery_does_not_accept_ambiguous_track():
    boxes = {0: [0, 0, 2, 2], 1: [2, 0, 4, 2], 2: [0, 0, 2, 2]}
    assert geometry(boxes, [[2, 0], [2, 8]], 30, "original_box")[0] is None


def test_order_check_works_in_both_directions():
    from order_check import disagrees

    assert disagrees([10, 20], [20, 15])
    assert disagrees([20, 10], [10, 15])
    assert not disagrees([20, 10], [22, 11])
    assert not disagrees([10, 10], [22, 11])
