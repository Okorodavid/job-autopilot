"""ATS audit for one job pack: score the person's full profile ("original") and the tailored CV against the advert,
then split every gap into fix / ask / UNSUPPORTED. Writes audit.json and audit.md into the pack.

Usage: python scripts/audit.py workspace/packs/<id>

fix          the advert wants it, the profile proves it, the CV doesn't say it  -> add it in the advert's words
ask          the advert wants it, the profile doesn't prove it                  -> question for the person, never added
UNSUPPORTED  the CV says it, the profile doesn't                                -> remove it
numbers      figures in the CV that appear nowhere in the profile               -> remove or confirm
skills       skills-line entries with no matching word in the profile           -> remove or confirm
reworded     bullets that differ from the profile's wording                     -> show the person, side by side
headline     a headline that is not the advert's job title                      -> fix
"""
import difflib
import json
import os
import re
import sys

import docx
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TERMS, load_json, load_profile, profile_text, read_ad  # noqa: E402


def cv_text(pack):
    d = docx.Document(os.path.join(pack, "cv.docx"))
    return "\n".join(p.text for p in d.paragraphs)


def numbers(text):
    return {n.replace(",", "") for n in re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?%?", text)}


def audit(pack):
    spec = load_json(os.path.join(pack, "spec.json"))
    p = load_profile()
    meta, ad = read_ad(spec["id"])
    orig, cv = profile_text(p), cv_text(pack)
    terms = yaml.safe_load(open(TERMS, encoding="utf-8"))["terms"] + (spec.get("ats_terms") or [])
    # job title words don't count as claims (the headline repeats the advert's title)
    title_words = re.escape(spec.get("headline", "") or meta.get("TITLE", ""))
    cv_no_title = re.sub(title_words, " ", cv, flags=re.I) if title_words else cv

    def evidence(pat):
        return next((l.strip() for l in orig.splitlines() if re.search(pat, l, re.I)), "")

    rows = []
    for t in terms:
        if not re.search(t["ad"], ad, re.I):
            continue
        pat = t.get("cv") or t["ad"]
        rows.append(dict(term=t["label"], in_orig=bool(re.search(pat, orig, re.I)), in_cv=bool(re.search(pat, cv, re.I)),
                         claimed=bool(re.search(pat, cv_no_title, re.I)), evidence=evidence(pat)))

    # skills line: every entry needs at least one significant word (stem) found in the profile
    stop = {"and", "the", "of", "for", "with", "skills", "management", "basic", "advanced"}
    skills_unproven = []
    for sk in spec.get("skills", []):
        words = [w for w in re.findall(r"[A-Za-z0-9+#.]+", sk) if w.lower() not in stop and len(w) > 1]
        if not any(re.search(re.escape(w[:5] if len(w) > 5 else w), orig, re.I) for w in words):
            skills_unproven.append(sk)

    # bullets: list every reworded one next to the closest profile bullet
    reworded = []
    prof_roles = {r["id"]: r for r in (p.get("roles") or []) + (p.get("projects") or [])}
    for r in (spec.get("roles") or []) + (spec.get("projects") or []):
        src = (prof_roles.get(r["id"]) or {}).get("bullets") or []
        for b in r.get("bullets") or []:
            if b not in src:
                near = difflib.get_close_matches(b, src, n=1, cutoff=0) or [""]
                reworded.append(dict(role=r["id"], cv=b, profile=near[0]))

    ad_title = meta.get("TITLE", "")
    headline = spec.get("headline", "")
    headline_ok = not headline or not ad_title or re.sub(r"\W", "", headline.lower()) in re.sub(r"\W", "", ad_title.lower())
    # terms the CV claims that the advert didn't ask for, but the profile can't back either
    extra = []
    for t in terms:
        pat = t.get("cv") or t["ad"]
        if re.search(pat, cv_no_title, re.I) and not re.search(pat, orig, re.I) and t["label"] not in [r["term"] for r in rows]:
            extra.append(t["label"])

    n = len(rows) or 1
    res = dict(
        id=spec["id"], title=meta.get("TITLE", spec.get("headline", "")), company=meta.get("COMPANY", spec.get("employer", "")),
        score_original=round(100 * sum(r["in_orig"] for r in rows) / n),
        score_cv=round(100 * sum(r["in_cv"] for r in rows) / n),
        score_ceiling=round(100 * sum(r["in_orig"] or r["in_cv"] for r in rows) / n),
        fix=[r["term"] for r in rows if r["in_orig"] and not r["in_cv"]],
        ask=[r["term"] for r in rows if not r["in_orig"] and not r["in_cv"]],
        unsupported=[r["term"] for r in rows if r["claimed"] and not r["in_orig"]] + extra,
        skills_unproven=skills_unproven, reworded=reworded, headline_ok=headline_ok,
        new_numbers=sorted(numbers(cv) - numbers(orig) - numbers(" ".join(str(v) for v in meta.values()))),
        terms=rows,
    )
    json.dump(res, open(os.path.join(pack, "audit.json"), "w", encoding="utf-8"), indent=1)
    md = [f"# ATS audit: {res['title']} at {res['company']}", "",
          f"Profile {res['score_original']}%  ->  tailored CV {res['score_cv']}%  (best honest score {res['score_ceiling']}%)", "",
          "| Term the advert asks for | In profile | In CV | Profile evidence |", "|---|---|---|---|"]
    md += [f"| {r['term']} | {'yes' if r['in_orig'] else 'no'} | {'yes' if r['in_cv'] else 'no'} | {r['evidence'][:90]} |" for r in rows]
    md += ["", f"**Fix (add in the advert's words):** {', '.join(res['fix']) or 'none'}",
           f"**Ask the person:** {', '.join(res['ask']) or 'none'}",
           f"**UNSUPPORTED (remove):** {', '.join(res['unsupported']) or 'none'}",
           f"**Numbers not in the profile:** {', '.join(res['new_numbers']) or 'none'}",
           f"**Skills with no match in the profile:** {', '.join(skills_unproven) or 'none'}",
           f"**Headline matches the advert title:** {'yes' if headline_ok else 'NO - use: ' + ad_title}",
           "", "## Reworded bullets (show the person; the fact must be the same)"]
    md += [f"- **CV:** {x['cv']}\n  **Profile:** {x['profile']}" for x in reworded] or ["none"]
    open(os.path.join(pack, "audit.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    return res


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for pk in sys.argv[1:]:
        a = audit(pk)
        flag = " | UNSUPPORTED: " + ", ".join(a["unsupported"]) if a["unsupported"] else ""
        flag += " | NEW NUMBERS: " + ", ".join(a["new_numbers"]) if a["new_numbers"] else ""
        flag += " | SKILLS NOT IN PROFILE: " + ", ".join(a["skills_unproven"]) if a["skills_unproven"] else ""
        flag += " | HEADLINE != ADVERT TITLE" if not a["headline_ok"] else ""
        flag += f" | {len(a['reworded'])} reworded bullet(s) to show" if a["reworded"] else ""
        print(f"{a['id']}: profile {a['score_original']}% -> cv {a['score_cv']}% | fix: {', '.join(a['fix']) or '-'} | ask: {', '.join(a['ask']) or '-'}{flag}")
