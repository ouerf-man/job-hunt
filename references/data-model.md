# Page database

One artifact per user ("Job Hunt"), created by `/job-hunt:setup`. Local config: `~/.job-hunt/config.json` = `{"slug": "<artifact slug>", "url": "<artifact url>", "uv": "<uv path>", "pageVersion": "<plugin version the page came from>"}`. Work files: `~/.job-hunt/work/`. Tailored resumes: `~/Documents/Job Hunt/<Company> - <Title>/` (name cleaned by `build_resume.py --name`).

## Capabilities (declare exactly)
```json
{"db": {"rules": [{"path": "", "read": "owner", "write": "owner"}]}, "sample": {"webSearch": true}, "assets": {}, "comments": {}}
```

## Documents

| Path | Fields | Written by |
|---|---|---|
| `profile/me` | `name`, `years` (int), `languages` (ISO codes, e.g. `["en","fr"]`), `uiLang` (`en`/`fr`), `targets` (default `[{"label":"Europe","region":"europe"}]`: every country in `EUROPE` of `scripts/score.py`, minus `skip` [country names]; `canWork` there = has the right to work in the EU. Any other place: [{`label`,`country`,`location`,`match`[], `canWork`}]; empty = Europe; `country` = lowercase English country name, spelled as in `INDEED_COUNTRIES` in `scripts/score.py` when it is listed there (`uk`, `usa`, `türkiye`); `canWork` = true when the user needs no visa there, so visa words in a job are ignored; `location` = "City, Country", or the country name alone for a whole country, with `match` = []), `roles` ([str]), `localRoles` ({lang: [str]}), `titles` ([str]), `avoid` ([str]), `skills` ([str]), `levels` ([`intern`/`junior`/`experienced`/`director`]) (see roles.md), `extraSites` ([`linkedin`,`glassdoor`] or []), `resumeText` (Markdown of the base resume), `resume` (structured, see resume-format.md), `resumeFile` ({`name`,`assetId`?,`uploaded`}), `updated` | setup; page writes `uiLang` and `targets` |
| `profile/upload` | a resume the user uploaded on the page and Claude has not read yet: `name`, `kind` (`pdf`/`docx`/`txt`/`md`), `uploaded`, and `assetId` (PDF) or `text` (the others) | page; setup deletes it once read |
| `jobs/{id}` | `id`, `title`, `company`, `place`, `country`, `location`, `remote`, `posted`, `url`, `source`, `salary`, `description` (≤4000 chars; ≤600 when written through batches), `yearsAsked`, `visa` (`yes`/`tag`/`no`/null), `langRequired`, `score`, `reasons` ([{`code`,`n`?,`lang`?}]), `status` (`new`/`saved`/`applied`/`interview`/`offer`/`rejected`/`hidden`), `appliedAt` (date the user applied), `added`, `updated` | search (via db_ops.py); page and inbox write `status`; whoever sets `applied` first also writes `appliedAt` |
| `notes/{id}__gaps`, `__company`, `__email` | `job`, `kind`, `text`, `sources` ([{`url`,`title`}]), `web` (bool), `lang`, `updated` | page |
| `notes/{id}__resume` | `job`, `kind`=`resume`, `pdfUrl` (asset url), `assetId`, `ats` (int), `atsParts`, `gaps` ([str]), `lang`, `updated` | resume |
| `interviews/{id}` | `jobId`, `company`, `title`, `when` (ISO 8601 with offset), `type`, `link`, `calendarUrl`, `prep` (plain text), `emailId`, `updated` | inbox |
| `meta/state` | `lastSearch`, `lastInbox` (ISO), `sources` ({site:place → count or error}), `found`, `kept` | search, inbox |

Job `id` = `score.job_id(company, title, place)`. The same job under another spelling or link keeps its first `id` (`score.job_keys`), so its status survives every search. Interview `id` = `<job id>-<YYYYMMDDHHMM>`.
