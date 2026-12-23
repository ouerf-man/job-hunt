"""Structured resume (JSON) -> LaTeX using templates/resume.tex. Pure, no network."""
from __future__ import annotations

import re
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "resume.tex"
HEADINGS = {
    "en": {"summary": "Summary", "work": "Experience", "education": "Education", "skills": "Skills",
           "projects": "Projects", "present": "Present"},
    "fr": {"summary": "Profil", "work": "Expérience professionnelle", "education": "Formation",
           "skills": "Compétences", "projects": "Projets", "present": "Aujourd'hui"},
    "es": {"summary": "Perfil", "work": "Experiencia", "education": "Formación", "skills": "Habilidades",
           "projects": "Proyectos", "present": "Actualidad"},
}
MONTHS = {
    "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
    "fr": "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split(),
    "es": "ene. feb. mar. abr. may. jun. jul. ago. sept. oct. nov. dic.".split(),
}
BABEL = {"en": "english", "fr": "french", "es": "spanish"}
_ESC = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
        "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def esc(s) -> str:
    return "".join(_ESC.get(ch, ch) for ch in str(s or ""))


def url_esc(s) -> str:
    return str(s or "").replace("\\", "").replace("%", r"\%").replace("#", r"\#")


def link_label(label: str) -> str:
    """Link text without the scheme; any remaining colon is protected from babel-french spacing."""
    label = re.sub(r"^(?:https?://|mailto:)", "", str(label or "")).rstrip("/")
    return esc(label).replace(":", r"\string:")


def month(value, lang: str) -> str:
    """"2024-01" -> "Jan 2024" / "janv. 2024"; anything else (a year, free text) stays as written."""
    m = re.fullmatch(r"(\d{4})-(\d{1,2})(?:-\d{1,2})?", str(value or "").strip())
    return f"{MONTHS[lang][int(m[2]) - 1]} {m[1]}" if m and 1 <= int(m[2]) <= 12 else str(value or "")


def dates(start, end, h, lang: str = "en") -> str:
    start, end = month(start, lang), month(end, lang)
    if not start and not end:
        return ""
    return f"{esc(start)} -- {esc(end) if end else esc(h['present'])}"


def items(lines: list[str]) -> list[str]:
    if not lines:
        return []
    return [r"\resumeItemListStart", *[rf"\resumeItem{{{esc(x)}}}" for x in lines], r"\resumeItemListEnd"]


def heading(b: dict) -> list[str]:
    bits = [esc(b.get("location")), esc(b.get("phone"))]
    if b.get("email"):
        bits.append(rf"\href{{mailto:{url_esc(b['email'])}}}{{{esc(b['email'])}}}")
    for link in b.get("links") or []:
        bits.append(rf"\href{{{url_esc(link['url'])}}}{{{link_label(link.get('label') or link['url'])}}}")
    return [r"\begin{center}", rf"\textbf{{\Huge {esc(b.get('name'))}}} \\ \vspace{{4pt}}",
            r"\small " + r" $|$ ".join(x for x in bits if x), r"\end{center}"]


def render(resume: dict) -> str:
    lang = resume.get("lang") if resume.get("lang") in HEADINGS else "en"
    h = HEADINGS[lang]
    body = heading(resume.get("basics") or {})
    if resume.get("summary"):
        body += [rf"\section{{{h['summary']}}}", r"\small " + esc(resume["summary"])]
    if resume.get("work"):
        body += [rf"\section{{{h['work']}}}", r"\resumeSubHeadingListStart"]
        for w in resume["work"]:
            body.append(rf"\resumeSubheading{{{esc(w.get('position'))}}}{{{dates(w.get('startDate'), w.get('endDate'), h, lang)}}}"
                        rf"{{{esc(w.get('company'))}}}{{{esc(w.get('location'))}}}")
            body += items(w.get("highlights") or [])
        body.append(r"\resumeSubHeadingListEnd")
    if resume.get("projects"):
        body += [rf"\section{{{h['projects']}}}", r"\resumeSubHeadingListStart"]
        for p in resume["projects"]:
            kw = esc(", ".join(p.get("keywords") or []))
            title = rf"\textbf{{{esc(p.get('name'))}}}" + (rf" $|$ \emph{{{kw}}}" if kw else "")
            body.append(rf"\resumeProjectHeading{{{title}}}{{}}")
            body += items(p.get("highlights") or [])
        body.append(r"\resumeSubHeadingListEnd")
    if resume.get("education"):
        body += [rf"\section{{{h['education']}}}", r"\resumeSubHeadingListStart"]
        for e in resume["education"]:
            degree = ", ".join(x for x in (e.get("studyType"), e.get("area")) if x)
            body.append(rf"\resumeSubheading{{{esc(e.get('institution'))}}}{{{esc(e.get('location'))}}}"
                        rf"{{{esc(degree)}}}{{{dates(e.get('startDate'), e.get('endDate'), h, lang)}}}")
        body.append(r"\resumeSubHeadingListEnd")
    if resume.get("skills"):
        body += [rf"\section{{{h['skills']}}}", r"\begin{itemize}[leftmargin=0.15in, label={}, topsep=6pt, itemsep=2pt, parsep=0pt]", r"\small{\item{"]
        body += [rf"\textbf{{{esc(s.get('name'))}}}: {esc(', '.join(s.get('keywords') or []))} \\" for s in resume["skills"]]
        body += [r"}}", r"\end{itemize}"]
    tex = TEMPLATE.read_text(encoding="utf-8")
    return tex.replace("%%BABEL%%", BABEL[lang]).replace("%%BODY%%", "\n".join(body))
