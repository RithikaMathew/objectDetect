from recover import *
from collections import defaultdict

cv2.setNumThreads(2)


def run(v):
    cap, n, d, t = inputs(v)
    index = defaultdict(list)
    for k, fs in t.items():
        for f, b in fs.items():
            index[int(f)].append((k, b))
    groups = defaultdict(dict)
    for j, (f, r) in enumerate(d):
        a = sorted([(iou(r["box"], b), k) for k, b in index[f]], reverse=True)
        if a and a[0][0] >= 0.4:
            if len(a) > 1 and a[1][0] >= a[0][0] - 0.1:
                continue
            k = a[0][1]
        else:
            k = "solo" + str(j)
        if f not in groups[k] or groups[k][f]["score"] < r["score"]:
            groups[k][f] = r
    tasks = []
    for k, g in groups.items():
        fs = sorted(g)
        for j, f in enumerate(fs):
            for s in (-1, 1):
                adj = fs[j + s] if 0 <= j + s < len(fs) else None
                dist = min(150, abs(f - adj) - 1 if adj != None else 150)
                if dist:
                    tasks.append((f, s, k, dist))
    out = defaultdict(list)
    cache = {}
    for f, s, k, dist in sorted(tasks):
        a, b = sorted([f, max(0, min(n - 1, f + s * dist))])
        if a not in cache or b not in cache:
            cache = {
                i: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
                for i, im in read(cap, max(0, f - 150), min(n - 1, f + 400)).items()
            }
        if f not in cache:
            continue
        pred = follow(
            {i: cache[i] for i in range(a, b + 1) if i in cache},
            {f: groups[k][f]["box"]},
            s,
        )
        for i, box in pred.items():
            if any(h != k and iou(box, bx) > 0.5 for h, bx in index[i]):
                break
            out[i].append([k, f, box])
    cap.release()
    return dict(groups=groups, out=out)


for v in sys.argv[1:] or json.load(open(D / "videos.json")):
    dest = D / ("flow-" + v + ".json")
    if dest.exists():
        continue
    dest.write_text(json.dumps(run(v)))
    print(v, flush=True)
