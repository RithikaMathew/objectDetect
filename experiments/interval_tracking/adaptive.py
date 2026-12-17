"""Evaluate the short-distance exception on saved evidence, without new tracking."""

import sys, json
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "trajectory_review"))
import evaluate as historical

# Fresh interpreter only. Change no study files or live configuration.
trial = (12, 0.6, 5.5, 1, 0.25)
original = historical.loose
rows = []
try:
    for r in json.loads((D.parent / "trajectory_review/dev.json").read_bytes()):
        if r["video"] != "eaa6b9cbc7" or r["track"] != "4":
            continue
        assert historical.OUT == D.parent / "trajectory_review"
        for limits in [(12, 0.6, 6, 1, 0.25), trial]:
            historical.loose = limits
            rows.append(
                dict(
                    limits=limits,
                    fit=historical.predict(json.loads(json.dumps(r)))["loose"],
                )
            )
finally:
    historical.loose = original
(D / "adaptive.json").write_text(json.dumps(rows, indent=2))
