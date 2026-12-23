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
# Words in a title that mean another level than "some experience". `levels` in the profile says which to keep.
LEVEL_WORDS = {
    "intern": re.compile(r"\b(intern|interns|internship|stage|stagiaire|alternan\w*|apprenti\w*|apprenticeship|"
                         r"working student|werkstudent\w*|praktik\w*|ausbildung|becari\w*|practicas|tirocin\w*|"
                         r"stagista|estagi\w*|stageplek|volontariat|volontar)\b"),
    "junior": re.compile(r"\b(junior|jr|graduate|trainee|debutant\w*|entry level|berufseinsteiger\w*|absolvent\w*)\b"),
    "director": re.compile(r"\b(principal|director|directeur|directrice|direktor\w*|directora|direttore|head of|"
                           r"head|vp|vice president|chief|cto|cmo|ceo|cfo|coo)\b"),
}
LEVELS = ("intern", "junior", "experienced", "director")
SENIOR = re.compile(r"\b(senior|sr\.?|confirmé|confirme|expérimenté|experimente|experienced|"
                    r"sénior|mid|ii|iii)\b", re.I)
YEARS = re.compile(r"(\d{1,2})\s*(?:\+|-\s*\d{1,2})?\s*(?:years?|yrs?|ans|años|anos|jahre)", re.I)
# Only wording that offers help: "sponsorship" alone is often about events, "relocation" alone about moving yourself.
_HELP = r"(?:support|assist\w*|package|sponsor\w*|help|allowance|bonus|budget|benefits?|aid|costs?|expenses?|reimbursement|process|unterst\w*)"
VISA = re.compile(rf"(\bvisas?\b[\w ,/&-]{{0,25}}\b{_HELP}|\b(?:sponsor\w*|support|assist\w*|help)\b[\w ,/&-]{{0,25}}\b(?:visas?|work permits?|relocat\w+)\b|"
                  rf"\brelocation[\w ,/&-]{{0,15}}\b{_HELP}|work permit[\w ,/&-]{{0,15}}\b{_HELP}|\bblue card\b|"
                  r"aide (?:à|a) la (?:relocalisation|mobilité|mobilite)|(?:ayuda|apoyo|paquete)[\w ]{0,20}reubicaci[oó]n)", re.I)
NO_VISA = re.compile(r"(no (visa )?sponsorship|(?:not|n['’]t|unable to|cannot) (?:\w+ ){0,4}(?:sponsor\w*|visas?)\b(?! by| for every| visas for every)|"
                     r"without (?:\w+ ){0,5}(?:visa )?sponsorship(?! for an export)|sponsorship\W{1,4}(?:is )?(?:no\b|(?:not|un)\s?(?:currently )?(?:available|offered|provided|possible))|unable to sponsor|cannot sponsor|not able to "
                     r"sponsor|must (already )?(have|hold) (the )?(right|authori[sz]ation) to work|"
                     r"eu citizens? only|valid work permit|must be (based|located) in (the )?("
                     + "|".join(INDEED_COUNTRIES) +
                     r"|eu|european union|us|united states|united kingdom)\b|"
                     r"droit de travailler en france|autorisation de travail)", re.I)
# How each language is called in job ads (accents removed), and small words that show an ad is written in it.
LANG_NAMES = {
    "en": "english|anglais|ingles|englisch\\w*|inglese|engels", "fr": "french|francais|frances|franzosisch\\w*|francese|frans",
    "es": "spanish|espagnol|espanol|castellano|spanisch\\w*|spagnolo|spaans",
    "de": "german|allemand|aleman|deutsch\\w*|tedesco|duits", "nl": "dutch|neerlandais|holandes|niederlandisch\\w*|nederlands",
    "it": "italian|italien|italiano|italienisch\\w*|italiaans", "pt": "portuguese|portugais|portugues|portugiesisch\\w*",
    "pl": "polish|polonais|polnisch\\w*", "sv": "swedish|suedois|schwedisch\\w*", "da": "danish|danois|danisch\\w*",
    "no": "norwegian|norvegien|norwegisch\\w*", "fi": "finnish|finnois|finnisch\\w*", "cs": "czech|tcheque|tschechisch\\w*",
    "hu": "hungarian|hongrois|ungarisch\\w*", "ro": "romanian|roumain|rumanisch\\w*", "el": "greek|grec|griechisch\\w*",
    "uk": "ukrainian|ukrainien|ukrainisch\\w*",
}
_FLUENT = (r"(?:fluent\w*|fluency|native|bilingual|courant\w*|natif|bilingue|maitrise|fluido|nativo|imprescindible|"
           r"fliessend\w*|verhandlungssicher\w*|muttersprach\w*|vloeiend|fluente|c1|c2)")
