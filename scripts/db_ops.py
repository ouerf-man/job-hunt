# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = []
# ///
"""Turn ranked jobs + versions of existing job docs into db_write batch files. Pure, no network.

Usage: uv run db_ops.py JOBS.json EXISTING.json OUT_DIR [--today YYYY-MM-DD]
EXISTING.json: [{"id": "<job id>", "version": <int>}, ...] for docs already under jobs/.
OUT_DIR gets batch-01.json, batch-02.json, ... (indented, 20 ops each); the file list is printed.
Send each file as one db_write call, 2 s apart.
New jobs are written whole (description cut to 600 chars). Jobs already on the page only get
the fields the search recomputes (MERGE_KEYS), so status and the added date are never touched.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

DROP = {"visaTag"}
MERGE_KEYS = ("score", "reasons", "yearsAsked", "visa", "langRequired")
DESC_MAX = 600
BATCH_SIZE = 20


def job_doc(job: dict, today: str) -> dict:
    doc = {k: v for k, v in job.items() if k not in DROP}
    if doc.get("description"):
        doc["description"] = doc["description"][:DESC_MAX]
    doc["updated"] = today
    return doc


def build_ops(jobs: list[dict], existing: list[dict], today: str) -> list[dict]:
    versions = {e["id"]: e["version"] for e in existing}
    ops = []
    for j in jobs:
        path, doc = f"jobs/{j['id']}", job_doc(j, today)
        if j["id"] in versions:
            data = {k: doc[k] for k in MERGE_KEYS if k in doc}
            data["updated"] = today
            ops.append({"op": "merge", "path": path, "ifVersion": versions[j["id"]], "data": data})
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
    existing = json.loads(Path(a.existing).expanduser().read_text(encoding="utf-8"))
    ops = build_ops(jobs, existing, a.today)
    files = write_batches(Path(a.out_dir).expanduser(), batches(ops))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    docs = write_doc_files(Path(a.out_dir).expanduser(), ops)
    print(f"{len(ops)} ops in {len(files)} batch files")
    for f in files:
        print(f)
    print(f"or, for db_write_files (up to 50 files a call): {docs}")


if __name__ == "__main__":
    main()
