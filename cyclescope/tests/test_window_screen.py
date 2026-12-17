from copy import deepcopy
import numpy as np
from cyclescope.service import (
    interaction_windows as windows,
    estimated_interactions as est,
    facility_drafts,
)
from tests.test_pixel_interactions import state


def test_vehicle_context_includes_both_boundaries():
    times = list(range(60))

    def track(n, f):
        return dict(
            id=n,
            cls="car" if n else "cyclist",
            source="repository",
            observations=[dict(frame=f + 1)],
        )

    s = dict(
        tracks=[track(0, 30), track(1, 20), track(2, 40), track(3, 19), track(4, 41)]
    )
    selected, skipped = windows.select(s, times, 10)
    assert [t["id"] for t in selected] == [0, 1, 2] and skipped == 2


def test_hidden_and_superseded_boxes_not_recovered(tmp_path):
    s = state()
    t = s["tracks"][0]
    boxes = [[f, 28 + 2 * f, 10, 32 + 2 * f, 30] for f in range(10)]
    t.update(
        source="manual",
        keys={"0": boxes[0][1:]},
        boxes=boxes,
        observations=[],
        tracking_boxes=boxes[1:],
    )
    initial = deepcopy(s)
    events, info = est.analyze(tmp_path, s)
    assert s == initial
    assert info["corrected_screen"]["additional_pairs"] == 1
    assert (
        events[0]["metrics"]["estimate_provenance"]["method"]
        == "corrected_tracker_image_timing_v1"
    )
    t["boxes"] = boxes[:1]
    assert not list(est.corrected_tracks(s, s["meta"]["frame_timestamps_s"]))
    t.update(boxes=boxes, deleted=True)
    assert not list(est.corrected_tracks(s, s["meta"]["frame_timestamps_s"]))


def test_regions_have_distinct_names():
    mask = np.full((100, 100), 10)
    mask[5:25] = 9
    mask[70:85] = 9
    assert [r["name"] for r in facility_drafts.polygons(mask)] == ["Grass 1", "Grass 2"]


def test_terrain_needs_color_and_semantic_support():
    mask = np.full((100, 180), 9, np.uint8)
    image = np.full((100, 180, 3), 140, np.uint8)
    assert not (facility_drafts.classify_terrain(mask, image) == 9).any()
    image[:] = (35, 115, 30)
    mask[:, :90] = 0
    result = facility_drafts.classify_terrain(mask, image)
    assert (result[:, :90] == 0).all() and (result[:, 90:] == 9).all()


def test_bike_lane_requires_markings_and_facility_hint():
    mask = np.zeros((480, 720), np.uint8)
    image = np.full((480, 720, 3), 120, np.uint8)

    def bike_lanes(hints):
        return [r for r in facility_drafts.refine(mask, "Road", None, hints, image)
                if r["type"] == "Bike lane"]

    assert not bike_lanes(["Bike Lane"])
    for x in range(40, 700, 100):
        image[265:272, x:x+35] = 240
    assert not bike_lanes([])
    assert len(bike_lanes(["Bike Lane"])) == 1


def test_vehicle_in_long_cyclist_gap_is_skipped():
    cyclist = dict(id=1, cls="cyclist", source="repository",
                   observations=[dict(frame=1), dict(frame=31, coasted=1), dict(frame=61)])
    car = dict(id=2, cls="car", source="repository", observations=[dict(frame=31)])
    timing = {}
    tracks, skipped = windows.select(dict(tracks=[cyclist, car]), list(range(61)), 10,
                                     diagnostics=timing)
    assert tracks == [cyclist] and skipped == 1
    assert timing["closest_skipped_s"] == 30
    assert not windows.near([dict(t=0), dict(t=60)], [dict(t=30)], 10)
    assert windows.near([dict(t=0), dict(t=60)], [dict(t=50)], 10)


def test_restrict_long_vehicle_preserves_fit_context_and_breaks():
    rows = [dict(t=i/10, run=0, frame=i) for i in range(601)]
    subjects = [(dict(cls="cyclist"), [rows[150], rows[450]])]
    _, kept = windows.restrict_vehicles(subjects, [(dict(id=3), rows)],
                                         ["cyclist_vehicle"], 10)[0]
    assert [r["frame"] for r in kept] == list(range(45,256))+list(range(345,556))
    assert kept[-1]["run"] == 1 and rows[-1]["run"] == 0


def test_workbook_first_without_inventing_boundaries():
    mask = np.zeros((200, 300), np.uint8)
    mask[100:120] = 2  # separated paved strip at the timing gate
    mask[120:] = 1
    gate = {"lines": [[[50, 120], [50, 180]], [[220, 120], [220, 180]]]}
    for facility, label in [("Sidewalk", "Sidewalk"), ("Travel Lane", "Travel lane"),
                            ("Path", "Shared-use path"), ("Bike Lane", "Bike lane")]:
        regions = facility_drafts.refine(mask, "Example Path", gate, [facility])
        assert regions[0]["type"] == label
    regions = facility_drafts.refine(mask, "Example Path", None, ["Bike Lane"])
    assert {r["type"] for r in regions} == {"Sidewalk", "Travel lane"}
