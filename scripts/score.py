"""Filter and score job postings for one profile. Pure functions, no network."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlsplit

# Countries Indeed covers through JobSpy, spelled the way JobSpy expects them.
INDEED_COUNTRIES = (
    "argentina", "australia", "austria", "bahrain", "belgium", "brazil", "canada", "chile", "china", "colombia",
    "costa rica", "czech republic", "denmark", "ecuador", "egypt", "finland", "france", "germany", "greece",
    "hong kong", "hungary", "india", "indonesia", "ireland", "israel", "italy", "japan", "kuwait", "luxembourg",
    "malaysia", "mexico", "morocco", "netherlands", "new zealand", "nigeria", "norway", "oman", "pakistan",
    "panama", "peru", "philippines", "poland", "portugal", "qatar", "romania", "saudi arabia", "singapore",
    "south africa", "south korea", "spain", "sweden", "switzerland", "taiwan", "thailand", "türkiye", "ukraine",
    "united arab emirates", "uk", "usa", "uruguay", "venezuela", "vietnam",
)
# What "Europe" means as one search place. The page keeps the same list (tests compare them).
EUROPE = ("austria", "belgium", "czech republic", "denmark", "finland", "france", "germany", "greece", "hungary",
          "ireland", "italy", "luxembourg", "netherlands", "norway", "poland", "portugal", "romania", "spain",
          "sweden", "switzerland", "uk", "ukraine")
NO_EU_RIGHTS = {"uk", "ukraine"}  # the right to work in the EU does not cover these
EUROPE_TARGET = {"label": "Europe", "region": "europe"}
COUNTRY_NAMES = {"uk": "United Kingdom", "usa": "United States"}
DROP_TITLE = re.compile(
    r"\b(intern|internship|stage|stagiaire|alternan\w*|apprenti\w*|working student|"
    r"junior|graduate|trainee|becari\w*|prácticas|practicas|principal|director|head of|vp|cto|"
    r"manager|sales|recruit\w*|teacher|formateur|professeur|tutor|"
    r"aircraft|avionics|mechanical|civil|electrical|structural|chemical|hvac|manufacturing|maintenance|"
    r"mécanique|électrique|mecánico|eléctrico|maschinenbau|elektro\w*)\b", re.I)
ENG_TITLE = re.compile(
    r"(software|backend|back-end|back end|frontend|front-end|full[- ]?stack|developer|"
    r"développeu|desarrollador|entwickler|engineer|ingénieur|ingeniero|devops|sre|platform|mobile|"
    r"ios|android|java|python|golang|\.net|node|react|php|ruby|scala|kotlin)", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|confirmé|confirme|expérimenté|experimente|experienced|"
                    r"sénior|mid|ii|iii)\b", re.I)
YEARS = re.compile(r"(\d{1,2})\s*(?:\+|-\s*\d{1,2})?\s*(?:years?|yrs?|ans|años|anos|jahre)", re.I)
VISA = re.compile(r"(visa sponsor|sponsorship|relocation|relocate|relocalisation|"
                  r"reubicación|work permit|blue card)", re.I)
NO_VISA = re.compile(r"(no (visa )?sponsorship|unable to sponsor|cannot sponsor|not able to "
                     r"sponsor|must (already )?(have|hold) (the )?(right|authori[sz]ation) to work|"
                     r"eu citizens? only|valid work permit|must be (based|located) in (the )?("
                     + "|".join(INDEED_COUNTRIES) +
                     r"|eu|european union|us|united states|united kingdom)\b|"
                     r"droit de travailler en france|autorisation de travail)", re.I)
LANG_REQ = {
    "fr": re.compile(r"(français (courant|natif|obligatoire|requis|exigé)|fluent (in )?french|"
                     r"french (is )?(required|mandatory|fluency)|maîtrise du français)", re.I),
    "es": re.compile(r"(spanish (is )?(required|mandatory)|fluent (in )?spanish|"
                     r"español (fluido|nativo|imprescindible)|castellano (fluido|nativo|imprescindible))", re.I),
    "de": re.compile(r"(german (is )?(required|mandatory)|fluent (in )?german|"
                     r"fließend(e|es)? deutsch|deutsch (fließend|verhandlungssicher))", re.I),
    "nl": re.compile(r"(dutch (is )?(required|mandatory)|fluent (in )?dutch|vloeiend nederlands)", re.I),
    "it": re.compile(r"(italian (is )?(required|mandatory)|fluent (in )?italian|italiano fluente)", re.I),
    "pt": re.compile(r"(portuguese (is )?(required|mandatory)|fluent (in )?portuguese|"
                     r"português fluente)", re.I),
}


def expand_targets(targets: list[dict] | None) -> list[dict]:
    """Turn "Europe" into one target per country, minus the skipped ones and those already listed. No target = Europe."""
    targets = targets or [EUROPE_TARGET]
    out = [t for t in targets if not t.get("region")]
    listed = {t["country"].lower() for t in out if not t.get("match")}
    for region in (t for t in targets if t.get("region") == "europe"):
        for c in EUROPE:
            if c in listed or c in (region.get("skip") or []):
                continue
            listed.add(c)
            name = COUNTRY_NAMES.get(c, c.title())
            out.append({"label": name, "country": c, "location": name, "match": [], "region": "europe",
                        "canWork": bool(region.get("canWork")) and c not in NO_EU_RIGHTS})
    return out


def job_id(company: str, title: str, place: str) -> str:
    key = "|".join(re.sub(r"\W+", " ", s or "").strip().lower() for s in (company, title, place))
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


LEGAL = re.compile(r"\b(gmbh|ag|se|sasu?|sarl|sa|sl|slu|srl|spa|inc|ltd|llc|limited|corp|corporation|bv|co|kg|plc|"
                   r"group|groupe|grupo)\b")
GENDER = re.compile(r"\b[mfwhdxnb]{1,2}(\s*[/|-]\s*[mfwhdxnb]{1,2}){1,4}\b|\ball genders\b|\bthey/she/he\b")
TRACKING = re.compile(r"^(utm_.*|source|src|ref|referrer|gh_src|lever-source|jobsite|s_o|s_id|from)$", re.I)


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def job_key(company: str, title: str, place: str) -> str | None:
    """Same key = same job, whatever the site wrote: "Proton AG" = "Proton", "Dev (H/F)" = "Dev"."""
    comp = re.sub(r"[^a-z0-9]+", "", LEGAL.sub(" ", _fold(company).replace(".", "")))
    text = GENDER.sub(" ", _fold(title))
    text = re.sub(r"\bsr\b\.?", "senior", re.sub(r"\(?[·.]?\(?e\)|·e\b|\.se\b", "", text))
    words = sorted(set(re.sub(r"[^a-z0-9+#]+", " ", text).split()))
    return "|".join((comp, " ".join(words), _fold(place).strip())) if comp and words else None


def url_key(url: str) -> str | None:
    """The posting's address without tracking parameters."""
    u = urlsplit(url or "")
    if not u.netloc or len(u.path) < 2:
        return None
    query = urlencode(sorted((k, v) for k, v in parse_qsl(u.query) if not TRACKING.match(k)))
    return f"{u.netloc.lower().removeprefix('www.')}{u.path.rstrip('/')}?{query}"


