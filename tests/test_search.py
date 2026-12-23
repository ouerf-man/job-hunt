import json

import search

TARGETS = [
    {"label": "Barcelona", "country": "spain", "location": "Barcelona, Spain", "match": ["barcelona"]},
    {"label": "France", "country": "france", "location": "France", "match": []},
]
PROFILE = {"years": 5, "languages": ["en"], "targets": TARGETS, "roles": ["backend engineer"]}


def test_place_for():
    assert search.place_for("Barcelona, CT, Spain", TARGETS) == "Barcelona"
    assert search.place_for("Lyon", TARGETS) == "France"
    assert search.place_for("Berlin", TARGETS) is None


def test_arbeitnow_rows():
    raw = [
        {"slug": "a", "title": "Backend &amp; Data Engineer", "company_name": "A", "location": "Paris", "remote": False,
         "created_at": 1765000000, "url": "https://a", "description": "<p>Python &amp; Go &lt;3</p>"},
        {"slug": "a", "title": "dup", "location": "Paris"},
        {"slug": "b", "title": "Backend Engineer", "company_name": "B", "location": "Berlin", "url": "https://b"},
    ]
    rows = search.arbeitnow_rows(raw, {"a"}, TARGETS)
    assert len(rows) == 1
    r = rows[0]
    assert r["place"] == "France" and r["visaTag"] is True and r["source"] == "arbeitnow"
    assert r["title"] == "Backend & Data Engineer" and r["description"] == "Python & Go <3"
    assert "<p>" not in r["description"] and r["posted"].startswith("2025-")


def test_main_expands_tilde_in_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    (tmp_path / "p.json").write_text(json.dumps({**PROFILE, "targets": [], "roles": []}))
    monkeypatch.setattr(search, "fetch_arbeitnow", lambda p, v: [])
    monkeypatch.setattr(search.time, "sleep", lambda s: None)
    search.main(["~/p.json", "--out", "~/o/jobs.json"])
    assert (tmp_path / "o" / "jobs.json").exists()


def test_jobspy_rows():
    recs = [{"site": "indeed", "title": "Dev", "company": "C", "location": "Barcelona", "is_remote": None,
             "date_posted": "2026-12-01T00:00:00.000", "job_url": "https://x", "job_url_direct": None,
             "min_amount": 45000.0, "max_amount": 60000.0, "currency": "EUR", "interval": "yearly",
             "description": "d"}]
    r = search.jobspy_rows(recs, "Barcelona")[0]
    assert r["url"] == "https://x" and r["posted"] == "2026-12-01" and r["remote"] is False
    assert r["salary"] == "45k–60k EUR/yearly"


def test_main_writes_ranked_output_and_reports_errors(tmp_path, monkeypatch):
    def fake_jobspy(site, role, target, days, per):
        if site == "hellowork":
            raise RuntimeError("blocked")
        return [{"site": site, "title": "Senior Backend Engineer", "company": f"{site}-{target['label']}",
                 "location": target["location"], "job_url": f"https://{site}/{target['label']}",
                 "description": "5 years. Relocation offered."}]

    def fake_arbeitnow(pages, visa_only):
        raise RuntimeError("rate-limited")

    monkeypatch.setattr(search, "fetch_jobspy", fake_jobspy)
    monkeypatch.setattr(search, "fetch_arbeitnow", fake_arbeitnow)
    monkeypatch.setattr(search.time, "sleep", lambda s: None)
    prof = tmp_path / "profile.json"
    prof.write_text(json.dumps(PROFILE))
    out = tmp_path / "jobs.json"
    search.main([str(prof), "--out", str(out)])
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["found"] == 2
    assert {j["place"] for j in data["jobs"]} == {"Barcelona", "France"}
    assert data["sources"]["indeed:Barcelona"] == 1
    assert data["sources"]["hellowork:France"].startswith("RuntimeError")
    assert data["sources"]["arbeitnow"].startswith("RuntimeError")


def test_sites_for_country_without_indeed():
    t = {"label": "Tunisia", "country": "tunisia", "location": "Tunisia", "match": []}
    assert search.sites_for(t, {}) == []
    assert search.sites_for(t, {"extraSites": ["linkedin"]}) == ["linkedin"]
    assert search.sites_for({**t, "country": "canada"}, {}) == ["indeed"]


def test_blocked_site_is_reported(monkeypatch):
    import logging, sys, types
    fake = types.ModuleType("jobspy")

    def scrape_jobs(**kw):
        logging.getLogger("jobspy.hellowork").error("response status code 403 (blocked)")

    fake.scrape_jobs = scrape_jobs
    monkeypatch.setitem(sys.modules, "jobspy", fake)
    try:
        search.fetch_jobspy("hellowork", "dev", TARGETS[1], 30, 5)
        raise AssertionError("expected an error")
    except RuntimeError as e:
        assert "403" in str(e)


def test_local_roles_only_where_the_language_is_used():
    p = {"roles": ["marketing manager"], "localRoles": {"fr": ["chargé de marketing"], "de": ["Marketing Referent"]}}
    assert search.roles_for({"country": "france"}, p) == ["marketing manager", "chargé de marketing"]
    assert search.roles_for({"country": "spain"}, p) == ["marketing manager"]
    assert len(search.roles_for({"country": "switzerland"}, p)) == 3


def test_salary_keeps_the_currency_the_ad_uses():
    from search import fmt_salary
    row = {"min_amount": 105000, "max_amount": 125000, "currency": "EUR", "interval": "yearly"}
    assert fmt_salary({**row, "description": "Pay: $105,000-$125,000"}) == "105k–125k USD/yearly"
    assert fmt_salary({**row, "description": "Pay: 105.000 €"}) == "105k–125k EUR/yearly"
