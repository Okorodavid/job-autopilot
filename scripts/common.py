"""Shared paths and profile helpers. The workspace (personal data) defaults to <repo>/workspace; set JOB_AUTOPILOT_WORKSPACE to move it."""
import json
import os
import re
import sys

import yaml

try:  # job titles can contain any script; a cp1252 console must not crash on them
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.environ.get("JOB_AUTOPILOT_WORKSPACE", os.path.join(ROOT, "workspace"))
ADS = os.path.join(WS, "jobs", "ads")
PACKS = os.path.join(WS, "packs")
TERMS = os.path.join(ROOT, "templates", "terms.yml")


def ensure_dirs():
    for d in (WS, ADS, PACKS):
        os.makedirs(d, exist_ok=True)


def load_profile(path=None):
    path = path or os.path.join(WS, "profile.yml")
    if not os.path.exists(path):
        raise SystemExit(f"No profile at {path}. Copy templates/profile.example.yml there and fill it from the CV first.")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def profile_text(p):
    """Everything the person has evidenced, as one block of text (the 'original CV' for the audit)."""
    out = [p.get("name", "")] + [str(v) for v in (p.get("contact") or {}).values()]
    out += p.get("summary_facts", []) or []
    for r in p.get("roles", []) or []:
        out += [r.get("title", ""), r.get("org", ""), r.get("dates", "")] + (r.get("bullets") or [])
    for r in p.get("projects", []) or []:
        out += [r.get("name", ""), r.get("desc", ""), str(r.get("dates", ""))] + (r.get("bullets") or [])
    for e in p.get("education", []) or []:
        out += [e.get("qualification", ""), e.get("institution", ""), e.get("dates", "")]
    out += p.get("certifications", []) or []
    out += p.get("skills", []) or []
    out += p.get("additional", []) or []
    return "\n".join(str(x) for x in out if x)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def slug(s, n=60):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:n] or "job"


def read_ad(job_id):
    """Advert text files: header lines 'KEY: value', then '--- DESCRIPTION ---', then the full advert."""
    path = os.path.join(ADS, f"{job_id}.txt")
    if not os.path.exists(path):
        raise SystemExit(f"No advert saved at {path}")
    raw = open(path, encoding="utf-8").read()
    head, _, desc = raw.partition("--- DESCRIPTION ---")
    meta = dict(l.split(": ", 1) for l in head.splitlines() if ": " in l)
    return meta, desc or raw


def write_ad(job_id, meta, description):
    ensure_dirs()
    lines = [f"{k}: {v}" for k, v in meta.items() if v not in (None, "")]
    with open(os.path.join(ADS, f"{job_id}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n--- DESCRIPTION ---\n" + (description or ""))


def strip_html(s):
    s = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", s or "", flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    for a, b in (("&amp;", "&"), ("&nbsp;", " "), ("&lt;", "<"), ("&gt;", ">"), ("&#39;", "'"), ("&quot;", '"')):
        s = s.replace(a, b)
    return re.sub(r"\n\s*\n+", "\n", s).strip()
