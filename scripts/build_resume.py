# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["pypdf>=4", "fonttools"]
# ///
"""Build a resume PDF from structured JSON and check it is ATS-safe.

Usage: uv run build_resume.py RESUME.json OUT_DIR [--job JOB.json] [--name "Company - Title"]
With --name, OUT_DIR is the parent and the folder is safe_name(NAME) inside it.
Writes OUT_DIR/resume.tex, resume.pdf, resume.txt. Prints a JSON report.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ats_score import score as ats  # noqa: E402
from resume_tex import HEADINGS, render  # noqa: E402


def safe_name(name: str, limit: int = 80) -> str:
    """Folder name that works on Windows, macOS and Linux: / \\ : * ? " < > | become "-"."""
    s = re.sub(r'[/\\:*?"<>|\x00-\x1f]', "-", str(name))
    s = re.sub(r"\s+", " ", s).strip(" .-")
    return s[:limit].strip(" .-") or "resume"


def find_tectonic() -> str | None:
    exe = "tectonic.exe" if os.name == "nt" else "tectonic"
    local = Path.home() / ".job-hunt" / "bin" / exe
    return shutil.which("tectonic") or (str(local) if local.exists() else None)


def compile_pdf(tex: Path) -> Path:
    t = find_tectonic()
    if not t:
        raise RuntimeError("Tectonic not found: run get_tectonic.py first")
    r = subprocess.run([t, "--outdir", str(tex.parent), str(tex)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("Tectonic failed:\n" + (r.stderr or r.stdout)[-2000:])
    return tex.with_suffix(".pdf")


def check_pdf(pdf: Path, lang: str, sections: list[str]) -> dict:
    from pypdf import PdfReader

    reader = PdfReader(str(pdf))
    text = "\n".join(p.extract_text() or "" for p in reader.pages)
    low = text.lower()
    h = HEADINGS.get(lang, HEADINGS["en"])
    checks = {
        "onePage": len(reader.pages) == 1,
        "textSelectable": len(text.strip()) > 200,
        "noGarbledText": "(cid:" not in text and "�" not in text,
        "standardHeadings": all(h[s].lower() in low for s in sections),
        "noImages": all(len(p.images) == 0 for p in reader.pages),
    }
    return {"pages": len(reader.pages), "checks": checks, "ok": all(checks.values()), "text": text}


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("resume")
    ap.add_argument("out_dir")
    ap.add_argument("--job")
    ap.add_argument("--name")
    a = ap.parse_args(argv)
    resume = json.loads(Path(a.resume).expanduser().read_text(encoding="utf-8"))
    out = Path(a.out_dir).expanduser()
    if a.name:
        out = out / safe_name(a.name)
    out.mkdir(parents=True, exist_ok=True)
    tex = out / "resume.tex"
    tex.write_text(render(resume), encoding="utf-8")
    pdf = compile_pdf(tex)
    sections = [s for s in ("work", "education", "skills") if resume.get(s)]
    report = check_pdf(pdf, resume.get("lang", "en"), sections)
    (out / "resume.txt").write_text(report.pop("text"), encoding="utf-8")
    report["ats"] = None
    if a.job:
        job = json.loads(Path(a.job).expanduser().read_text(encoding="utf-8"))
        report["ats"] = ats((out / "resume.txt").read_text(encoding="utf-8"),
                            job.get("title", ""), job.get("description", ""))
    report.update({"pdf": str(pdf), "tex": str(tex)})
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return report


if __name__ == "__main__":
    main()
