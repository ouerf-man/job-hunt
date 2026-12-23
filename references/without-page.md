# Without an artifact page (ChatGPT and other assistants)

Use this only when you have no artifact tools at all. The skills stay the same; files replace the page. Say once: "The live page needs Claude. Here your jobs go into a list file on your computer."

| A skill says | Do this |
|---|---|
| publish the page, declare, connect the chat, `watch` | skip. Save `{"uv": "<path>"}` in `~/.job-hunt/config.json` |
| `profile/me` | `~/.job-hunt/profile.json` (same fields, with `resumeText` and `resume`) |
| `profile/upload` | the resume the user attached in the chat or gave as a file path |
| list the page's jobs, write batches, `meta/state` | `<uv> run SCRIPTS/local_page.py add ~/.job-hunt/work/jobs.json` (never the same job twice; statuses are kept) |
| find a job by company or title | read `~/.job-hunt/jobs.json` |
| read `jobs/<id>` | `<uv> run SCRIPTS/local_page.py show <id>` |
| set a job's status | `<uv> run SCRIPTS/local_page.py status <id> <status>` |
| `notes/<id>__<kind>` | answer in the chat and save `~/.job-hunt/notes/<id>__<kind>.md` |
| `interviews/<id>` | the calendar event, and the prep notes in the chat |
| upload the PDF | give the user its path in `~/Documents/Job Hunt/` |

- The list is `~/Documents/Job Hunt/Jobs.html`. After `add` or `status`, give its path and open it in the user's browser if you can.
- After a search, say in the chat which sites failed: the list does not keep it. Skip everything about the page's link, app install and buttons.
- The list has no buttons. End with what the user can say next: "Build my resume for <company>", "I applied to <company>".
- Commands start with `$` in ChatGPT: `$job-hunt:setup`, `$job-hunt:search`.
- Gmail and Calendar: use the connectors the user has. If there is none, say so and stop that skill.
- Places are changed in the chat: update `targets` in the profile file.
