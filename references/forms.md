# Helping fill an application form

- The user asked for this job, in the chat. Open the job's `url` in the browser the user uses with Claude (Claude in Chrome or the built-in browser) and go to its Apply button. No browser tool (ChatGPT may have none)? Ask the user to open the form and paste or photograph its questions, then give the answers one by one to copy.
- **Sign-in wall** (Workday, Indeed and LinkedIn always have one; Greenhouse, Lever, Teamtailor and Recruitee usually do not): first look for the same job on the company's own site. If there is none, ask the user to sign in or create the account themselves, then go on. Never type passwords or codes, never solve CAPTCHAs.
- **Does the job accept them?** Compare the ad's must-haves with the resume (current student, a language, a permit, years). If one clearly does not match, say it before filling and ask whether to go on.
- Cookie notice: decline what is optional.
- Read the whole form, fill what the resume answers, then ask the user everything else in one message.
- Fill fields from `profile/me` (`resume`, `resumeText`) and the tailored resume for this job if one exists (`pdf` path from its build report, in `~/Documents/Job Hunt/`), else the resume they gave you.
- Every answer must already be in the resume or the user's own words (rule from ai-job-search, MIT). If a field needs something new (salary expectation, notice period, work permit, non-compete, why this company), ask the user and use their words.
- **Leave these to the user, never guess them, even from the resume:** gender, pronouns, ethnic origin, religion, sexual orientation, disability, health, veteran status. They are nearly always optional: say so. Also theirs: consent and privacy boxes, newsletters, "Apply with LinkedIn".
- Leave hidden fields empty, and any field marked for robots.
- **Resume file:** upload it only with the user's OK in this chat, because many sites send it at once, before Submit. Use the browser's file upload tool on the file field; do not click the upload button, it opens a window you cannot use. If the upload is refused, give the user the file's path to add it by hand.
- **Lists and city fields** often ignore a pasted value: type it, wait for the suggestions, click the right one.
- **Check before you finish:** read the form again, and once more after the resume upload (some sites then change the fields). Lists, city and phone must show the value you chose. List the required fields that are still empty.
- Stop before Submit. Show the user a summary of what you filled and what is left, and let them press Submit. Keep the tab open: closing it loses the answers. Then offer to mark the job "applied" on the page.