# "Dutch is a plus" is not a requirement. Same sentence only, and not across a new requirement ("Dutch, BA degree preferred").
_PLUS = r"(?![^\w.;:!?\n]+(?:(?!ba\b|bs\b|bsc\b|degree|bachelor|you\b|we\b|and\b|experience)\w+[^\w.;:!?\n]+){0,8}(?:plus|bonus|asset|advantage|atout|souhaite|vorteil|von vorteil|valorable|preferred|appreci))"
LANG_REQ = {code: re.compile(
    rf"\b{_FLUENT}\b[^.;:!?\n]{{0,30}}\b(?:{names})\b{_PLUS}|"
    rf"\b(?:{names})\b[^.;:!?\n]{{0,12}}\b(?:{_FLUENT}|required|mandatory|obligatoire|requis|exige|speaker|speaking)\b{_PLUS}")
    for code, names in LANG_NAMES.items()}
LANG_TITLE = {code: re.compile(rf"\b(?:{names})\b") for code, names in LANG_NAMES.items()}
_OR = r"\W{1,3}(?:(?:or|ou|oder|o|of)\W{1,3}|/)"
AD_WORDS = {
    "en": "the and with you our for will your are of", "fr": "les des vous nous une pour avec dans votre est",
    "es": "los las con para una del por que como nuestro", "de": "und der die mit wir fur eine dich sie bei",
    "nl": "het een van voor met wij jij onze bij zijn", "it": "gli con per una del della che sono nostro nella",
    "pt": "os uma com para dos nao voce nossa em sao", "pl": "oraz sie jest dla nie przez praca oferujemy doswiadczenie na",
    "sv": "och att som med vi ar for dig pa har", "da": "og at som med vi er til dig af det",
    "no": "og som med vi er til deg av det pa", "fi": "ja on tai sinulla meilla ovat kanssa seka tyo olet",
    "cs": "je pro nebo jsme prace zkusenosti nabizime se na pozice", "hu": "es az hogy egy nem vagy munka tapasztalat valamint cegunk",
    "ro": "si pentru cu sau este experienta echipa din oferim ne",
}
AD_WORDS = {code: set(words.split()) for code, words in AD_WORDS.items()}


def _either(text: str, lang: str, spoken: set[str]) -> bool:
    """True for "German or French" when the user speaks French."""
    names = LANG_NAMES[lang]
    return any(re.search(rf"\b(?:{names})\b{_OR}(?:{LANG_NAMES[o]})\b|\b(?:{LANG_NAMES[o]})\b{_OR}(?:{names})\b", text)
               for o in spoken if o in LANG_NAMES)


def ad_language(text: str) -> str | None:
    """The language the ad is written in, or None when it is too short or mixed to tell."""
    text = _fold(text)
    for code, letters in (("el", r"[α-ω]"), ("uk", r"[а-яії]")):
        if len(re.findall(letters, text)) > 200:
            return code
    words = re.findall(r"[a-z]+", text.replace("ß", "ss"))
    hits = sorted(((sum(w in small for w in words), code) for code, small in AD_WORDS.items()), reverse=True)
    (best, code), (second, _) = hits[0], hits[1]
    return code if best >= 8 and best >= 1.3 * second else None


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


def _title_words(title: str) -> list[str]:
    text = re.sub(r"\(?[·.]?\(?e\)|·e\b", "", GENDER.sub(" ", _fold(title)))
    return [w.strip(".-") for w in re.split(r"[^a-z0-9+#.]+", text) if w.strip(".-")]


