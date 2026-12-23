---
name: search
description: Searches job boards (Indeed, HelloWork, Arbeitnow; LinkedIn/Glassdoor only if the user turned them on) for the user's job hunt profile, scores each job for fit, and puts the results on their Job Hunt page. Use when the user types /job-hunt:search or asks for new or more job offers; also when the page sends "Find new jobs for me".
---

# Job hunt · search

Paths: `SCRIPTS` = base + `/../../scripts`; `REF` = base + `/../../references`. Read `REF/artifact-tools.md` and connect this chat to the page ("Buttons on the page"). Config and profile: `~/.job-hunt/config.json`, `~/.job-hunt/profile.json`; if either is missing, run the setup skill first.

1. **Search.** Read `profile/me` from the page and copy its `targets` into `~/.job-hunt/profile.json`: the user can change places on the page, and the page is right. If the profile has no `titles` (made by an older version), add the missing fields from `resumeText` with `REF/roles.md`, save them in both places and tell the user in one line. Tell the user where you search and that it takes 1–3 minutes for a few countries, 5–10 for all of Europe. Run `<uv> run SCRIPTS/search.py ~/.job-hunt/profile.json --out ~/.job-hunt/work/jobs.json` (keeps the best 60, or 100 when all of Europe is searched; add `--limit N` for more; in the background if your tools allow, then wait for it).
   Done when `jobs.json` exists.
2. **Existing jobs.** List the page's whole `jobs` collection so nothing comes back twice. With `db_list`, use `as_file: true`, `limit: 1000` and pass the saved file as it is. Otherwise save `[{"id", "version", "company", "title", "place", "url", "status"}]` for every document (`id` = the part after `jobs/`; page through `nextCursor` until done) to `~/.job-hunt/work/existing.json` (`[]` if none).
   Done when the file holds every job document on the page.
3. **Batches.** Run `<uv> run SCRIPTS/db_ops.py ~/.job-hunt/work/jobs.json <existing file> ~/.job-hunt/work/batches`. It writes `batch-01.json`, `batch-02.json`, … (20 ops each) and prints the list. If you have `db_write_files`, send the entries of `batches/docs.json` as its `files` (up to 50 a call): the job texts then never pass through you. Otherwise, or if it refuses the files, read one file at a time and send its ops as one write call, 2 s apart. Jobs already on the page keep their status, even when a site reposts them under another spelling or link. On a version conflict: re-read those documents, rerun step 2–3 for the rest, resend.
   Done when every batch was accepted.
4. **State.** Write `meta/state` with `lastSearch` (now, ISO), `sources`, `found`, `kept` (use `ifVersion` if it exists).
5. **Report** in under 10 lines: how many are new and how many were already on the page; jobs kept per place; the top 5 (title, company, place, why); any site that failed, in plain words ("LinkedIn blocked the search, the others worked"); the page link. Never paste the whole list in the chat: the page shows it.
