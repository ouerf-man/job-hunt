---
name: inbox
description: Checks the user's Gmail for replies to their job applications, updates each job's status on the Job Hunt page, finds interview invitations and, after the user confirms, adds them to Google Calendar with prep notes (company mission and values, technical topics, questions). Use when the user types /job-hunt:inbox, opens Claude to check on applications, or asks if companies replied; also when the page sends "Check my email for replies".
---

# Job hunt · inbox

Paths: `REF` = base + `/../../references`. Read `REF/artifact-tools.md`, `REF/data-model.md`, `REF/interview-prep.md`, `REF/application-email.md`.

1. **Connectors.** Gmail and Google Calendar connectors must be on. If one is missing, tell the user to turn it on in Claude's settings (Connectors), and stop.
2. **Jobs.** Read the page's `jobs` (status not `new` or `hidden` first, then the rest) and `meta/state.lastInbox`.
3. **Mail.** Search Gmail since `lastInbox` (or the last 30 days): each company name of applied/saved jobs, plus `application OR candidature OR interview OR entretien OR "next steps"`. At most 50 threads. Skip job alerts, newsletters and no-reply marketing.
   Done when each relevant email is matched to a job or set aside as unmatched.
4. **Status.** Classify each matched email: rejection → `rejected`; next step or assessment → `interview` only if a call/meeting is planned, else keep `applied`; interview invite → `interview`; offer → `offer`. Write the status with `ifVersion`.
5. **Interviews.** List the interviews found (company, date/time with timezone, format, link). Ask "Add these to Google Calendar?" On yes, for each: write prep notes per `REF/interview-prep.md` (use `notes/<id>__company` if present; otherwise research the company now, company name and role only), create the event titled "Interview — <Company> (<Title>)" with the prep notes in the description, then write `interviews/<id>`.
   Done when each confirmed interview is in Calendar and on the page.
6. **Replies.** For emails that need an answer, offer drafts per `REF/application-email.md`. Save drafts in Gmail; send only on the user's word for that email.
7. **State + report.** Write `meta/state.lastInbox`. Tell the user in under 10 lines: replies per company, status changes, interviews added, drafts waiting.
