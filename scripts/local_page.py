# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = []
# ///
"""Job list as a plain file, for assistants without artifact pages (ChatGPT). Pure, no network.

Usage: uv run local_page.py add JOBS.json          add search results (jobs already listed keep their status)
       uv run local_page.py status JOB_ID STATUS   new, saved, applied, interview, offer, rejected or hidden
       uv run local_page.py show JOB_ID            print one job as JSON
Options: --store FILE (default ~/.job-hunt/jobs.json), --out FILE (default ~/Documents/Job Hunt/Jobs.html)
`add` and `status` rewrite the HTML list; open it in a browser.
"""
from __future__ import annotations

import argparse
import datetime
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from db_ops import DESC_MAX_FILES, build_ops  # noqa: E402

STATUSES = {"new": "To review", "saved": "Saved", "applied": "Applied", "interview": "Interviews",
            "offer": "Offers", "rejected": "Rejected", "hidden": "Not interested"}
ORDER = ("interview", "offer", "applied", "saved", "new", "rejected", "hidden")
REASONS = {"role": "one of your kinds of job", "skills": "mentions {n} of your skills",
           "lang_ad": "written in {lang}",
           "senior_title": "level matches your experience", "years_fit": "asks for {n}+ years",
           "years_high": "asks for {n}+ years, more than you have", "years_low": "asks for only {n}+ years",
           "visa_unknown": "does not mention visas",
           "visa": "mentions visa or relocation help", "can_work": "you need no visa there",
           "visa_tag": "listed as offering visas, the ad does not say so",
           "no_visa": "asks for an existing right to work there", "lang_required": "requires {lang}",
           "lang_ok": "requires {lang}, you speak it", "salary": "shows the salary"}
CSS = """:root{color-scheme:light dark}body{font:16px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem}
h1{margin-bottom:0}li{margin:0 0 1.1rem}ol{padding-left:1.6rem}small{opacity:.75}code{opacity:.6}"""


def add(jobs: list[dict], store: dict, today: str) -> tuple[int, int]:
    """Merge search results into the store; return (new, already listed)."""
    existing = [{**doc, "id": jid, "version": 1} for jid, doc in store.items()]
    new = 0
    ops = build_ops(jobs, existing, today, DESC_MAX_FILES)
    for op in ops:
        jid = op["path"].split("/")[-1]
        if op["op"] == "set":
            store[jid], new = op["data"], new + 1
        else:
            store[jid].update(op["data"])
    return new, len(ops) - new


def set_status(store: dict, jid: str, status: str, today: str) -> None:
    if jid not in store:
        raise SystemExit(f"No job with id {jid}")
    if status not in STATUSES:
        raise SystemExit(f"Status must be one of: {', '.join(STATUSES)}")
    store[jid].update(status=status, updated=today)
    if status == "applied":
        store[jid].setdefault("appliedAt", today)


def fit(score: float) -> str:
    return "Strong fit" if score >= 8 else "Good fit" if score >= 4 else "Low fit"


def render(store: dict) -> str:
    e = lambda v: html.escape(str(v or ""), quote=True)  # noqa: E731
    out = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           f"<title>Job Hunt</title><style>{CSS}</style><h1>Job Hunt</h1><p>{len(store)} jobs</p>"]
    for status in ORDER:
        rows = sorted((d for d in store.values() if d.get("status", "new") == status),
                      key=lambda d: -(d.get("score") or 0))
        if not rows:
            continue
        out.append(f"<h2>{STATUSES[status]} ({len(rows)})</h2><ol>")
        for d in rows:
            why = "; ".join(REASONS[r["code"]].format(n=r.get("n"), lang=str(r.get("lang", "")).upper())
                            for r in d.get("reasons") or [] if r.get("code") in REASONS)
            url, title = str(d.get("url") or ""), e(d.get("title"))
            link = f'<a href="{e(url)}">{title}</a>' if url.startswith(("https://", "http://")) else title
            facts = " · ".join(e(x) for x in (d.get("company"), d.get("location") or d.get("place"), d.get("salary"),
                                              d.get("posted")) if x)
            out.append(f"<li><strong>{link}</strong><br>{facts}<br><small>{fit(d.get('score') or 0)}"
                       f"{': ' + e(why) if why else ''}</small> <code>{e(d.get('id'))}</code></li>")
        out.append("</ol>")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", default="~/.job-hunt/jobs.json")
    ap.add_argument("--out", default="~/Documents/Job Hunt/Jobs.html")
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("add").add_argument("jobs")
    st = sub.add_parser("status")
    st.add_argument("id")
    st.add_argument("status")
    sub.add_parser("show").add_argument("id")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    path, page = Path(a.store).expanduser(), Path(a.out).expanduser()
    store = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if a.cmd == "show":
        if a.id not in store:
            raise SystemExit(f"No job with id {a.id}")
        print(json.dumps(store[a.id], ensure_ascii=False, indent=1))
        return
    if a.cmd == "add":
        new, old = add(json.loads(Path(a.jobs).expanduser().read_text(encoding="utf-8"))["jobs"], store, a.today)
        print(f"{new} new jobs, {old} already on the list")
    else:
        set_status(store, a.id, a.status, a.today)
        print(f"{store[a.id].get('title')}: {a.status}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(render(store), encoding="utf-8")
    print(page)


if __name__ == "__main__":
    main()
