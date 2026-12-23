# Job Hunt

A plugin for software job seekers. You talk to Claude, and everything shows on one page in your own Claude account: jobs, tailored resumes, interview prep and replies. It also works in ChatGPT (Codex), without the live page.

> Version 0.1, early. The search, the resume and the page's texts are tested; the buttons that message Claude and the email check are still being tried out.

## Features

- **Upload your resume on the page.** PDF, Word, text or Markdown. It is stored with your private page, and Claude reads it from there.
- **Your places.** Searches all of Europe by default. On the page, leave out countries, remove Europe, or add any country or city. Say where you can already work without a visa, and visa wording in those jobs is ignored.
- **Job search.** Searches Indeed (62 countries), HelloWork (France) and Arbeitnow (mostly Germany). LinkedIn and Glassdoor are optional. No API key.
- **Fit score with reasons.** Years asked against yours, seniority, visa sponsorship, required languages, salary shown.
- **One page.** Review jobs one by one: save, applied, not interested, with undo and keyboard shortcuts. Works on a phone, in light and dark, in English and French.
- **Never the same job twice.** A job that is reposted, renamed or found on another site keeps its place and status. The page also warns you when you already applied at that company.
- **Buttons that talk to Claude.** Find new jobs, check your email or build a resume from the page. The button sends the request to your Claude chat.
- **What's missing.** Compares a job with your resume, lists the gaps and suggests changes.
- **Company brief.** Mission, values and interview topics, with sources from the web.
- **Tailored resume.** A one-page LaTeX PDF per job, checked so applicant tracking systems can read it, with a match score. It never adds a fact that is not in your resume.
- **Application help.** Drafts the email and helps fill the form. You check it and press Submit yourself.
- **Replies and interviews.** Reads replies in Gmail, updates each job's status, and adds interviews with prep notes to Google Calendar after you say yes.

## Install

```bash
claude plugin marketplace add ouerf-man/job-hunt
claude plugin install job-hunt@job-hunt
```

Then start a new Claude session and type `/job-hunt:setup`.

### ChatGPT (Codex)

```bash
codex plugin marketplace add ouerf-man/job-hunt
codex plugin add job-hunt@job-hunt
```

Then start a new chat and type `$job-hunt:setup`. Commands start with `$` instead of `/`. The live page and its buttons need Claude: in Codex your jobs go into `~/Documents/Job Hunt/Jobs.html`, and you ask for the rest in the chat.

### Commands

| Command | What it does |
|---|---|
| `/job-hunt:setup` | Creates your page, reads your resume, asks what you are looking for |
| `/job-hunt:search` | Finds and scores jobs |
| `/job-hunt:resume <job>` | Builds the tailored resume |
| `/job-hunt:apply <job>` | Helps with the form or the email |
| `/job-hunt:inbox` | Checks replies and interviews |

## Limits

- Made for developers and engineers with some experience: ads with junior, internship, apprenticeship, manager or director in the title are removed, and so are jobs such as data analyst or tester.
- Indeed does not cover every country (Tunisia, for example). LinkedIn can be turned on, but its ads arrive without their text.

## Your data

Your profile and jobs are stored in your own Claude page and in `~/.job-hunt/`. Resumes are saved in `~/Documents/Job Hunt/`. There is no Job Hunt server. The Gmail and Google Calendar connectors are only needed for `/job-hunt:inbox` and email drafts.

## Development

`uv run pytest`.

## Licence

[MIT](LICENSE). Third-party work and licences: [THIRD_PARTY.md](THIRD_PARTY.md).
