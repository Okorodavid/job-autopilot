"""ATS audit for one job pack: score the person's full profile ("original") and the tailored CV against the advert,
then split every gap into fix / ask / UNSUPPORTED. Writes audit.json and audit.md into the pack.

Usage: python scripts/audit.py workspace/packs/<id>

fix          the advert wants it, the profile proves it, the CV doesn't say it  -> add it in the advert's words
ask          the advert wants it, the profile doesn't prove it                  -> question for the person, never added
UNSUPPORTED  the CV says it, the profile doesn't                                -> remove it
numbers      figures in the CV that appear nowhere in the profile               -> remove or confirm
"""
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

    rows = []
    for t in terms:
        if not re.search(t["ad"], ad, re.I):
            continue
        pat = t.get("cv") or t["ad"]
        rows.append(dict(term=t["label"], in_orig=bool(re.search(pat, orig, re.I)), in_cv=bool(re.search(pat, cv, re.I)),
                         claimed=bool(re.search(pat, cv_no_title, re.I))))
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
        new_numbers=sorted(numbers(cv) - numbers(orig) - numbers(" ".join(str(v) for v in meta.values()))),
        terms=rows,
    )
    json.dump(res, open(os.path.join(pack, "audit.json"), "w", encoding="utf-8"), indent=1)
    md = [f"# ATS audit: {res['title']} at {res['company']}", "",
          f"Profile {res['score_original']}%  ->  tailored CV {res['score_cv']}%  (best honest score {res['score_ceiling']}%)", "",
          "| Term the advert asks for | In profile | In CV |", "|---|---|---|"]
    md += [f"| {r['term']} | {'yes' if r['in_orig'] else 'no'} | {'yes' if r['in_cv'] else 'no'} |" for r in rows]
    md += ["", f"**Fix (add in the advert's words):** {', '.join(res['fix']) or 'none'}",
           f"**Ask the person:** {', '.join(res['ask']) or 'none'}",
           f"**UNSUPPORTED (remove):** {', '.join(res['unsupported']) or 'none'}",
           f"**Numbers not in the profile:** {', '.join(res['new_numbers']) or 'none'}"]
    open(os.path.join(pack, "audit.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    return res


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for pk in sys.argv[1:]:
        a = audit(pk)
        flag = " | UNSUPPORTED: " + ", ".join(a["unsupported"]) if a["unsupported"] else ""
        flag += " | NEW NUMBERS: " + ", ".join(a["new_numbers"]) if a["new_numbers"] else ""
        print(f"{a['id']}: profile {a['score_original']}% -> cv {a['score_cv']}% | fix: {', '.join(a['fix']) or '-'} | ask: {', '.join(a['ask']) or '-'}{flag}")
