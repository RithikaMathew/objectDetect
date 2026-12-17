from diagnostic import *


def fingerprint():
    h = hashlib.sha256()
    for p in sorted(HERE.glob("*.py")) + [
        HERE.parent / "boundary_speed" / f
        for f in (
            "phase1.py",
            "phase2.py",
            "coverage_run.py",
            "candidates.py",
            "score.py",
        )
    ]:
        h.update(p.read_bytes())
    return h.hexdigest()


if __name__ == "__main__":
    stage = sys.argv[1]
    lock = DEST / "frozen.sha256"
    if stage == "dev":
        rows = list(dev())
        assert len(rows) == 374 * 8
        save("dev_detail", rows)
        save("dev_summary", list(summarize(rows)))
        lock.write_text(fingerprint())
    elif stage == "baxter":
        assert lock.read_text() == fingerprint()
        rows = list(baxter())
        assert len(rows) == 114 * 8
        save("baxter_detail", rows)
        save("baxter_summary", list(summarize(rows))[:16])
        print(
            Counter(
                r["cache"].split()[0]
                for r in rows
                if r["unit"] == "mph" and r["method"] == "pose"
            )
        )
    else:
        raise ValueError(stage)
