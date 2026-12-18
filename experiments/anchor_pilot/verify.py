from recover import *
from ultralytics import RTDETR
import time

m = RTDETR(str(ROOT / "vision3/runs/detect/finetune_runs/rtdetr_v3/weights/best.pt"))
for v in json.load(open(D / "videos.json")):
    dest = D / ("verify-" + v + ".json")
    if dest.exists():
        continue
    source = D / ("sam-" + v + ".json")
    for j in range(180):
        if source.exists():
            break
        time.sleep(1)
    f, r, out = json.load(open(source))
    cap, n, d, t = inputs(v)
    ims = read(cap, max(0, f - 90), min(n - 1, f + 90))
    cap.release()
    answers = {}
    for delta in (-60, -30, -15, 15, 30, 60):
        i = f + delta
        if str(i) not in out:
            continue
        b = out[str(i)]
        x, y = (np.array(b[:2]) + b[2:]) / 2
        size = int(max(240, 2.5 * max(b[2] - b[0], b[3] - b[1])))
        u, w = max(0, int(x - size / 2)), max(0, int(y - size / 2))
        crop = ims[i][w : w + size, u : u + size]
        result = m.predict(crop, imgsz=640, device="mps", conf=0.25, verbose=False)[0]
        answers[i] = [
            [a + u, c + w, e + u, g + w, s]
            for a, c, e, g, s, k in result.boxes.data.cpu().tolist()
            if k == 2
        ]
    dest.write_text(json.dumps(answers))
    print(v, flush=True)
