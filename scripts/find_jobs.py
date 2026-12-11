"""Find jobs from free job APIs, save each full advert, and list them with a rough fit score.

Usage:
  python scripts/find_jobs.py --q "data analyst" --where London --country gb --days 14 [--source himalayas,adzuna,reed]

Sources
  himalayas  remote jobs, no key, full advert text
  adzuna     most countries; free key from developer.adzuna.com -> ADZUNA_APP_ID, ADZUNA_APP_KEY (snippet only: open the link for the full advert)
  reed       UK; free key from reed.co.uk/developers -> REED_API_KEY (full advert text)
Writes workspace/jobs/ads/<id>.txt for each job and appends new rows to workspace/jobs/found.csv (deduplicated by URL).
"""
import argparse
import csv
import hashlib
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import WS, ensure_dirs, load_profile, slug, strip_html, write_ad  # noqa: E402

UA = {"User-Agent": "job-autopilot/1.0 (+https://github.com)"}
FOUND = os.path.join(WS, "jobs", "found.csv")
COLS = ["id", "found", "source", "title", "company", "location", "salary", "posted", "closing", "url", "fit", "fit_reason"]


def himalayas(q, where, country, days):
    out = []
    for page in (1, 2):
        r = requests.get("https://himalayas.app/jobs/api/search", params={"q": q, "country": country.upper(), "page": page}, headers=UA, timeout=30)
        if r.status_code != 200:
            break
        for j in r.json().get("jobs", []):
            posted = datetime.fromtimestamp(int(j.get("pubDate") or 0), timezone.utc)
            if posted < datetime.now(timezone.utc) - timedelta(days=days):
                continue
            sal = f"{j.get('minSalary') or ''}-{j.get('maxSalary') or ''} {j.get('currency') or ''}".strip(" -") or "Not stated"
            closing = datetime.fromtimestamp(int(j["expiryDate"]), timezone.utc).date().isoformat() if j.get("expiryDate") else ""
            out.append(dict(source="himalayas", title=j["title"], company=j["companyName"], location="Remote", salary=sal,
                            posted=posted.date().isoformat(), closing=closing, url=j.get("applicationLink") or j["guid"],
                            type=j.get("employmentType", ""), description=strip_html(j.get("description", ""))))
        time.sleep(1)
    return out


def adzuna(q, where, country, days):
    aid, key = os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")
    if not (aid and key):
        print("adzuna: set ADZUNA_APP_ID and ADZUNA_APP_KEY (free at developer.adzuna.com) - skipped")
        return []
    r = requests.get(f"https://api.adzuna.com/v1/api/jobs/{country.lower()}/search/1", headers=UA, timeout=30,
                     params={"app_id": aid, "app_key": key, "what": q, "where": where or "", "max_days_old": days, "results_per_page": 50})
    r.raise_for_status()
    out = []
    for j in r.json().get("results", []):
        sal = f"{int(j['salary_min'])}-{int(j['salary_max'])}" if j.get("salary_min") and j.get("salary_max") else "Not stated"
        out.append(dict(source="adzuna", title=j["title"], company=(j.get("company") or {}).get("display_name", ""),
                        location=(j.get("location") or {}).get("display_name", ""), salary=sal, posted=(j.get("created") or "")[:10],
                        closing="", url=j["redirect_url"], type=j.get("contract_time", ""),
                        description="[SNIPPET ONLY - open the link and save the full advert before tailoring]\n" + strip_html(j.get("description", ""))))
    return out


