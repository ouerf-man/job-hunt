import json
import re
from pathlib import Path

from score import EUROPE, INDEED_COUNTRIES, expand_targets, job_id, job_key, keep_title, rank, score_job, url_key, years_asked

P = {"years": 5, "languages": ["en"]}


def codes(job):
    return [r["code"] for r in job["reasons"]]


def test_job_id_is_stable_and_normalized():
    a = job_id("Acme ", "Senior  Engineer", "Paris")
    assert a == job_id("acme", "senior engineer", "paris")
    assert len(a) == 12


def test_keep_title():
    assert keep_title("Senior Backend Engineer")
    assert keep_title("Développeur Full Stack")
    assert not keep_title("Software Engineering Intern")
    assert not keep_title("Alternance Développeur Web")
    assert not keep_title("Account Manager")
    assert not keep_title("Office Assistant")


def test_years_asked():
    assert years_asked("At least 3+ years of Python. 5 years preferred.") == 3
    assert years_asked("Vous avez 2 ans d'expérience") == 2
    assert years_asked("no number here") is None
    assert years_asked("founded in 2019, 30 years") is None


def test_good_fit_scores_high():
    job = {"title": "Senior Backend Engineer", "description": "You have 5+ years. We offer relocation support.", "salary": ""}
    out = score_job(job, P)
    assert codes(out) == ["senior_title", "years_fit", "visa"]
    assert out["score"] == 9
    assert out["visa"] == "yes" and out["yearsAsked"] == 5


def test_no_sponsorship_beats_visa_words():
    job = {"title": "Backend Engineer", "description": "Must be based in France, hold a valid work permit.", "salary": ""}
    out = score_job(job, P)
    assert codes(out) == ["no_visa"]
    assert out["score"] == -4 and out["visa"] == "no"


def test_arbeitnow_tag_counts_little():
    out = score_job({"title": "Backend Engineer", "description": "", "visaTag": True}, P)
    assert codes(out) == ["visa_tag"] and out["score"] == 1 and out["visa"] == "tag"


def test_years_high_and_low():
    assert codes(score_job({"title": "Engineer", "description": "10 years required"}, P)) == ["years_high"]
    assert codes(score_job({"title": "Engineer", "description": "1 year of experience"}, P)) == ["years_low"]


def test_language_required():
    job = {"title": "Backend Engineer", "description": "Français courant requis."}
    out = score_job(job, P)
    assert out["langRequired"] == "fr" and out["score"] == -2
    out2 = score_job(job, {"years": 5, "languages": ["en", "fr"]})
    assert out2["langRequired"] is None and codes(out2) == ["lang_ok"] and out2["score"] == 0


def test_salary_bonus():
    out = score_job({"title": "Engineer", "description": "", "salary": "50k–60k EUR/yearly"}, P)
    assert codes(out) == ["salary"] and out["score"] == 1


def test_rank_filters_dedupes_sorts_trims():
    jobs = [
        {"title": "Backend Engineer", "company": "A", "place": "Paris", "url": "https://a", "posted": "2026-12-01", "description": "x" * 3000},
        {"title": "Backend  engineer", "company": "a", "place": "Paris", "url": "https://a2", "posted": "2026-12-02", "description": ""},
        {"title": "Senior Backend Engineer", "company": "B", "place": "Paris", "url": "https://b", "posted": "2026-11-01", "description": "relocation"},
        {"title": "Intern Engineer", "company": "C", "place": "Paris", "url": "https://c", "description": ""},
        {"title": "Backend Engineer", "company": "D", "place": "Paris", "url": "", "description": ""},
    ]
    out = rank(jobs, P)
    assert [j["company"] for j in out] == ["B", "A"]
    assert len(out[1]["description"]) == 3000
    assert out[0]["id"] == job_id("B", "Senior Backend Engineer", "Paris")
    assert len(rank(jobs, P, limit=1)) == 1


