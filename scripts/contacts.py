"""Find who to contact about one job: named contacts the advert itself publishes, plus LinkedIn search links
for the likely hiring manager and for people in the team who could refer. Writes contacts.md into the pack.

Usage: python scripts/contacts.py workspace/packs/<id>

It never guesses email addresses. Only emails and names printed in the advert are listed as contacts;
everything else is a search link the person (or the agent, in their browser) opens and chooses from.
"""
import os
import re
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_json, read_ad  # noqa: E402

TEAM = [
    (r"financ|account|payable|receivable|credit|payroll|audit|tax", "Finance", ["Finance Manager", "Financial Controller", "Head of Finance"]),
    (r"data|analyst|insight|BI\b|report", "Data", ["Head of Data", "Analytics Manager", "Data Manager"]),
    (r"project|PMO|programme|delivery", "PMO", ["PMO Manager", "Programme Manager", "Head of Delivery"]),
    (r"admin|receptionist|secretar|coordinator|office", "Operations", ["Office Manager", "Operations Manager", "Practice Manager"]),
    (r"customer|service|support|contact cent", "Customer Service", ["Customer Service Manager", "Head of Customer Service"]),
    (r"market|social|content|brand", "Marketing", ["Marketing Manager", "Head of Marketing"]),
    (r"sales|business development|account exec", "Sales", ["Sales Manager", "Head of Sales"]),
    (r"HR|people|recruit|talent", "People", ["HR Manager", "Head of People"]),
    (r"nurse|health|clinic|patient|care", "Clinical / Admin", ["Service Manager", "Practice Manager", "Ward Manager"]),
    (r"engineer|developer|software", "Engineering", ["Engineering Manager", "Head of Engineering"]),
]


def li(q):
    return "https://www.linkedin.com/search/results/people/?keywords=" + quote(q)


def main(pack):
    spec = load_json(os.path.join(pack, "spec.json"))
    meta, ad = read_ad(spec["id"])
    title, company = meta.get("TITLE", spec.get("headline", "")), meta.get("COMPANY", spec.get("employer", ""))

    emails = sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", ad)))
    named = re.findall(r"(?:contact|speak to|email|call|enquiries? (?:to|about this (?:post|role|job))?)[:\s]+((?:Mr|Mrs|Ms|Miss|Dr)?\.?\s?[A-Z][a-z]+ [A-Z][a-z'-]+)", ad)
    manager_line = re.findall(r"(?:report(?:ing)? (?:in)?to|line manager)[:\s]+(?:the\s)?([A-Z][\w &/-]{3,50})", ad)

    team, managers = "Team", ["Hiring Manager"]
    for pat, t, m in TEAM:
        if re.search(pat, title, re.I):
            team, managers = t, m
            break
    if manager_line:
        managers = [manager_line[0].strip()] + managers

    out = [f"# Contacts: {title} at {company}", ""]
    out += ["## Published in the advert (safe to use)"]
    out += [f"- email: {e}" for e in emails] or ["- no email published"]
    out += [f"- named: {n}" for n in dict.fromkeys(named)]
    if manager_line:
        out += [f"- reports to: {manager_line[0].strip()}"]
    out += ["", "## Likely hiring manager (open, pick the one whose title matches the team)"]
    out += [f"- {m}: {li(f'{m} {company}')}" for m in dict.fromkeys(managers)]
    out += ["", "## People who could refer (same team, or anyone who worked where the person worked)"]
    short = re.sub(r"\s*[(\[].*?[)\]]|\s+[-|–].*$", "", title).strip() or title
    out += [f"- {team} team at {company}: {li(f'{team} {company}')}",
            f"- Same job title at {company}: {li(f'{short} {company}')}",
            f"- Recruiters at {company}: {li(f'Talent Acquisition {company}')}"]
    out += ["", "## Chosen (fill in after looking)", "| Role | Name | Title | Profile URL | Why them |", "|---|---|---|---|---|",
            "| Hiring manager |  |  |  |  |", "| Referrer 1 |  |  |  |  |", "| Referrer 2 |  |  |  |  |"]
    open(os.path.join(pack, "contacts.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"{spec['id']}: {len(emails)} published email(s), {len(set(named))} named contact(s) -> {pack}/contacts.md")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for p in sys.argv[1:]:
        main(p)
