import json
import re
from pathlib import Path

import pytest

import score
from score import EUROPE, INDEED_COUNTRIES, expand_targets, job_id, job_key, keep_title, rank, score_job, url_key, years_asked

P = {"years": 5, "languages": ["en"]}
DEV = {**P, "titles": ["developer", "développeu", "engineer", "entwickler"], "avoid": ["mechanical", "aircraft", "avionics"]}
MKT = {**P, "roles": ["digital marketing manager"], "localRoles": {"fr": ["chargé de marketing"]},
       "titles": ["marketing", "seo", "growth", "communication"], "avoid": ["engineer"]}
SALES = {**P, "titles": ["business develop", "account executive", "account manager", "sales"]}


def codes(job):
    return [r["code"] for r in job["reasons"] if r["code"] != "visa_unknown"]


def test_job_id_is_stable_and_normalized():
    a = job_id("Acme ", "Senior  Engineer", "Paris")
    assert a == job_id("acme", "senior engineer", "paris")
    assert len(a) == 12


def test_keep_title_follows_the_profile():
    for t in ("Senior Backend Engineer", "Développeur Full Stack", "Développeuse web (H/F)", "Softwareentwickler (m/w/d)"):
        assert keep_title(t, DEV) and not keep_title(t, MKT), t
    for t in ("Digital Marketing Manager", "SEO Specialist", "Chargé(e) de communication", "Onlinemarketing Manager (m/w/d)"):
        assert keep_title(t, MKT) and not keep_title(t, DEV), t
    for t in ("Business Developer H/F", "Senior Business Development Manager", "Key Account Manager"):
        assert keep_title(t, SALES), t
    assert not keep_title("Marketing Engineer", MKT) and not keep_title("Mechanical Engineer", DEV)
    assert not keep_title("Office Assistant", MKT)


def test_short_words_match_whole_words_only():
    hr = {**P, "titles": ["hr", "pr"]}
    assert keep_title("HR Business Partner", hr) and keep_title("PR & Events", hr)
    assert not keep_title("Product Owner", hr) and not keep_title("Hrvatska Support", hr)


def test_without_titles_the_roles_decide():
    p = {**P, "roles": ["product designer"], "localRoles": {"fr": ["designer produit"]}}
    assert keep_title("Senior Product Designer", p) and keep_title("Designer produit", p)
    assert not keep_title("Graphic Designer", p)


def test_levels():
    intern, junior, normal, head = "Marketing Intern", "Junior Marketing Manager", "Marketing Manager", "Head of Marketing"

    def kept(**extra):
        return [t for t in (intern, junior, normal, "Senior Marketing Manager", head) if keep_title(t, {**MKT, **extra})]

    assert kept() == [normal, "Senior Marketing Manager"]
    assert keep_title("(Junior) Online Marketing Manager (m/w/d)", MKT)
    assert kept(years=1) == [junior, normal, "Senior Marketing Manager"]
    assert kept(levels=["intern"]) == [intern]
    assert kept(levels=["intern", "junior"]) == [intern, junior, normal]
    assert kept(levels=["experienced", "director"]) == [normal, "Senior Marketing Manager", head]
    for t in ("Alternance Chargé de communication", "Werkstudent Marketing", "Prácticas Marketing", "Stage - Marketing"):
        assert not keep_title(t, MKT) and keep_title(t, {**MKT, "levels": ["intern"]}), t


def test_role_and_skills_raise_the_score():
    p = {**MKT, "skills": ["SEO", "Google Ads", "HubSpot", "réseaux sociaux", "Canva", "Figma"]}
    job = {"title": "Digital Marketing Manager", "description": "SEO, Google Ads, HubSpot, Réseaux sociaux and Canva."}
    out = score_job(job, p)
    assert out["reasons"][:2] == [{"code": "role"}, {"code": "skills", "n": 5}] and out["score"] == 5
    assert codes(score_job({"title": "Chargé de marketing", "description": "Canva"}, p)) == ["role", "skills"]
    assert codes(score_job({"title": "SEO Specialist", "description": "Seoul office"}, p)) == []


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


def test_silence_on_visas_is_said_but_costs_nothing():
    out = score_job({"title": "Engineer", "description": "We build things."}, P)
    assert out["reasons"] == [{"code": "visa_unknown"}] and out["score"] == 0
    assert score_job({"title": "Engineer", "description": ""}, P)["reasons"] == []


def test_no_sponsorship_beats_visa_words():
    job = {"title": "Backend Engineer", "description": "Must be based in France, hold a valid work permit.", "salary": ""}
    out = score_job(job, P)
    assert codes(out) == ["no_visa"]
    assert out["score"] == -6 and out["visa"] == "no"


