# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = []
# ///
"""ATS match score between a resume and a job, without AI.

Weights follow Resume-Matcher (srbhr/Resume-Matcher, Apache-2.0): keywords .40, skills .20,
title .15, sections .15, dates .10. Own implementation.

Usage: uv run ats_score.py RESUME.txt JOB.json   (JOB.json: {"title": ..., "description": ...})
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

SKILLS = [
    "python", "java", "javascript", "typescript", "golang", "rust", "c++", "c#", ".net", "kotlin", "swift",
    "scala", "ruby", "php", "elixir", "node.js", "react", "angular", "vue", "next.js", "django", "flask",
    "fastapi", "spring", "spring boot", "ruby on rails", "laravel", "graphql", "rest api", "grpc", "sql",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "kafka", "rabbitmq", "spark", "airflow",
    "dbt", "snowflake", "bigquery", "aws", "gcp", "azure", "docker", "kubernetes", "terraform", "ansible",
    "ci/cd", "jenkins", "github actions", "gitlab", "linux", "bash", "microservices", "distributed systems",
    "system design", "tdd", "unit testing", "pytest", "jest", "cypress", "playwright", "html", "css",
    "tailwind", "ios", "android", "flutter", "react native", "machine learning", "pytorch", "tensorflow",
    "llm", "data engineering", "etl", "observability", "prometheus", "grafana", "datadog", "oauth",
    "agile", "scrum",
]
STOP = set("""a an and are as at be by for from has have in is it its of on or our that the their this to we
will with you your le la les des du de et en un une pour par sur avec dans vous nous est sont au aux ce ces
qui que el los las y con para por del una uno es su sus experience years year team work working role job
company strong good knowledge skills ability looking join build building new one more every across through top make
making using use used other all any each into than what who how when where which while can may must should them they
its it's we're you'll we'll including based well like also help helping want need needs ensure great best world global
customers people part around within between both most many such per via own etc""".split())
SECTION_GROUPS = [
    ("experience", "expérience", "experiencia", "work history", "employment"),
    ("education", "formation", "éducation", "educación", "formación"),
    ("skills", "compétences", "habilidades", "aptitudes", "competencias"),
]
DATE = re.compile(r"\b(?:19|20)\d{2}\b")
WORD = re.compile(r"[a-zà-ÿ][a-zà-ÿ0-9+#.\-]+")


def has_term(text_lower: str, term: str) -> bool:
    pattern = r"(?<![\w+#.])" + re.escape(term.lower()) + r"(?![\w+#])"
    return re.search(pattern, text_lower) is not None


def words(text: str) -> list[str]:
    return [w.strip(".-") for w in WORD.findall(text.lower())]


def top_keywords(text: str, n: int = 25) -> list[str]:
    counts = Counter(w for w in words(text) if w not in STOP and len(w) > 2 and not w.isdigit())
    return [w for w, _ in counts.most_common(n)]


def frac(hit: list, all_: list) -> float:
    return len(hit) / len(all_) if all_ else 1.0


def score(resume_text: str, job_title: str, job_text: str) -> dict:
    r = resume_text.lower()
    job_all = f"{job_title}\n{job_text}".lower()
    kws = top_keywords(job_all)
    kw_hit = [k for k in kws if has_term(r, k)]
    job_skills = [s for s in SKILLS if has_term(job_all, s)]
    sk_hit = [s for s in job_skills if has_term(r, s)]
    title_words = [w for w in words(job_title) if w not in STOP and len(w) > 2]
    t_hit = [w for w in title_words if has_term(r, w)]
    sections = sum(any(h in r for h in g) for g in SECTION_GROUPS) / len(SECTION_GROUPS)
    n_dates = len(DATE.findall(resume_text))
    dates = 1.0 if n_dates >= 2 else 0.5 if n_dates == 1 else 0.0
    parts = {"keywords": frac(kw_hit, kws), "skills": frac(sk_hit, job_skills),
             "title": frac(t_hit, title_words), "sections": sections, "dates": dates}
    total = round(100 * (.40 * parts["keywords"] + .20 * parts["skills"] + .15 * parts["title"]
                         + .15 * parts["sections"] + .10 * parts["dates"]))
    return {"score": total, "parts": {k: round(v, 2) for k, v in parts.items()},
            "missingSkills": [s for s in job_skills if s not in sk_hit],
            "missingKeywords": [k for k in kws if k not in kw_hit]}


def main(argv: list[str] | None = None) -> None:
    args = argv if argv is not None else sys.argv[1:]
    resume = Path(args[0]).expanduser().read_text(encoding="utf-8")
    job = json.loads(Path(args[1]).expanduser().read_text(encoding="utf-8"))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(score(resume, job.get("title", ""), job.get("description", "")), ensure_ascii=False))


if __name__ == "__main__":
    main()
