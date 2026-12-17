"""One CPU inference per reference image. Only the existing approval route persists regions."""

from functools import lru_cache
from pathlib import Path
from threading import Lock
import hashlib, os, tempfile, urllib.request
import cv2
import numpy as np

REV = "21b3847fae21ddee674abd31129307b6a1235bd9"
URL = f"https://huggingface.co/nvidia/segformer-b0-finetuned-cityscapes-1024-1024/resolve/{REV}/"
LOCK = Lock()


def asset(name, sha):
    folder = Path.home() / ".cache/cyclescope/segformer-b0"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == sha:
        return target
    with urllib.request.urlopen(URL + name, timeout=60) as response:
        content = response.read(17000000)
    if hashlib.sha256(content).hexdigest() != sha:
        raise RuntimeError("Segmentation checkpoint failed integrity verification.")
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
        f.write(content)
    os.replace(f.name, target)
    return target


@lru_cache(maxsize=1)
def model():
    import torch
    from transformers import SegformerConfig, SegformerForSemanticSegmentation

    config = asset(
        "config.json",
        "649ba4afbaa11ee730b14ad5e31bd50f2e2d5be661a291e31a91512510dba8d9",
    )
    weights = asset(
        "pytorch_model.bin",
        "027ed78d8ff9c535df5a66361c92b9673cca3cb923cbeb8c5802385b6b93194c",
    )
    net = SegformerForSemanticSegmentation(SegformerConfig.from_json_file(str(config)))
    net.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    return net.eval()


def polygons(mask):
    h, w = mask.shape
    regions = []
    for label, ids in [
        ("Travel lane", [0]),
        ("Sidewalk", [1]),
        ("Grass", [9]),
        ("Terrain", [24]),
        ("Vegetation", [8]),
        ("Shared-use path", [20]),
        ("Bike lane", [21]),
        ("Shoulder", [22]),
        ("Median", [23]),
    ]:
        binary = np.isin(mask, ids).astype("uint8")
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        for contour in sorted(contours, key=lambda c: cv2.boundingRect(c)[1::-1]):
            if cv2.contourArea(contour) < h * w * 0.008:
                continue
            points = cv2.approxPolyDP(
                contour, max(2, 0.005 * cv2.arcLength(contour, True)), True
            ).reshape(-1, 2)
            if len(points) >= 3:
                regions.append(dict(type=label, points=points.tolist()))
    counts = {}
    for region in regions:
        label = region["type"]
        counts[label] = counts.get(label, 0) + 1
        region["name"] = f"{label} {counts[label]}"
    return regions


@lru_cache(maxsize=24)
def predict(content):
    import torch

    im = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        raise ValueError("No usable reference picture.")
    h, w = im.shape[:2]
    rgb = cv2.cvtColor(cv2.resize(im, (768, 512)), cv2.COLOR_BGR2RGB)
    x = torch.from_numpy(rgb).float().div(255)
    x = (x - torch.tensor([0.485, 0.456, 0.406])) / torch.tensor([0.229, 0.224, 0.225])
    with torch.inference_mode():
        logits = model()(pixel_values=x.permute(2, 0, 1)[None]).logits
        mask = (
            torch.nn.functional.interpolate(
                logits, size=(h, w), mode="bilinear", align_corners=False
            )[0]
            .argmax(0)
            .numpy()
        )
    return classify_terrain(mask, im)


