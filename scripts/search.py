# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["python-jobspy>=1.1.80", "certifi"]
# ///
"""Search job boards for a profile and write ranked jobs as JSON.

Usage: uv run search.py PROFILE.json --out JOBS.json [--days 30] [--per-search 40]
       [--arbeitnow-pages 10] [--limit 60, or 100 when a whole region is searched]
Progress goes to stderr.
"""
from __future__ import annotations

import argparse
import html
import json
import logging
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import INDEED_COUNTRIES, expand_targets, rank  # noqa: E402

ARBEITNOW = "https://www.arbeitnow.com/api/job-board-api"
UA = {"User-Agent": "job-hunt-plugin/0.1"}
COUNTRY_CITIES = {
    "france": ["france", "paris", "lyon", "toulouse", "marseille", "nantes", "bordeaux", "lille", "nice",
               "sophia", "rennes", "grenoble", "montpellier", "strasbourg", "île-de-france", "ile-de-france"],
    "spain": ["spain", "españa", "madrid", "barcelona", "valencia", "sevilla", "málaga", "malaga", "bilbao"],
    "germany": ["germany", "deutschland", "berlin", "munich", "münchen", "hamburg", "frankfurt", "cologne",
                "köln", "stuttgart", "düsseldorf", "dusseldorf", "leipzig"],
    "netherlands": ["netherlands", "amsterdam", "rotterdam", "utrecht", "eindhoven", "the hague"],
    "portugal": ["portugal", "lisbon", "lisboa", "porto"],
    "belgium": ["belgium", "brussels", "bruxelles", "antwerp", "ghent"],
    "ireland": ["ireland", "dublin", "cork"],
    "italy": ["italy", "milan", "milano", "rome", "roma", "turin", "torino"],
    "luxembourg": ["luxembourg"],
    "switzerland": ["switzerland", "zurich", "zürich", "geneva", "genève", "lausanne", "basel"],
    "austria": ["austria", "vienna", "wien"],
    "uk": ["united kingdom", "england", "scotland", "wales", "london", "manchester", "edinburgh", "bristol"],
    "poland": ["poland", "warsaw", "krakow", "kraków", "wroclaw", "wrocław", "gdansk", "gdańsk"],
    "sweden": ["sweden", "stockholm", "gothenburg", "malmö"],
    "denmark": ["denmark", "copenhagen", "aarhus"],
    "norway": ["norway", "oslo", "bergen"],
    "finland": ["finland", "helsinki", "tampere"],
    "czech republic": ["czech", "prague", "praha", "brno"],
    "hungary": ["hungary", "budapest"],
    "romania": ["romania", "bucharest", "cluj"],
    "greece": ["greece", "athens", "thessaloniki"],
    "ukraine": ["ukraine", "kyiv", "lviv"],
}
# Languages of job titles in each country, to add the user's roles in that language (`localRoles`).
COUNTRY_LANGS = {
    "france": ["fr"], "belgium": ["fr", "nl"], "luxembourg": ["fr"], "switzerland": ["de", "fr"], "morocco": ["fr"],
    "canada": ["fr"], "germany": ["de"], "austria": ["de"], "netherlands": ["nl"], "italy": ["it"],
    "portugal": ["pt"], "brazil": ["pt"], "spain": ["es"], "argentina": ["es"], "chile": ["es"], "colombia": ["es"],
    "costa rica": ["es"], "ecuador": ["es"], "mexico": ["es"], "panama": ["es"], "peru": ["es"], "uruguay": ["es"],
    "venezuela": ["es"],
}


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def match_words(target: dict) -> list[str]:
    words = [w.lower() for w in target.get("match") or []]
    return words or COUNTRY_CITIES.get(target["country"].lower(), [target["label"].lower()])


def place_for(location: str, targets: list[dict]) -> str | None:
    loc = (location or "").lower()
    for t in targets:
        if any(w in loc for w in match_words(t)):
            return t["label"]
    return None


def arbeitnow_rows(raw: list[dict], visa_slugs: set[str], targets: list[dict]) -> list[dict]:
    rows, seen = [], set()
    for j in raw:
        slug = j.get("slug")
        if slug in seen:
            continue
        seen.add(slug)
        place = place_for(j.get("location", ""), targets)
        if not place:
            continue
        rows.append({
            "source": "arbeitnow", "place": place, "title": html.unescape(j.get("title") or ""),
            "company": j.get("company_name") or "", "location": j.get("location") or "",
            "remote": bool(j.get("remote")),
            "posted": time.strftime("%Y-%m-%d", time.gmtime(j.get("created_at") or 0)),
            "url": j.get("url") or "", "salary": "", "visaTag": slug in visa_slugs,
            "description": re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", j.get("description") or ""))).strip(),
        })
    return rows


def fmt_salary(r: dict) -> str:
    lo, hi = r.get("min_amount"), r.get("max_amount")
    if not lo and not hi:
        return ""

    def k(v):
        return f"{int(v) // 1000}k" if v and v >= 1000 else (str(int(v)) if v else "?")

    currency = r.get("currency") or ""
    # Indeed labels every salary with the country's currency; the ad itself says "$105,000" for a US job posted in Germany.
    if currency != "USD" and lo and f"${int(lo):,}" in str(r.get("description") or "").replace("\\", ""):
        currency = "USD"
    return f"{k(lo)}–{k(hi)} {currency}/{r.get('interval') or ''}".strip()


