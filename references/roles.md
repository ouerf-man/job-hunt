# From the resume to the search

Used by `/job-hunt:setup` (and `/job-hunt:search` when a field is missing). Works for any job done on a computer: marketing, business development, sales, design, product, data, finance, HR, customer support, software and so on. Read the resume; do not ask the user to type a role.

| Field | What to write | Example (4 years in digital marketing, speaks French) |
|---|---|---|
| `roles` | 2–3 job titles as an English ad writes them: the job they do now, and the closest ones at the same step. Someone who sells is not a `sales manager` yet | `digital marketing manager`, `social media manager`, `content marketing` |
| `localRoles` | 1–2 titles per other language they work in, as ads in that language write them; searched only in countries using it. Leave out languages they do not speak, and languages no job ad in the chosen places uses (Arabic for Europe) | `{"fr": ["chargé de marketing digital", "chargé de communication"]}` |
| `titles` | 8–15 words or short phrases; a job is kept when its title has all the words of one of them. Any order, accents ignored, word starts count, so use stems (`business develop` finds "Developer" and "Development"). In English and in the languages of `localRoles` | `marketing`, `marketer`, `seo`, `social media`, `community manager`, `content`, `communication`, `brand`, `growth`, `médias sociaux` |
| `avoid` | words or phrases of other jobs that share those words; a phrase needs all its words in the title. No level words here: `levels` handles them | `engineer`, `developer`, `talent acquisition` |
| `skills` | 8–15 tools and hard skills from the resume, as ads write them, in the resume's and the ads' language. No soft skills, no single letters, no words that are also everyday words in ads ("Go", "Word") | `SEO`, `Google Ads`, `HubSpot`, `Canva`, `copywriting` |
| `years` | full years of work in this kind of job, counted from the dates and rounded down (internships do not count); if the resume states another number, use the stated one and mention it in the summary | `4` |
| `levels` | any of `intern`, `junior`, `experienced`, `director`. 0 years or still studying: `["intern","junior"]`; 1–2: `["junior","experienced"]`; 3 or more: `["experienced"]`; runs a department now: add `director` | `["experienced"]` |

- "Manager" is not a level: a Marketing Manager may manage nobody. Where it does mean managing people (sales, engineering) and the resume shows no team (training or mentoring people is not managing them), put `sales manager` or `engineering manager` in `avoid`.
- Places and visas are never read from the resume: see step 4 of setup.
- Two different careers in the resume: take the latest one, and say so in the summary.
- For a developer, `titles` is `software`, `developer`, `développeu`, `engineer`, `backend`, `full stack`…, and `avoid` holds the other engineers: `mechanical`, `electrical`, `civil`, `maintenance`, `sales`, `manager`.
- Work that is not done on a computer (nurse, cook, driver): it works the same way, but tell the user these job sites may have few offers.