def reed(q, where, country, days):
    key = os.environ.get("REED_API_KEY")
    if not key:
        print("reed: set REED_API_KEY (free at reed.co.uk/developers) - skipped")
        return []
    r = requests.get("https://www.reed.co.uk/api/1.0/search", auth=(key, ""), headers=UA, timeout=30,
                     params={"keywords": q, "locationName": where or "", "distanceFromLocation": 15, "resultsToTake": 50})
    r.raise_for_status()
    out, cutoff = [], datetime.now() - timedelta(days=days)
    for j in r.json().get("results", []):
        try:
            if datetime.strptime(j.get("date", ""), "%d/%m/%Y") < cutoff:
                continue
        except ValueError:
            pass
        d = requests.get(f"https://www.reed.co.uk/api/1.0/jobs/{j['jobId']}", auth=(key, ""), headers=UA, timeout=30)
        desc = strip_html(d.json().get("jobDescription", "")) if d.ok else strip_html(j.get("jobDescription", ""))
        sal = f"{int(j['minimumSalary'])}-{int(j['maximumSalary'])}" if j.get("minimumSalary") and j.get("maximumSalary") else "Not stated"
        out.append(dict(source="reed", title=j["jobTitle"], company=j.get("employerName", ""), location=j.get("locationName", ""),
                        salary=sal, posted=j.get("date", ""), closing=j.get("expirationDate", ""), url=j["jobUrl"], type="",
                        description=desc))
        time.sleep(0.4)
    return out


def fit(job, p):
    text = f"{job['title']}\n{job['description']}".lower()
    skills = [s for s in (p.get("skills") or []) if s]
    hit = [s for s in skills if re.search(re.escape(re.sub(r"\s*\(.*?\)", "", s).lower()), text)]
    titles = (p.get("targets") or {}).get("titles") or []
    title_hit = any(w in job["title"].lower() for t in titles for w in t.lower().split() if len(w) > 3)
    avoid = [a for a in ((p.get("targets") or {}).get("avoid") or []) if a.lower() in text]
    score = round(100 * len(hit) / max(1, len(skills))) + (25 if title_hit else 0) - 40 * len(avoid)
    reason = f"skills: {', '.join(hit[:6]) or 'none'}" + ("; title match" if title_hit else "") + (f"; AVOID: {', '.join(avoid)}" if avoid else "")
    return max(0, min(100, score)), reason


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--q", required=True)
    ap.add_argument("--where", default="")
    ap.add_argument("--country", default="gb")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--source", default="himalayas,adzuna,reed")
    a = ap.parse_args()
    ensure_dirs()
    p = load_profile()
    seen = set()
    if os.path.exists(FOUND):
        for r in csv.DictReader(open(FOUND, encoding="utf-8")):
            seen.update({r["url"], (r["company"].lower(), r["title"].lower())})
    jobs = []
    for s in a.source.split(","):
        fn = {"himalayas": himalayas, "adzuna": adzuna, "reed": reed}.get(s.strip())
        if fn:
            try:
                jobs += fn(a.q, a.where, a.country, a.days)
            except requests.RequestException as e:
                print(f"{s}: {e}")
    new = []
    for j in jobs:
        key = (j["company"].lower(), j["title"].lower())
        if j["url"] in seen or key in seen:
            continue
        seen.update({j["url"], key})
        jid = slug(f"{j['company']}-{j['title']}", 60) + "-" + hashlib.md5(j["url"].encode()).hexdigest()[:5]
        write_ad(jid, {"TITLE": j["title"], "COMPANY": j["company"], "URL": j["url"], "SALARY": j["salary"], "TYPE": j.get("type", ""),
                       "LOCATION": j["location"], "POSTED": j["posted"], "CLOSING": j["closing"], "SOURCE": j["source"]}, j["description"])
        score, reason = fit(j, p)
        new.append(dict(id=jid, found=datetime.now().date().isoformat(), source=j["source"], title=j["title"], company=j["company"],
                        location=j["location"], salary=j["salary"], posted=j["posted"], closing=j["closing"], url=j["url"],
                        fit=score, fit_reason=reason))
    write_header = not os.path.exists(FOUND)
    with open(FOUND, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        if write_header:
            w.writeheader()
        w.writerows(new)
    for r in sorted(new, key=lambda r: -r["fit"])[:25]:
        print(f"{r['fit']:3}  {r['title'][:45]:45}  {r['company'][:25]:25}  {r['salary'][:18]:18}  {r['id']}")
    print(f"{len(new)} new job(s) saved; adverts in workspace/jobs/ads/, list in workspace/jobs/found.csv")


if __name__ == "__main__":
    main()
