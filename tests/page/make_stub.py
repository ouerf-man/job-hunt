"""Build build/stub.html = page/index.html with a fake claude runtime, for local checks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
page = (ROOT / "page/index.html").read_text(encoding="utf-8")
fixture = json.loads((ROOT / "tests/page/fixture.json").read_text(encoding="utf-8"))
fake = (ROOT / "tests/page/fake_claude.js").read_text(encoding="utf-8")
inject = "<script>const FIXTURE = " + json.dumps(fixture).replace("<", "\\u003c") + ";</script>\n<script>" + fake + "</script>\n"
out = ROOT / "build/stub.html"
out.parent.mkdir(exist_ok=True)
out.write_text(page.replace("<head>", "<head>\n" + inject, 1), encoding="utf-8")
print(out)