def _has(words: list[str], phrase: str) -> bool:
    """Every word of the phrase is in the title: whole when short ("hr"), as a word start ("develop"),
    or inside a long word (German "Softwareentwickler")."""
    def found(p: str) -> bool:
        return any(w == p or (len(p) > 3 and w.startswith(p)) or (len(p) > 5 and p in w) for w in words)

    parts = _title_words(phrase)
    return bool(parts) and all(found(p) for p in parts)


def all_roles(profile: dict) -> list[str]:
    return [*(profile.get("roles") or []), *(r for rs in (profile.get("localRoles") or {}).values() for r in rs)]


def wanted_levels(profile: dict) -> set[str]:
    levels = {x for x in profile.get("levels") or [] if x in LEVELS}
    return levels or ({"junior", "experienced"} if int(profile.get("years") or 0) < 3 else {"experienced"})


def keep_title(title: str, profile: dict) -> bool:
    """The title is one of the user's kinds of job (`titles`, else `roles`), not in `avoid`, at a wanted level."""
    words, levels = _title_words(title), wanted_levels(profile)
    if any(_has(words, a) for a in profile.get("avoid") or []):
        return False
    # "(Junior) Marketing Manager" is open to both levels.
    text = " ".join(_title_words(re.sub(r"\((?:junior|senior)\b[^)]*\)", " ", title or "", flags=re.I)))
    level = next((name for name, rx in LEVEL_WORDS.items() if rx.search(text)), None)
    if level is None and levels == {"intern"} or level and level not in levels:
        return False
    if "experienced" not in levels and "director" not in levels and SENIOR.search(title or ""):
        return False
    phrases = profile.get("titles") or all_roles(profile)
    return any(_has(words, t) for t in phrases)


def years_asked(text: str) -> int | None:
    found = [int(y) for y in YEARS.findall(text or "") if 1 <= int(y) <= 15]
    return min(found) if found else None


def score_job(job: dict, profile: dict) -> dict:
    title, desc = job.get("title") or "", job.get("description") or ""
    years = int(profile.get("years") or 0)
    spoken = set(profile.get("languages") or [])
    out, s, reasons = dict(job), 0, []

    words = _title_words(title)
    if any(_has(words, r) for r in all_roles(profile)):
        s += 2
        reasons.append({"code": "role"})
    text = _fold(desc)
    n = sum(bool(re.search(r"(?<![\w+#])" + re.escape(_fold(k)) + r"(?![\w+#])", text))
            for k in profile.get("skills") or [])
    if n:
        s += 3 if n >= 5 else 2 if n >= 3 else 1
        reasons.append({"code": "skills", "n": n})

    need = years_asked(desc)
    if years >= 4 and SENIOR.search(title) and (need is None or need <= years + 2):
        s += 3
        reasons.append({"code": "senior_title"})

    out["yearsAsked"] = need
    if need is not None:
        if need > years + 2:
            s -= 5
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
        s -= 6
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
        if desc:
            reasons.append({"code": "visa_unknown"})

    out["langRequired"] = None
    plain, name = _fold(desc).replace("ß", "ss"), _fold(title)
    asked = [lang for lang in LANG_REQ if LANG_TITLE[lang].search(name)
             or LANG_TITLE[lang].search(plain) and LANG_REQ[lang].search(plain)]
    missing = [lang for lang in asked if lang not in spoken and not _either(plain, lang, spoken)]
    written = ad_language(desc)
    if missing:
        s -= 5
        reasons.append({"code": "lang_required", "lang": missing[0]})
        out["langRequired"] = missing[0]
    elif spoken and written and written not in spoken:
        s -= 5
        reasons.append({"code": "lang_ad", "lang": written})
        out["langRequired"] = written
    else:
        reasons += [{"code": "lang_ok", "lang": lang} for lang in asked if lang != "en"][:1]

    if job.get("salary"):
        s += 1
        reasons.append({"code": "salary"})

    out["score"], out["reasons"] = s, reasons
    return out


def rank(jobs: list[dict], profile: dict, limit: int = 150) -> list[dict]:
    seen, out = set(), []
    # Fullest description first, so it is the copy we keep when a job was posted twice.
    for j in sorted(jobs, key=lambda j: -len(j.get("description") or "")):
        if not j.get("url") or not keep_title(j.get("title", ""), profile):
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