def test_arbeitnow_tag_counts_little():
    out = score_job({"title": "Backend Engineer", "description": "", "visaTag": True}, P)
    assert codes(out) == ["visa_tag"] and out["score"] == 1 and out["visa"] == "tag"


def test_years_high_and_low():
    assert codes(score_job({"title": "Engineer", "description": "10 years required"}, P)) == ["years_high"]
    assert codes(score_job({"title": "Engineer", "description": "1 year of experience"}, P)) == ["years_low"]


def test_language_required():
    job = {"title": "Backend Engineer", "description": "Français courant requis."}
    out = score_job(job, P)
    assert out["langRequired"] == "fr" and out["score"] == -5
    out2 = score_job(job, {"years": 5, "languages": ["en", "fr"]})
    assert out2["langRequired"] is None and codes(out2) == ["lang_ok"] and out2["score"] == 0


def test_languages_in_ads():
    def lang(desc, title="Account Executive"):
        return score_job({"title": title, "description": desc}, {"years": 5, "languages": ["en", "fr"]})["langRequired"]

    assert lang("You are fluent in English and German.") == "de"
    assert lang("English and native Italian speaker") == "it"
    assert lang("Fluent in English, German is a plus.") is None
    assert lang("La maîtrise d'une langue (allemand, espagnol ou italien) sera un plus.") is None
    assert lang("Maîtrise de l'anglais, espagnol courant") == "es"
    assert lang("", "Spanish Account Executive") == "es"
    assert lang("We work with German customers.") is None
    german = "Wir suchen dich für unser Team und die Betreuung der Kunden mit Freude. Du bist bei uns für die Planung und eine gute Zusammenarbeit mit der Agentur zuständig."
    assert lang(german) == "de" and lang("Nous cherchons une personne pour les projets avec des clients dans votre région, vous êtes une force pour nous.") is None
    out = score_job({"title": "Social Media Manager", "description": german}, {"years": 5, "languages": ["en"]})
    assert codes(out) == ["lang_ad"] and out["score"] == -5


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
    out = rank(jobs, DEV)
    assert [j["company"] for j in out] == ["B", "A"]
    assert len(out[1]["description"]) == 3000
    assert out[0]["id"] == job_id("B", "Senior Backend Engineer", "Paris")
    assert len(rank(jobs, DEV, limit=1)) == 1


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
    assert len(rank([{**job, "place": "Paris"}, {**job, "place": "France", "url": "https://a.co/j/1"}], DEV)) == 1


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


def test_every_reason_has_words_on_the_page_and_in_the_list():
    import local_page
    root = Path(__file__).parents[1]
    page = (root / "page/index.html").read_text(encoding="utf-8")
    for code in set(re.findall(r'"code": "(\w+)"', (root / "scripts/score.py").read_text(encoding="utf-8"))):
        assert len(re.findall(rf"\b{code}: [\"']", page)) >= 2, code
        assert code in local_page.REASONS, code
    from score import LANG_NAMES
    for lang in LANG_NAMES:
        assert len(re.findall(rf'\b{lang}: "', page)) >= 2, lang


@pytest.mark.parametrize("ad, spoken, lang", [
    ("Native-level fluency in Dutch. Advantageous: SaaS", ["en"], "nl"),
    ("Native level fluency in Dutch BA/BS degree preferred", ["en"], "nl"),
    ("Speak, write and read fluently in German", ["en"], "de"),
    ("Fluent German; French is an advantage", ["en"], "de"),
    ("Fluent in English; German is a plus", ["en"], None),
    ("Fluency in English is a must, German, French, Italian or Spanish is a plus.", ["en"], None),
    ("Fluent in German or French", ["fr"], None),
])
def test_required_language_or_just_a_plus(ad, spoken, lang):
    assert score.score_job({"title": "Account Executive", "description": ad}, {"years": 4, "languages": spoken})["langRequired"] == lang


@pytest.mark.parametrize("ad, visa", [
    ("You present to executive sponsorship", None), ("Plan events and sponsorships", None), ("Happy to relocate", None),
    ("A valid EU work permit is required", None), ("We offer visa sponsorship", "yes"), ("We sponsor visas for Germany", "yes"),
    ("Full relocation package", "yes"), ("Visa sponsorship: Not available.", "no"), ("Sorry, we can't sponsor visas", "no"),
    ("Visa sponsorship is not available for this role", "no"),
])
def test_visa_help_is_really_offered(ad, visa):
    assert score.score_job({"title": "Account Executive", "description": ad}, {"years": 4, "languages": ["en"]})["visa"] == visa


def test_level_does_not_match_when_too_many_years_are_asked():
    r = score.score_job({"title": "Senior Account Executive", "description": "12+ years of experience"}, {"years": 5})
    assert [x["code"] for x in r["reasons"]][:1] == ["years_high"]
