from pathlib import Path
import base64, json, hashlib

D = Path(__file__).resolve().parent
out = D.parents[1] / "reports/correction_pilot"
out.mkdir(exist_ok=True)
template = (D / "template.html").read_text()
data = (D / "preview.json").read_text()
checks = (D / "completeness.json").read_text()
images = {
    p.stem: "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()
    for p in sorted((D / "images").glob("*.jpg"))
}
assert len({r["id"] for r in json.loads(data)}) == len(json.loads(data))
html = (
    template.replace(
        "__VERSION__", hashlib.sha256((data + checks).encode()).hexdigest()[:12]
    )
    .replace("__DATA__", data)
    .replace("__CHECKS__", checks)
    .replace("__PICTURES__", json.dumps(images))
)
(out / "preview.html").write_text(html)
