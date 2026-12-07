"""Canonical labels for current speed views and exports."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'config/speed_methodologies.json'
REGISTRY = json.loads(PATH.read_text())
ATOMIC = tuple(key for key in REGISTRY if key not in ('current', 'excel', 'manual'))
HISTORICAL = {
    'original_box': 'original_box', 'direction_shift': 'frozen', 'logistic': 'classifier_a',
    'resnet18': 'resnet18_128', 'line_strip': 'line_strip', 'pose': 'pose_b',
}
