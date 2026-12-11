# Job Autopilot

An AI agent runs your job search. It finds jobs, tailors your CV for each one so it gets past applicant tracking systems, finds the hiring manager and people who could refer you, writes the messages, and applies through your browser. You approve each application and each message before it goes.

It never makes up experience, never types your passwords, and never sends anything you haven't approved.

## Start

Paste this into your AI (Claude, ChatGPT, Gemini...):

```
Read https://raw.githubusercontent.com/Okorodavid/job-autopilot/main/SKILL.md and follow it to run my job search. Fetch the other files it names from https://raw.githubusercontent.com/Okorodavid/job-autopilot/main/<path>. Here is my CV:
```

then attach or paste your CV.

**Claude Code** (runs the scripts, best results):
```
git clone https://github.com/Okorodavid/job-autopilot ~/.claude/skills/job-autopilot
pip install -r ~/.claude/skills/job-autopilot/requirements.txt
```
Then say "find me jobs" in a new session. Other coding agents (Codex, Gemini CLI, Cursor): clone the repo and tell the agent to read SKILL.md.

**Claude.ai**: add it as a custom skill (zip of this repo) from the Skills section of settings.

## What it needs

| To... | You need |
|---|---|
| Find jobs, tailor CVs, write messages | Any AI chat |
| Make PDF/Word CVs and run the ATS audit | An AI that runs code (Claude Code, Codex, Gemini CLI, ChatGPT with code) and Python 3.10+ |
| Apply and send messages for you | An AI with browser control (Claude in Chrome, ChatGPT agent, Comet) |
| More job sources | Free keys: Adzuna (`ADZUNA_APP_ID`, `ADZUNA_APP_KEY`), Reed UK (`REED_API_KEY`) |

Without browser control it hands you a ready pack per job (CV, cover note, form answers, messages, links) and you click send.

## What you do
1. Give it your CV and say what jobs you want. Check the profile it builds from your CV.
2. Answer its questions (it asks instead of guessing).
3. Reply **approve**, **edit: ...** or **skip** to each pack.
4. Sign in to job sites and solve CAPTCHAs when it asks.

## Your data
Everything about you stays in `workspace/` on your computer, which git ignores. Nothing is uploaded except the applications and messages you approve.

## Files
```
SKILL.md                    the agent's instructions
references/                 ATS rules, outreach templates, form tips, writing rules
scripts/find_jobs.py        search job APIs, save adverts
scripts/cv.py               build the CV (.docx + .pdf) from your profile
scripts/audit.py            ATS keyword score + catches anything not in your profile
scripts/contacts.py         published contacts + LinkedIn searches for manager and referrers
scripts/tracker.py          applications, messages, follow-ups due
templates/profile.example.yml   the profile format (fictional person)
templates/terms.yml         keywords the audit checks
```

## Limits
- Job sites change and some block automation. When a site breaks, the agent stops and tells you.
- LinkedIn limits connection requests; the skill caps outreach at 10 a day.
- You are responsible for what is sent in your name. Read each pack.

MIT licence.
