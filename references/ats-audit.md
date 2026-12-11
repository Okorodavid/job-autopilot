# ATS: how the CV gets past the filter without lying

Applicant tracking systems (Workday, Taleo, iCIMS, Greenhouse...) parse the CV into text and recruiters filter by keywords. Two things matter: the parser can read it, and the advert's words are in it.

## Readable
- One column, real text, standard headings (Profile, Key Skills, Work Experience, Education, Certifications).
- No tables for layout, no text boxes, headers/footers, images, icons or graphs. Contact details in the body, not the header.
- Dates in one format ("Mar 2024 – Present"). Job title then employer.
- Upload PDF unless the site asks for Word; `scripts/cv.py` makes both.
- Two pages at most; one is fine with under 3 years of experience.

## Matched
- Headline = the advert's exact job title.
- Use the advert's term for a thing the person has done: if the advert says "purchase ledger" and the profile says "processed supplier invoices", write "processed supplier invoices on the purchase ledger" only if that is what it was. Reword, never add.
- Put the advert's must-haves in the profile paragraph, the skills line and at least one bullet each.
- Spell out and abbreviate once: "Accounts Payable (AP)".

## The audit (scripts/audit.py)
For every term the advert asks for (from `templates/terms.yml` plus `ats_terms` in the spec):

| In profile | In CV | Result |
|---|---|---|
| yes | yes | covered |
| yes | no | **fix**: add it |
| no | no | **ask**: question for the person |
| no | yes | **UNSUPPORTED**: remove it |

It also flags any number in the CV that is not in the profile (invented "30%", "£2m", "50 clients").

Score = covered / asked-for. "Best honest score" is the ceiling with everything the profile proves. A low ceiling means a weak fit: say so and suggest skipping, rather than stretching.

Add a job-specific term to the spec when the advert leans on something not in terms.yml:
```json
"ats_terms": [{"label": "Bloomberg", "ad": "bloomberg", "cv": "bloomberg"}]
```

## Advert file format (workspace/jobs/ads/<id>.txt)
```
TITLE: Accounts Assistant
COMPANY: Example Ltd
URL: https://...
SALARY: 26000-28000
LOCATION: Leeds
CLOSING: 2026-12-20
--- DESCRIPTION ---
<full advert text, pasted or saved from the page>
```
For a job found in the browser, write this file yourself from the page text.

## spec.json schema (workspace/packs/<id>/spec.json)
```json
{
  "id": "example-ltd-accounts-assistant",
  "employer": "Example Ltd",
  "headline": "Accounts Assistant",
  "profile": "3-4 sentences, true, in the advert's words where proven.",
  "skills": ["Accounts Payable (AP)", "Bank Reconciliations", "Xero", "Excel"],
  "roles": [
    {"id": "brightco", "bullets": ["reordered / reworded bullets, facts unchanged"]},
    {"id": "cafe"}
  ],
  "projects": [{"id": "dashboard"}],
  "additional": [],
  "certifications": ["only from profile.yml"],
  "ats_terms": []
}
```
A role with no `bullets` uses the profile's bullets as they are. Titles, employers, dates, education and contact details always come from `profile.yml`.
