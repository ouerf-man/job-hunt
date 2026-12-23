from resume_tex import esc, render

R = {
    "lang": "fr",
    "basics": {"name": "Jane Doe", "email": "jane@example.com", "phone": "+216 00 000 000",
               "location": "Tunis", "links": [{"label": "github.com/jane", "url": "https://github.com/jane"}]},
    "summary": "Backend engineer, 5 years & counting",
    "work": [{"company": "Acme", "position": "Backend Engineer", "location": "Tunis", "startDate": "2019",
              "endDate": "", "highlights": ["Cut API latency by 40% with Redis_cache"]}],
    "education": [],
    "skills": [{"name": "Langages", "keywords": ["Python", "C#"]}],
    "projects": [],
}


def test_esc():
    assert esc("40% & $5 #1 a_b {x} ~ ^ \\") == r"40\% \& \$5 \#1 a\_b \{x\} \textasciitilde{} \textasciicircum{} \textbackslash{}"


def test_render_french_resume():
    tex = render(R)
    assert r"\usepackage[french]{babel}" in tex
    assert r"\section{Expérience professionnelle}" in tex
    assert r"\section{Compétences}" in tex
    assert "Formation" not in tex  # empty education is left out
    assert r"40\% with Redis\_cache" in tex
    assert "2019 -- Aujourd'hui" in tex
    assert r"C\#" in tex
    assert r"\href{https://github.com/jane}{github.com/jane}" in tex
    assert "%%BODY%%" not in tex and "%%BABEL%%" not in tex


def test_link_label_has_no_scheme_and_no_bare_colon():
    r = {**R, "basics": {**R["basics"], "links": [{"label": "https://github.com/jane/", "url": "https://github.com/jane"},
                                                  {"url": "https://x.io:8080/a"}]}}
    tex = render(r)
    assert r"\href{https://github.com/jane}{github.com/jane}" in tex
    assert r"{x.io\string:8080/a}" in tex


def test_education_joins_degree_and_area():
    r = {**R, "education": [{"institution": "INSAT", "studyType": "Engineering degree", "area": "Software Engineering"}]}
    assert "{Engineering degree, Software Engineering}" in render(r)


def test_dates_are_written_as_months():
    from resume_tex import HEADINGS, dates
    assert dates("2024-01", "", HEADINGS["fr"], "fr") == "janv. 2024 -- Aujourd'hui"
    assert dates("2022-09", "2023-12", HEADINGS["en"], "en") == "Sep 2022 -- Dec 2023"
    assert dates("2019", "", HEADINGS["en"], "en") == "2019 -- Present"
