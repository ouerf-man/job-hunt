# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = []
# ///
"""Turn ranked jobs + versions of existing job docs into db_write batch files. Pure, no network.

Usage: uv run db_ops.py JOBS.json EXISTING.json OUT_DIR [--today YYYY-MM-DD]
EXISTING.json: the page's jobs collection: the file(s) db_list saved with as_file (one document per line), or a
JSON list of {"id", "version", "company", "title", "place", "url"}. The last four let a job that comes back under
a slightly different name or link land on the document already there, so it keeps its status (applied, hidden...).
OUT_DIR gets batch-01.json, batch-02.json, ... (indented, 20 ops each); the file list is printed.
Send each file as one db_write call, 2 s apart.
New jobs are written whole (description cut to 600 chars in batches, 4000 in doc files). Jobs already on the page only get
the fields the search recomputes (MERGE_KEYS), so status and the added date are never touched.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import job_keys  # noqa: E402

DROP = {"visaTag"}
MERGE_KEYS = ("score", "reasons", "yearsAsked", "visa", "langRequired", "country")
DESC_MAX = 600
DESC_MAX_FILES = 4000
BATCH_SIZE = 20


def job_doc(job: dict, today: str, desc_max: int = DESC_MAX) -> dict:
    doc = {k: v for k, v in job.items() if k not in DROP}
    if doc.get("description"):
        doc["description"] = doc["description"][:desc_max]
    doc["updated"] = today
    return doc


def load_existing(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    if text.startswith("["):
        return json.loads(text)
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return [{**(r.get("data") or {}), "id": r["id"].split("/")[-1], "version": r["version"]}
            for r in rows if "id" in r and "version" in r]


def build_ops(jobs: list[dict], existing: list[dict], today: str, desc_max: int = DESC_MAX) -> list[dict]:
    versions = {e["id"]: e["version"] for e in existing}
    known = {}
    # Jobs the user already acted on win when the page holds two copies.
    for e in sorted(existing, key=lambda e: e.get("status", "new") == "new"):
        for key in job_keys(e):
            known.setdefault(key, e["id"])
    ops, used = [], set()
    for j in jobs:
        jid = j["id"] if j["id"] in versions else next((known[k] for k in job_keys(j) if k in known), j["id"])
        if jid in used:
            continue
        used.add(jid)
        path, doc = f"jobs/{jid}", job_doc(j, today, desc_max)
        if jid in versions:
            data = {k: doc[k] for k in MERGE_KEYS if k in doc}
            if desc_max > DESC_MAX and doc.get("description"):
                data["description"] = doc["description"]
            data["updated"] = today
            ops.append({"op": "merge", "path": path, "ifVersion": versions[jid], "data": data})
        else:
            ops.append({"op": "set", "path": path, "data": {**doc, "status": "new", "added": today}})
    return ops


def batches(ops: list[dict], size: int = BATCH_SIZE) -> list[list[dict]]:
    return [ops[i:i + size] for i in range(0, len(ops), size)]


def write_batches(out_dir: Path, bs: list[list[dict]]) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("batch-*.json"):
        old.unlink()
    files = []
    for i, b in enumerate(bs, 1):
        f = out_dir / f"batch-{i:02d}.json"
        f.write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
        files.append(f)
    return files


def write_doc_files(out_dir: Path, ops: list[dict]) -> Path:
    """One JSON file per document + docs.json listing them, for tools that write from files."""
    folder = out_dir / "docs"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.json"):
        old.unlink()
    index = []
    for op in ops:
        f = folder / f"{op['path'].split('/')[-1]}.json"
        f.write_text(json.dumps(op["data"], ensure_ascii=False), encoding="utf-8")
        index.append({**{k: v for k, v in op.items() if k != "data"}, "file_path": str(f.resolve())})
    out = out_dir / "docs.json"
    out.write_text(json.dumps(index, indent=1), encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs")
    ap.add_argument("existing")
    ap.add_argument("out_dir")
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    jobs = json.loads(Path(a.jobs).expanduser().read_text(encoding="utf-8"))["jobs"]
    existing = load_existing(Path(a.existing).expanduser())
    ops = build_ops(jobs, existing, a.today)
    files = write_batches(Path(a.out_dir).expanduser(), batches(ops))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    docs = write_doc_files(Path(a.out_dir).expanduser(), build_ops(jobs, existing, a.today, DESC_MAX_FILES))
    new = sum(op["op"] == "set" for op in ops)
    print(f"{new} new jobs, {len(ops) - new} already on the page")
    print(f"{len(ops)} ops in {len(files)} batch files")
    for f in files:
        print(f)
    print(f"or, for db_write_files (up to 50 files a call): {docs}")


if __name__ == "__main__":
    main()
