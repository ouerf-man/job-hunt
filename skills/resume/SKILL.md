---
name: resume
description: Writes a one-page ATS-friendly resume tailored to one job from the user's base resume (never adding anything untrue), builds it as a LaTeX PDF, checks it parses cleanly, scores the match, and links it on the Job Hunt page. Use when the user types /job-hunt:resume <job>, or asks for a tailored CV or resume for a job on their page; also when the page sends "Build my tailored resume".
---

# Job hunt · tailored resume

Paths: `SCRIPTS` = base + `/../../scripts`; `REF` = base + `/../../references`. Read `REF/ats-rules.md` and `REF/artifact-tools.md`.

1. **Job.** The argument is a job id, or words from the title/company: find the job on the page (`jobs/<id>`, or list and match). If several match, ask which. Read `profile/me`.
   Done when you have one job and the profile.
2. **Write.** Follow `REF/ats-rules.md`. Save the tailored resume to `~/.job-hunt/work/<id>/resume.json` and `{"title", "description"}` of the job to `~/.job-hunt/work/<id>/job.json`. List the gaps.
   Done when every fact in resume.json can be traced to the base resume or the user's words.
3. **Engine.** If `tectonic` is not on PATH and `~/.job-hunt/bin/tectonic` does not exist: tell the user a LaTeX engine (Tectonic, about 30 MB, plus fonts on first use) will be downloaded once, and on their yes run `<uv> run SCRIPTS/get_tectonic.py`.
4. **Build.** Run `<uv> run SCRIPTS/build_resume.py ~/.job-hunt/work/<id>/resume.json "~/Documents/Job Hunt" --name "<Company> - <Title>" --job ~/.job-hunt/work/<id>/job.json`. The script cleans the folder name itself (`/ \ : * ? " < > |` become `-`, max 80 characters, so "Backend Engineer H/F" gives "Backend Engineer H-F"); the report's `pdf` and `tex` fields give the real paths. If `ok` is false: two pages → cut the weakest bullets; a heading check fails → fix the section; rebuild. At most 3 tries; then show the user what still fails and offer the `.tex` file (path in `tex`) to open in Overleaf, which builds it online.
   Done when the report says `"ok": true`.
5. **Page.** Upload `resume.pdf` as an asset of the page. Write `notes/<id>__resume` (`job`, `kind`: "resume", `pdfUrl`: the asset url, `assetId`, `ats`: score, `atsParts`, `gaps`, `lang`, `updated`).
6. **Tell the user:** the PDF path, the ATS score with its weakest part, 3 main changes made, the gaps (and that nothing was invented). Offer the application email or form help next.
