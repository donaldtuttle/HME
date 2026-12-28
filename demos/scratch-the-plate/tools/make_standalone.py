"""Step 3 (optional): inline plates.json so the page opens by double-click, with no web server."""
from pathlib import Path
root = Path(__file__).resolve().parent.parent
page = (root / "index.html").read_text(encoding="utf-8")
call = "fetch('plates.json').then(r=>r.json())"
assert page.count(call) == 1, "the data loading line in index.html changed"
data = (root / "plates.json").read_text(encoding="utf-8").replace("</", "<\\/")
(root / "standalone.html").write_text(page.replace(call, "Promise.resolve(" + data + ")"), encoding="utf-8")
print("wrote standalone.html")
