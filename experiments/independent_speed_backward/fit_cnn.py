"""Experimental fold-only ResNet18 refits using the same training pixels for both arms."""

from time import perf_counter
from evidence import cohort, read, R3, WORK, infer, np
import torch
import torch.nn.functional as F
from torchvision.models import resnet18


def model():
    net = resnet18(weights=None)
    net.load_state_dict(
        torch.load(
            R3 / "cnn/resnet18-f37072fd.pth", map_location="cpu", weights_only=True
        )
    )
    original = net.conv1
    net.conv1 = torch.nn.Conv2d(4, 64, 7, 2, 3, bias=False)
    with torch.no_grad():
        net.conv1.weight[:, :3] = original.weight
        net.conv1.weight[:, 3:].zero_()
    net.fc = torch.nn.Linear(512, 1)
    return net


def fit(fold, records, device):
    cfg = read(R3 / "cnn/design.json")
    plan = next(
        p
        for p in read(R3 / "cnn/plan.json")
        if (p["size"], p["fraction"], p["fold"], p["seed"])
        == (128, 1, fold, cfg["seed"])
    )
    x, y, hold = [], [], []
    for k, r in records.items():
        if r["video"] not in plan["train"]:
            continue
        if r["fold"] == fold:
            raise PermissionError("Training video overlaps evaluation fold")
        with np.load(WORK / f"{k}-0.npz") as d:
            if "cnn_f" not in d:
                continue
            offsets = d["cnn_f"] - r["human_frame"]
            keep = abs(offsets) > cfg["exclusion_frames"]
            x.extend(d["cnn"][keep])
            y.extend(offsets[keep] > 0)
            hold.extend([r["video"] in plan["inner_validation"]] * int(keep.sum()))
    rng = np.random.default_rng(cfg["seed"])
    torch.manual_seed(cfg["seed"])
    net = model().to(device, memory_format=torch.channels_last)
    optim = torch.optim.AdamW(
        net.parameters(), lr=cfg["learning_rate"], weight_decay=cfg["weight_decay"]
    )
    frames = torch.from_numpy(np.asarray(x))
    y = np.array(y, dtype=np.float32)
    ids = np.flatnonzero(hold)
    parts = [np.flatnonzero((y == cls) & ~np.asarray(hold)) for cls in (0, 1)]
    if len(np.unique(y[ids])) != 2 or min(map(len, parts)) == 0:
        raise ValueError("Both classes required in fitting and validation")
    bs = cfg["train_batch"]
    n = min(sum(map(len, parts)), cfg["samples_per_epoch_cap"]) // 2

    def loss(batch, augment):
        images = infer.prep(frames[batch], augment).to(device)
        logits = net(images).flatten()
        return F.binary_cross_entropy_with_logits(
            logits, torch.from_numpy(y[batch]).to(device), reduction="none"
        )

    best = float("inf")
    for epoch in range(cfg["max_epochs"]):
        start = perf_counter()
        net.train()
        order = np.concatenate([rng.choice(p, n, replace=len(p) < n) for p in parts])
        rng.shuffle(order)
        for i in range(0, len(order), bs):
            optim.zero_grad(set_to_none=True)
            loss(order[i : i + bs], True).mean().backward()
            optim.step()
        net.eval()
        with torch.inference_mode():
            err = (
                torch.cat(
                    [loss(ids[i : i + bs], False) for i in range(0, len(ids), bs)]
                )
                .cpu()
                .numpy()
            )
        score = np.mean([err[y[ids] == c].mean() for c in (0, 1)])
        print(
            fold,
            epoch,
            round(float(score), 4),
            round(perf_counter() - start, 2),
            flush=True,
        )
        if score < best - cfg["min_delta"]:
            best = score
            selected = epoch
            state = {k: w.detach().cpu().clone() for k, w in net.state_dict().items()}
        if epoch + 1 >= cfg["min_epochs"] and epoch - selected >= cfg["patience"]:
            break
    torch.save(state, WORK / f"fold-{fold}.pt")


if __name__ == "__main__":
    torch.set_num_threads(4)
    records = cohort()
    device = (
        "mps"
        if torch.backends.mps.is_available()
        else "cuda"
        if torch.cuda.is_available()
        else "cpu"
    )
    for fold in range(3):
        fit(fold, records, device)
