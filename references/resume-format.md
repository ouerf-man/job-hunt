# Structured resume format

Used by `/job-hunt:setup` (base resume, saved as `profile.resume`) and `/job-hunt:resume` (tailored copy). `scripts/resume_tex.py` renders it.

```json
{
  "lang": "en",
  "basics": {"name": "", "email": "", "phone": "", "location": "",
             "links": [{"label": "github.com/name", "url": "https://github.com/name"}]},
  "summary": "Two lines max.",
  "work": [{"company": "", "position": "", "location": "", "startDate": "2021-03", "endDate": "",
            "highlights": ["Action verb + what + measurable result"]}],
  "education": [{"institution": "", "area": "", "studyType": "", "location": "", "startDate": "", "endDate": ""}],
  "skills": [{"name": "Languages", "keywords": ["Python", "TypeScript"]}],
  "projects": [{"name": "", "keywords": [""], "highlights": [""]}]
}
```

- `lang`: `en`, `fr` or `es`; it sets the section headings.
- `endDate` empty means current job.
- Plain text only: no Markdown, no emoji.
- Every value must come from the user's base resume or the user's own words in the chat.
