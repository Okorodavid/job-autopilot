"""Tracker for applications and outreach (workspace/tracker.csv).

  python scripts/tracker.py add --job <id> --kind application --status applied [--who "Name, Title"] [--url ...] [--note ...]
  python scripts/tracker.py add --job <id> --kind message --status messaged --who "Jane Doe, Finance Manager" --url <profile>
  python scripts/tracker.py set <row> --status interview [--note ...]
  python scripts/tracker.py due        # what needs a follow-up today
  python scripts/tracker.py summary    # counts and the latest 15 rows

Statuses: drafted, approved, applied, messaged, followed_up, replied, interview, offer, rejected, closed
"""
import argparse
import csv
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import WS, ensure_dirs  # noqa: E402

PATH = os.path.join(WS, "tracker.csv")
COLS = ["row", "date", "job", "kind", "who", "url", "status", "last_action", "note"]
WAIT = {"application": 7, "message": 7}   # calendar days before one follow-up
DONE = {"replied", "interview", "offer", "rejected", "closed", "followed_up"}


def load():
    if not os.path.exists(PATH):
        return []
    return list(csv.DictReader(open(PATH, encoding="utf-8")))


def save(rows):
    ensure_dirs()
    with open(PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    for k in ("job", "kind", "status"):
        a.add_argument(f"--{k}", required=True)
    for k in ("who", "url", "note"):
        a.add_argument(f"--{k}", default="")
    s = sub.add_parser("set")
    s.add_argument("row")
    s.add_argument("--status", required=True)
    s.add_argument("--note", default="")
    sub.add_parser("due")
    sub.add_parser("summary")
    x = ap.parse_args()
    rows, today = load(), date.today().isoformat()

    if x.cmd == "add":
        rows.append(dict(row=str(len(rows) + 1), date=today, job=x.job, kind=x.kind, who=x.who, url=x.url, status=x.status,
                         last_action=today, note=x.note))
        save(rows)
        print(f"row {len(rows)} added")
    elif x.cmd == "set":
        for r in rows:
            if r["row"] == x.row:
                r["status"], r["last_action"] = x.status, today
                if x.note:
                    r["note"] = (r["note"] + " | " if r["note"] else "") + x.note
        save(rows)
        print(f"row {x.row} -> {x.status}")
    elif x.cmd == "due":
        due = [r for r in rows if r["status"] in ("applied", "messaged")
               and date.fromisoformat(r["last_action"]) + timedelta(days=WAIT.get(r["kind"], 7)) <= date.today()]
        for r in due:
            print(f"row {r['row']}: {r['kind']} {r['job']} {r['who']} - sent {r['last_action']}, no reply. Draft one follow-up.")
        print(f"{len(due)} follow-up(s) due")
    else:
        from collections import Counter
        c = Counter(r["status"] for r in rows)
        print("  ".join(f"{k}: {v}" for k, v in sorted(c.items())) or "tracker is empty")
        for r in rows[-15:]:
            print(f"{r['row']:>3} {r['date']} {r['kind'][:4]} {r['status']:<11} {r['job'][:40]:<40} {r['who'][:30]}")


if __name__ == "__main__":
    main()
