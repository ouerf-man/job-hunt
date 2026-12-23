from ats_score import has_term, score

RESUME = """Jane Doe
Experience
Backend Engineer, Acme (2019 - 2023): built Python and Django APIs on PostgreSQL, Docker.
Education
MSc Computer Science, 2018
Skills
Python, Django, PostgreSQL, Docker, REST API
"""
JOB_TITLE = "Senior Python Engineer"
JOB = "We build APIs in Python with Django and PostgreSQL. Kubernetes and Kafka in production. Docker."


def test_has_term():
    assert has_term("we use node.js.", "node.js")
    assert has_term("c++ and rust", "c++")
    assert not has_term("asp.net core", ".net")
    assert not has_term("javascript", "java")


def test_score_parts_and_missing():
    out = score(RESUME, JOB_TITLE, JOB)
    assert out["parts"]["sections"] == 1.0
    assert out["parts"]["dates"] == 1.0
    assert set(out["missingSkills"]) == {"kubernetes", "kafka"}
    assert 0 <= out["score"] <= 100
    assert out["score"] > score("Jane Doe, cook", JOB_TITLE, JOB)["score"]


def test_french_headings_count():
    fr = "Expérience\nIngénieur 2019 2023\nFormation\nMaster\nCompétences\nPython"
    assert score(fr, "Ingénieur Python", "Python")["parts"]["sections"] == 1.0


def test_payment_rails_and_filler_words_are_not_skills():
    r = score("Jane Doe", "Backend Engineer", "New payment rails for every customer. One more bank, new rails.")
    assert r["missingSkills"] == []
    assert not {"new", "every", "one", "more"} & set(r["missingKeywords"])
