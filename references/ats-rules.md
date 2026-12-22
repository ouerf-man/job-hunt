# Tailoring a resume for one job (ATS rules)

Truth first:
- Use only facts from the base resume (`profile.resume`) or from what the user told you in this chat. Never add a skill, tool, title, employer, date, degree or number.
- If the job asks for something the user may have but did not write, ask them. Add it only after they confirm.
- Everything the job asks for that stays missing goes in the `gaps` list, shown to the user, never hidden in the resume.

Language: write the resume in the job posting's language (French → `fr`, Spanish → `es`, otherwise `en`).

Content:
- One page. Summary at most 2 lines, aimed at this job.
- Order experience bullets so the ones matching the job come first; drop bullets that do not help this job before shortening good ones.
- Bullet = action verb + what + result with a number when the base resume has one.
- Use the job's exact words for skills the user really has (e.g. job says "PostgreSQL", resume says "Postgres" → write "PostgreSQL").
- Skills section: the job's skills the user has first; at most 4 groups.

Layout (the template already does this; do not fight it): single column, standard headings, no tables, icons, photos or graphics, dates on every job, real selectable text.

Check: `build_resume.py` must report `"ok": true`. Aim for ATS score ≥ 70 without adding anything untrue; a lower honest score is better than a padded one.
