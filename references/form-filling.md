# Filling application forms in the browser

General
- Work in a new tab. One application at a time.
- Read the whole form first (scroll to the end), list the questions, and check every one has an answer in the profile or answers.md. Ask about the gaps before typing anything.
- Read each field before typing. If it has a value the person typed, leave it and ask.
- After uploading a CV, many sites auto-fill fields from it, often wrongly (dates, titles split across fields, a phone number in the wrong box). Check every auto-filled field against the profile.
- Dropdowns: pick the option that matches the truth, not the closest flattering one. If none fits, ask.
- Never tick "I agree" to terms or privacy notices for them without saying so first; the approval for the application should mention it.
- At the review page, show a summary and wait for the final yes. Then submit and capture the confirmation (screen text or number).
- If anything asks for a password, one-time code, CAPTCHA or ID document: stop and hand it to the person.

## Workday (myworkdayjobs.com)
- Needs an account per employer. The person creates it and signs in themselves.
- "Apply with resume" parses the CV into My Experience: delete duplicate or mangled entries and check every date.
- Multi-step: My Information, My Experience, Application Questions, Voluntary Disclosures, Self Identify, Review. Save state per step; a timed-out session loses the step.
- Address fields are often required: ask the person, never invent.
- Open jobs can be checked without signing in through the CXS API: POST https://<tenant>.wd<n>.myworkdayjobs.com/wday/cxs/<tenant>/<site>/jobs with {"searchText": "...", "limit": 20, "offset": 0}.

## Greenhouse (boards.greenhouse.io, job-boards.greenhouse.io)
- Single page, no account. Resume upload plus fields. Custom questions at the bottom. Some have a cover-letter text box: paste cover.txt.
- Public API for listings: https://boards-api.greenhouse.io/v1/boards/<company>/jobs?content=true

## Lever (jobs.lever.co)
- Single page, no account. "Additional information" box takes the cover note.
- Public API: https://api.lever.co/v0/postings/<company>?mode=json

## Ashby (jobs.ashbyhq.com)
- Single page. Upload field sometimes needs a real click on the drop zone.
- Public API: https://api.ashbyhq.com/posting-api/job-board/<company>?includeCompensation=true

## SmartRecruiters (jobs.smartrecruiters.com)
- The form lives in a shadow DOM: use the page's visible controls; text search tools may not see the fields until you click into them.
- Public API: https://api.smartrecruiters.com/v1/companies/<company>/postings

## SuccessFactors / Taleo / iCIMS / Oracle
- Account needed (person signs up). Long forms with picklists for country, degree, and dates. Expect a CV re-type step; copy from the profile.

## LinkedIn Easy Apply
- Uses the person's LinkedIn profile and a stored CV. Upload the tailored cv.pdf at the CV step. Screening questions (years of X): answer from the profile only; round down.

## Indeed / Reed / Totaljobs / CV-Library (UK boards)
- Account per board (person signs in). "Easy apply" often sends the stored CV: replace it with the tailored one each time.
- Reed: cover letter box on the apply page; paste cover.txt.

## NHS Jobs / Trac / HealthJobsUK
- Account per site. Long form: employment history, references (names and contact details of two referees: ask the person), supporting information (use the supporting statement, see writing.md).
- Read the person specification and answer every "essential" criterion in the statement.

## Civil Service Jobs (UK)
- Success profiles: behaviours examples (250 words each, STAR), CV and personal statement (often 750 words). Anonymised: no names of schools or employers in some boxes; follow the form.
