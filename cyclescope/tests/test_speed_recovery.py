from cyclescope.service import speed_recovery as sr


def test_stall_both_ends_and_protected_keys():
    meta = dict(width=100, height=100)
    times = [i / 10 for i in range(14)]
    boxes = {i: [min(i * 20, 80), 30, min(i * 20, 80) + 20, 60] for i in range(14)}
    assert sr.stagnant(boxes, meta, times, set()) == set(range(4, 14))
    assert sr.stagnant(boxes, meta, times, {7}) == set()
    assert sr.stagnant(
        {13 - i: b for i, b in boxes.items()}, meta, times, set()
    ) == set(range(10))
    assert not sr.stagnant(
        {i: [x, 4 * i, u, 4 * i + 30] for i, (x, y, u, v) in boxes.items()},
        meta,
        times,
        set(),
    )


def test_recovery_preserves_each_hit_and_labels_assistance():
    ctx = ({1: []}, {1: []}, {}, {}, [0, 1], {}, {}, 0, {"keys": {"1": []}})
    methods = {
        "original_box": {"1": dict(frame=1)},
        "track_based": {"1": dict(frame=1), "2": dict(frame=1.5)},
    }
    result = sr.apply(methods, {"track_based": {"1": dict(frame=0)}}, {}, ctx, 0, None)
    assert result["original_box"]["1"]["assistance"] == "automatic"
    a, b = result["track_based"].values()
    assert (
        a["frame"] == 1
        and a["origin"] == "observed"
        and a["assistance"] == "human-assisted"
    )
    assert (
        b["frame"] == 1.5 and b["origin"] == "extrapolated" and b["confidence"] == "low"
    )
    assert "origin" not in methods["track_based"]["1"]