def jobspy_rows(records: list[dict], place: str) -> list[dict]:
    return [{
        "source": r.get("site") or "", "place": place, "title": r.get("title") or "",
        "company": r.get("company") or "", "location": r.get("location") or "",
        "remote": bool(r.get("is_remote")), "posted": str(r.get("date_posted") or "")[:10],
        "url": r.get("job_url_direct") or r.get("job_url") or "", "salary": fmt_salary(r),
        "visaTag": False, "description": r.get("description") or "",
    } for r in records]


def tls() -> ssl.SSLContext:
    """System certificates plus certifi's: some sandboxes hide the system ones."""
    import certifi

    ctx = ssl.create_default_context()
    ctx.load_verify_locations(certifi.where())
    return ctx


def http_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=UA)
    for wait in (0, 20, 60, 120):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=30, context=tls()) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            log("arbeitnow: rate-limited, waiting")
    raise RuntimeError("rate-limited")


def fetch_arbeitnow(pages: int, visa_only: bool) -> list[dict]:
    out = []
    for page in range(1, pages + 1):
        q = f"?page={page}" + ("&visa_sponsorship=true" if visa_only else "")
        d = http_json(ARBEITNOW + q)
        out += d.get("data", [])
        if not d.get("data") or not d.get("links", {}).get("next"):
            break
        time.sleep(4)
    return out


def sites_for(target: dict, profile: dict) -> list[str]:
    sites = ["indeed"] if target["country"].lower() in INDEED_COUNTRIES else []
    if target["country"].lower() == "france":
        sites.append("hellowork")
    sites += [s for s in profile.get("extraSites", []) if s in ("linkedin", "glassdoor")]
    return sites


def roles_for(target: dict, profile: dict) -> list[str]:
    local = profile.get("localRoles") or {}
    langs = COUNTRY_LANGS.get(target["country"].lower(), [])
    return list(dict.fromkeys([*profile["roles"], *(r for lang in langs for r in local.get(lang, []))]))


class _Errors(logging.Handler):
    """JobSpy logs a blocked site and returns nothing; keep its message so we can report it."""

    def __init__(self) -> None:
        super().__init__(logging.ERROR)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def fetch_jobspy(site: str, role: str, target: dict, days: int, per_search: int) -> list[dict]:
    from jobspy import scrape_jobs

    errors = _Errors()
    loggers = [logging.getLogger()] + [lg for name, lg in list(logging.Logger.manager.loggerDict.items())
                                       if name.lower().startswith("jobspy") and isinstance(lg, logging.Logger)
                                       and not lg.propagate]
    for lg in loggers:
        lg.addHandler(errors)
    try:
        df = _scrape(scrape_jobs, site, role, target, days, per_search)
    finally:
        for lg in loggers:
            lg.removeHandler(errors)
    if df is None or df.empty:
        if errors.messages:
            raise RuntimeError(errors.messages[-1])
        return []
    return json.loads(df.to_json(orient="records", date_format="iso", force_ascii=False))


def _scrape(scrape_jobs, site: str, role: str, target: dict, days: int, per_search: int):
    country = target["country"].lower()
    # JobSpy rejects unknown countries even for LinkedIn, which only needs the location.
    extra = {"country_indeed": country} if country in INDEED_COUNTRIES else {}
    return scrape_jobs(site_name=[site], search_term=role, location=target["location"],
                       results_wanted=per_search, hours_old=days * 24, verbose=0, **extra)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("--out", required=True)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--per-search", type=int, default=40)
    ap.add_argument("--arbeitnow-pages", type=int, default=10)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    profile = json.loads(Path(a.profile).expanduser().read_text(encoding="utf-8"))

    limit = a.limit or (100 if any(t.get("region") for t in profile.get("targets") or [{"region": "europe"}]) else 60)
    profile["targets"] = expand_targets(profile.get("targets"))

    rows, sources = [], {}
    for t in profile["targets"]:
        # A whole region is many searches: fewer results each keeps it under ten minutes.
        per_search = min(a.per_search, 20) if t.get("region") else a.per_search
        if t["country"].lower() not in INDEED_COUNTRIES:
            sources[f"indeed:{t['label']}"] = "not available in this country"
        for site in sites_for(t, profile):
            n, err = 0, None
            for role in roles_for(t, profile):
                try:
                    recs = fetch_jobspy(site, role, t, a.days, per_search)
                    rows += jobspy_rows(recs, t["label"])
                    n += len(recs)
                except Exception as e:  # one site failing must not stop the search
                    err = f"{type(e).__name__}: {str(e)[:80]}"
                time.sleep(3)
            sources[f"{site}:{t['label']}"] = err if err and not n else n
            log(f"{site}:{t['label']} -> {n}{' ' + err if err else ''}")
    try:
        visa = fetch_arbeitnow(a.arbeitnow_pages, True)
        general = fetch_arbeitnow(a.arbeitnow_pages, False)
        rows += arbeitnow_rows(visa + general, {j.get("slug") for j in visa}, profile["targets"])
        sources["arbeitnow"] = len(visa) + len(general)
    except Exception as e:
        sources["arbeitnow"] = f"{type(e).__name__}: {str(e)[:80]}"
    log(f"arbeitnow -> {sources['arbeitnow']}")

    countries = {t["label"]: t["country"].lower() for t in profile["targets"]}
    for r in rows:
        r["country"] = countries.get(r["place"], "")
    jobs = rank(rows, profile, limit)
    out_path = Path(a.out).expanduser()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"jobs": jobs, "sources": sources, "found": len(rows)},
                                      ensure_ascii=False), encoding="utf-8")
    log(f"found {len(rows)}, kept {len(jobs)} -> {out_path}")


if __name__ == "__main__":
    main()
