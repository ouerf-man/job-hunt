---
name: apply
description: Helps the user fill one job application form or write the application email for a job on their Job Hunt page, using only facts from their resume, and stops before anything is sent. Use when the user asks for help applying to a job, filling an application form, or writing an application email; also when the page's chat prompt starts with "Job hunt: write"; also when the page sends "Help me fill the application form".
---

# Job hunt · apply

Paths: `REF` = base + `/../../references`.

Read `REF/artifact-tools.md` ("Buttons on the page") and connect this chat to the page.

- **Form:** follow `REF/forms.md`. Done when every field is filled or listed as waiting for the user, and you stopped before Submit.
- **Email:** follow `REF/application-email.md`; attach the tailored resume if built (the `pdf` path of its build report, or list `~/Documents/Job Hunt/` for the folder), else the base resume. Save as a Gmail draft. Done when the draft exists and the user has seen it.
- **Page prompts** ("Job hunt: write what my resume is missing / a company brief / an application email for the job ..."): read the job from the page. For "what my resume is missing" and the email also read `profile/me`. For a **company brief** read only the job (company, title, place): use only those three as web search terms and never put profile or resume data in a search. Answer in the chat, then write the answer (read the note's version first and use `ifVersion` if it exists) to `notes/<id>__gaps`, `__company` or `__email` (fields in `REF/data-model.md`) so the page shows it.
- After the user says they applied, set the job's status to `applied` and `appliedAt` to today. Before helping with a form or email, check `jobs` for the same company with status applied, interview, offer or rejected; if there is one, tell the user and ask whether to go on.