def job_keys(job: dict) -> list[str]:
    keys = (job_key(job.get("company", ""), job.get("title", ""), job.get("place", "")), url_key(job.get("url", "")))
    return [k for k in keys if k]


def keep_title(title: str) -> bool:
    title = title or ""
    return bool(ENG_TITLE.search(title)) and not DROP_TITLE.search(title)


def years_asked(text: str) -> int | None:
    found = [int(y) for y in YEARS.findall(text or "") if 1 <= int(y) <= 15]
    return min(found) if found else None


def score_job(job: dict, profile: dict) -> dict:
    title, desc = job.get("title") or "", job.get("description") or ""
    years = int(profile.get("years") or 0)
    spoken = set(profile.get("languages") or [])
    out, s, reasons = dict(job), 0, []

    if years >= 4 and SENIOR.search(title):
        s += 3
        reasons.append({"code": "senior_title"})

    need = years_asked(desc)
    out["yearsAsked"] = need
    if need is not None:
        if need > years + 2:
            s -= 3
            reasons.append({"code": "years_high", "n": need})
        elif need >= years - 2:
            s += 3
            reasons.append({"code": "years_fit", "n": need})
        else:
            s += 1
            reasons.append({"code": "years_low", "n": need})

    can_work = any(t.get("canWork") and t.get("label") == job.get("place")
                   for t in profile.get("targets") or [])
    if can_work:  # as good as a sponsored visa, and visa words change nothing
        s += 3
        reasons.append({"code": "can_work"})
        out["visa"] = None
    elif NO_VISA.search(desc):
        s -= 4
        reasons.append({"code": "no_visa"})
        out["visa"] = "no"
    elif VISA.search(desc):
        s += 3
        reasons.append({"code": "visa"})
        out["visa"] = "yes"
    elif job.get("visaTag"):
        s += 1
        reasons.append({"code": "visa_tag"})
        out["visa"] = "tag"
    else:
        out["visa"] = None

    out["langRequired"] = None
    for lang, rx in LANG_REQ.items():
        if rx.search(desc):
            if lang in spoken:
                reasons.append({"code": "lang_ok", "lang": lang})
            else:
                s -= 2
                reasons.append({"code": "lang_required", "lang": lang})
                out["langRequired"] = lang
            break

    if job.get("salary"):
        s += 1
        reasons.append({"code": "salary"})

    out["score"], out["reasons"] = s, reasons
    return out


def rank(jobs: list[dict], profile: dict, limit: int = 150) -> list[dict]:
    seen, out = set(), []
    # Fullest description first, so it is the copy we keep when a job was posted twice.
    for j in sorted(jobs, key=lambda j: -len(j.get("description") or "")):
        if not j.get("url") or not keep_title(j.get("title", "")):
            continue
        jid = job_id(j.get("company", ""), j.get("title", ""), j.get("place", ""))
        keys = {jid, *job_keys(j)}
        if keys & seen:
            seen |= keys
            continue
        seen |= keys
        scored = score_job(j, profile)
        scored["id"] = jid
        scored["description"] = (scored.get("description") or "")[:4000]
        out.append(scored)
    out.sort(key=lambda j: (j["score"], j.get("posted") or ""), reverse=True)
    return out[:limit]
