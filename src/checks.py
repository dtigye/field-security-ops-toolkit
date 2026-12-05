"""Governance checks on the security risk register.

A register is only useful if it is kept up: every risk has an owner, reviews
happen on time, leadership signs off the risks it chooses to live with, and the
scores make sense. These checks find the places where that has slipped.

Run:  python -m src.checks
"""

import csv
from datetime import date
from pathlib import Path

from src.generate import AS_OF, SIGNOFF_THRESHOLD

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"

# Score bands on the 5 x 5 matrix (likelihood x impact)
BANDS = [(1, "Low"), (5, "Medium"), (10, "High"), (15, "Very high"), (20, "Unacceptable")]


def band(score):
    """Return the band name for a likelihood x impact score (1-25)."""
    name = BANDS[0][1]
    for floor, label in BANDS:
        if score >= floor:
            name = label
    return name


def load_risks(path=DATA / "risks.csv"):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("present", "projected", "residual"):
            l, i = int(r[f"{k}_likelihood"]), int(r[f"{k}_impact"])
            r[f"{k}_score"] = l * i
            r[f"{k}_band"] = band(l * i)
    return rows


# Each check takes one risk and returns a short reason if it fails, else None.

def no_owner(r):
    return "No owner named" if not r["owner"].strip() else None


def review_overdue(r, as_of=AS_OF):
    due = date.fromisoformat(r["review_due"])
    return f"Review was due {due.isoformat()}" if due < as_of else None


def needs_signoff(r):
    if r["residual_score"] >= SIGNOFF_THRESHOLD and not r["signed_off_by"].strip():
        return (f"Residual score {r['residual_score']} is at or above the sign-off "
                f"threshold of {SIGNOFF_THRESHOLD}, with no sign-off")
    return None


def residual_above_present(r):
    if r["residual_score"] > r["present_score"]:
        return (f"Residual score {r['residual_score']} is higher than present score "
                f"{r['present_score']}: controls cannot raise a risk")
    return None


def no_prevention(r):
    return "No prevention measures recorded" if not r["prevention"].strip() else None


def no_mitigation(r):
    return "No mitigation measures recorded" if not r["mitigation"].strip() else None


CHECKS = [no_owner, review_overdue, needs_signoff, residual_above_present,
          no_prevention, no_mitigation]


def run_checks(risks):
    """Return a sorted list of (risk_id, check_name, reason)."""
    found = []
    for r in risks:
        for check in CHECKS:
            reason = check(r)
            if reason:
                found.append((r["risk_id"], check.__name__, reason))
    return sorted(found)


def main():
    risks = load_risks()
    found = run_checks(risks)
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / "register_exceptions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["risk_id", "check", "reason"])
        w.writerows(found)
    print(f"{len(risks)} risks checked, {len(found)} exceptions found:")
    for rid, chk, reason in found:
        print(f"  {rid}  {chk:<24} {reason}")


if __name__ == "__main__":
    main()
