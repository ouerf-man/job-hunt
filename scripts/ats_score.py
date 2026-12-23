# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = []
# ///
"""ATS match score between a resume and a job, without AI.

Weights follow Resume-Matcher (srbhr/Resume-Matcher, Apache-2.0): keywords .40, skills .20,
title .15, sections .15, dates .10. Own implementation. The job's skills come from the job file
("skills": every hard skill the ad asks for), so any kind of job works; without them the other parts share the weight.

Usage: uv run ats_score.py RESUME.txt JOB.json   (JOB.json: {"title": ..., "company": ..., "description": ..., "skills": [...]})
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

WEIGHTS = {"keywords": .40, "skills": .20, "title": .15, "sections": .15, "dates": .10}
STOP = set("""a an and are as at be by for from has have in is it its of on or our that the their this to we
will with you your le la les des du de et en un une pour par sur avec dans vous nous est sont au aux ce ces
qui que el los las y con para por del una uno es su sus experience years year team work working role job
company strong good knowledge skills ability looking join build building new one more every across through top make
making using use used other all any each into than what who how when where which while can may must should them they
its it's we're you'll we'll including based well like also help helping helps want need needs ensure great best world global
customers people part around within between both most many such per via own etc
je tu il elle ils elles on notre nos votre vos leur leurs mon ma mes ton ta tes son sa ses se lui eux cette cet chez comme ainsi
afin mais ou où donc car si pas ne ni plus moins très bien tout tous toute toutes autre autres même entre sous vers sans lors
être avoir faire fait faites fais avez avons ont sera serez seront êtes sommes peut pouvez pouvoir doit devez assurer garantir
participer contribuer mettre mise œuvre place sein cadre poste offre emploi entreprise société équipe équipes profil mission
missions candidat candidature recherche recherchons rejoindre rejoignez travail travailler ans année années expérience maîtrise
connaissance connaissances capacité bonne bonnes bon excellente excellent idéalement notamment jour jours avantages prise charge
confirmé confirmée h/f cdi cdd nuestro nuestra nuestros tu tus como más muy ser estar tener hacer entre sobre también empresa
equipo puesto trabajo trabajar experiencia años oferta buscamos funciones conocimientos nivel buen buena donde cada todo todos
todas esta este estos estas son""".split())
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
    counts = Counter(w for w in words(text) if w not in STOP and len(w) > 2 and len(re.findall(r"\d", w)) < 3)
    return [w for w, _ in counts.most_common(n)]


def frac(hit: list, all_: list) -> float:
    return len(hit) / len(all_) if all_ else 1.0


def score(resume_text: str, job_title: str, job_text: str, skills: list[str] | None = None, company: str = "") -> dict:
    r = resume_text.lower()
    own = set(words(company))  # the company's own name is not a requirement
    job_all = f"{job_title}\n{job_text}".lower()
    kws = [k for k in top_keywords(job_all, 25 + len(own)) if k not in own][:25]
    kw_hit = [k for k in kws if has_term(r, k)]
    job_skills = list(dict.fromkeys(s.strip().lower() for s in skills or [] if s.strip()))
    sk_hit = [s for s in job_skills if has_term(r, s)]
    title_words = [w for w in words(job_title) if w not in STOP and len(w) > 2]
    t_hit = [w for w in title_words if has_term(r, w)]
    sections = sum(any(h in r for h in g) for g in SECTION_GROUPS) / len(SECTION_GROUPS)
    n_dates = len(DATE.findall(resume_text))
    dates = 1.0 if n_dates >= 2 else 0.5 if n_dates == 1 else 0.0
    parts = {"keywords": frac(kw_hit, kws), "title": frac(t_hit, title_words), "sections": sections, "dates": dates}
    if job_skills:
        parts["skills"] = frac(sk_hit, job_skills)
    total = round(100 * sum(WEIGHTS[k] * v for k, v in parts.items()) / sum(WEIGHTS[k] for k in parts))
    return {"score": total, "parts": {k: round(v, 2) for k, v in parts.items()},
            "missingSkills": [s for s in job_skills if s not in sk_hit],
            "missingKeywords": [k for k in kws if k not in kw_hit]}


def main(argv: list[str] | None = None) -> None:
    args = argv if argv is not None else sys.argv[1:]
    resume = Path(args[0]).expanduser().read_text(encoding="utf-8")
    job = json.loads(Path(args[1]).expanduser().read_text(encoding="utf-8"))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(score(resume, job.get("title", ""), job.get("description", ""), job.get("skills"),
                           job.get("company", "")), ensure_ascii=False))


if __name__ == "__main__":
    main()