def test_visa_words_ignored_where_user_can_work():
    profile = {**P, "targets": [{"label": "Canada", "canWork": True}, {"label": "Japan"}]}
    job = {"title": "Backend Engineer", "description": "Must have the right to work."}
    canada = score_job({**job, "place": "Canada"}, profile)
    assert canada["visa"] is None and codes(canada) == ["can_work"] and canada["score"] == 3
    assert score_job({**job, "place": "Japan"}, profile)["visa"] == "no"


def test_must_be_based_in_any_country():
    for place in ("Canada", "the UK", "South Korea"):
        job = {"title": "Backend Engineer", "description": f"You must be based in {place}."}
        assert score_job(job, P)["visa"] == "no"
    assert score_job({"title": "Backend Engineer", "description": "Must be based in using data."}, P)["visa"] is None


def test_non_software_engineers_dropped():
    for title in ("Senior Aircraft Engineer (EASA B1) - Heavy Maintenance", "Avionics Engineer", "Mechanical Engineer"):
        assert not keep_title(title)
    assert keep_title("Senior Security Engineer") and keep_title("Backend Engineer")


def test_same_job_written_differently():
    same = [(("Proton", "Product Engineer (Full-Stack)"), ("Proton AG", "Product Engineer (Full-Stack)")),
            (("Vusion", "Senior Software Engineer"), ("Vusion", "Senior Software Engineer H/F")),
            (("Bliq", "Sr. Backend Engineer (m/f/d)"), ("Bliq GmbH", "Senior Backend Engineer")),
            (("Ubisoft", "Dev AI Platform (W/M/X)"), ("Ubisoft", "Dev - ai Platform W - M - X H/F"))]
    for a, b in same:
        assert job_key(*a, "Paris") == job_key(*b, "Paris"), (a, b)


def test_different_jobs_stay_apart():
    for a, b in (("Backend: Cards", "Backend: Fraud"), ("Product Engineer", "Senior Product Engineer"),
                 ("Backend Engineer I", "Backend Engineer II"), ("C++ Engineer", "C# Engineer")):
        assert job_key("BVNK", a, "Barcelona") != job_key("BVNK", b, "Barcelona")
    assert job_key("BVNK", "Dev", "Paris") != job_key("BVNK", "Dev", "Berlin")


def test_url_key_ignores_tracking_only():
    assert url_key("https://www.x.co/jobs/1/?utm_source=a&source=Indeed") == url_key("https://x.co/jobs/1")
    assert url_key("https://x.co/jobs?ashby_jid=1") != url_key("https://x.co/jobs?ashby_jid=2")
    assert url_key("https://x.co/") is None


def test_rank_keeps_one_copy_across_places_with_same_link():
    job = {"title": "Backend Engineer", "company": "A", "url": "https://a.co/j/1?utm_source=x", "description": ""}
    assert len(rank([{**job, "place": "Paris"}, {**job, "place": "France", "url": "https://a.co/j/1"}], P)) == 1


def test_europe_expands_to_countries():
    paris = {"label": "Paris", "country": "france", "location": "Paris, France", "match": ["paris"]}
    spain = {"label": "Spain", "country": "spain", "location": "Spain", "match": [], "canWork": True}
    europe = {"label": "Europe", "region": "europe", "skip": ["ukraine"], "canWork": True}
    out = expand_targets([europe, paris, spain])
    labels = [t["label"] for t in out]
    assert labels[:2] == ["Paris", "Spain"] and labels.count("Spain") == 1
    assert "France" in labels and "United Kingdom" in labels and "Ukraine" not in labels
    work = {t["label"]: t.get("canWork") for t in out}
    assert work["Germany"] and not work["United Kingdom"]
    assert [t["country"] for t in expand_targets([])] == list(EUROPE)
    assert expand_targets([spain]) == [spain]


def test_page_knows_the_same_countries():
    page = (Path(__file__).parents[1] / "page/index.html").read_text(encoding="utf-8")
    codes = json.loads(re.search(r"const COUNTRIES = (\{.*?\});", page, re.S).group(1))
    assert sorted(codes) == sorted(INDEED_COUNTRIES)
    assert json.loads(re.search(r"const EUROPE = (\[.*?\]);", page, re.S).group(1)) == list(EUROPE)