def classify_terrain(mask, im):
    # Cityscapes terrain includes dirt and gravel. Never overwrite pavement
    # merely because its paint or reflected light has a green tint.
    result = mask.copy()
    hsv = cv2.cvtColor(cv2.GaussianBlur(im, (7, 7), 0), cv2.COLOR_BGR2HSV)
    green = cv2.inRange(hsv, (28, 50, 35), (88, 255, 255))
    green = cv2.morphologyEx(green, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    result[(mask == 9) & (green == 0)] = 24
    return result


def marked_lane(mask, image):
    """Find a near-side paved strip along aligned white dashes in a side view."""
    h, w = mask.shape
    white = cv2.inRange(image, (178, 178, 178), (255, 255, 255))
    centers = []
    for c in cv2.findContours(white, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, b, d = cv2.boundingRect(c)
        if (
            h * 0.35 < y < h * 0.83
            and 0.025 * w < b < 0.14 * w
            and 3 <= d <= 0.04 * h
            and b >= 3 * d
            and cv2.contourArea(c) > 0.32 * b * d
        ):
            centers.append((x + b / 2, y + d / 2))
    if len(centers) < 4:
        return
    pts = np.array(centers)
    best = None
    for x, y in centers:
        for u, v in centers:
            if u - x < w * 0.45 or abs(v - y) > 0.3 * (u - x):
                continue
            line = y + (pts[:, 0] - x) * (v - y) / (u - x)
            group = pts[abs(pts[:, 1] - line) < 0.012 * h]
            if (
                len(group) >= 4
                and np.ptp(group[:, 0]) > 0.5 * w
                and (best is None or len(group) > len(best))
            ):
                best = group
    if best is None:
        return
    slope, offset = np.polyfit(best[:, 0], best[:, 1], 1)
    rows, cols = np.indices(mask.shape)
    dist = rows - (slope * cols + offset)
    near = (dist > 0) & (dist < h * 0.06)
    if np.mean(mask[near] == 0) < 0.65:
        return
    # Follow the outer edge of the connected pavement, stopping at a
    # solid white boundary where one separates parking from the lane.
    solid = cv2.morphologyEx(
        white, cv2.MORPH_OPEN, np.ones((1, max(9, w // 65)), np.uint8)
    )
    stop = np.zeros_like(white)
    for c in cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        if cv2.boundingRect(c)[2] > 0.15 * w:
            cv2.drawContours(stop, [c], -1, 255, -1)
    # Smooth short segmentation breaks on neutral asphalt, using appearance
    # to bridge occlusions. Stop at curb shadows and the timestamp strip.
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    pavement = (hsv[:, :, 1] < 65) & (hsv[:, :, 2] > 65)
    support = cv2.blur(pavement.astype(np.float32), (25, 15)) > 0.55
    barriers = (
        ((stop > 0) & (dist > 0.05 * h))
        | ((~support) & (dist > 0.025 * h))
        | (rows >= 0.92 * h)
    )
    strip = (dist >= 0) & (barriers.cumsum(axis=0) == 0) & ~np.isin(mask, [8, 9])
    strip = cv2.morphologyEx(
        strip.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 15), np.uint8)
    ).astype(bool)
    if 0.04 * h < np.median(strip.sum(axis=0)) < 0.45 * h:
        mask[strip] = 21


def refine(mask, location, gate, facilities, image=None):
    mask = mask.copy()
    h, w = mask.shape
    # Prefer workbook labels over generic words in the camera name.
    aliases = {"path": "shared-use path", "trail": "shared-use path"}
    priority = [aliases.get(f.strip().lower(), f.strip().lower()) for f in facilities]
    hints = priority or [location.lower()]
    kinds = {"bike lane": 21, "path": 20, "trail": 20, "shoulder": 22}
    candidates = [code for label in hints for word, code in kinds.items() if word in label]
    if image is not None and 21 in candidates:
        marked_lane(mask, image)
    # An ambiguous workbook cannot identify which facility a single gate spans.
    kind = candidates[0] if len(set(candidates)) == 1 and len(hints) == 1 else None
    if kind and not np.any(mask == kind) and gate and gate.get("lines"):
        # Restrict relabeling to a separated paved component intersecting this gate.
        paved = np.isin(mask, [0, 1]).astype("uint8")
        paved = cv2.morphologyEx(paved, cv2.MORPH_OPEN, np.ones((13, 13), np.uint8))
        _, ids = cv2.connectedComponents(paved)
        lines = np.asarray(gate["lines"], float)
        center = lines.mean(axis=(0, 1))
        x, y = np.clip(np.rint(center).astype(int), [0, 0], [w - 1, h - 1])
        region = ids == ids[y, x]
        if ids[y, x] and region.sum() < 0.5 * w * h:
            mask[region] = kind
    # A grass strip between two broad roadway bands is a possible median.
    n, ids, stats, _ = cv2.connectedComponentsWithStats((mask == 9).astype("uint8"))
    for i in range(1, n):
        x, y, b, d, _ = stats[i]
        if b < w * 0.55 or y < 15 or y + d > h - 15:
            continue
        if all(
            np.mean(band == 0) > 0.5
            for band in (mask[max(0, y - 35) : y], mask[y + d : y + d + 35])
        ):
            mask[ids == i] = 23
    def priority_rank(region):
        label = region["type"].lower()
        return priority.index(label) if label in priority else len(priority)

    return sorted(polygons(mask), key=priority_rank)


def proposals(path, location, gate, facilities):
    with LOCK:
        content = Path(path).read_bytes()
        return refine(
            predict(content),
            location,
            gate,
            facilities,
            cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR),
        )
