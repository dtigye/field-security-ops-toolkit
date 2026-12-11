"""Journey management rules: go/no-go, partner duty of care and the missed check-in ladder.

Every trip request is checked against the go/no-go rules before it is approved.
Partner visits also need a shared duty of care in place. Once a trip is on the
road, each check-in that comes in late starts the ladder: at 15 minutes call
every number, at 30 minutes alert the Regional Security Lead quietly, and at 60
minutes declare an incident and activate the crisis plan.

Each rule takes one trip and returns a short reason if it fails, else None, so
every rule can be tested on its own.

Run:  python -m src.rules
"""

import csv
from datetime import datetime, timedelta
from pathlib import Path

from src.generate import (APPROVER_ROLES, AVOID_ROUTES, DAY_END, DAY_START,
                          ESCALATION_GRACE_MIN, INCIDENT_WINDOW_HOURS, LADDER)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
FMT = "%Y-%m-%d %H:%M"


def parse(text):
    """Turn '2026-03-04 07:30' into a datetime; an empty cell becomes None."""
    return datetime.strptime(text, FMT) if text else None


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(data=DATA):
    """Load everything the rules need. Times become datetimes; lookups become dicts."""
    trips = read_csv(data / "trips.csv")
    for t in trips:
        t["depart"], t["planned_arrival"] = parse(t["depart"]), parse(t["planned_arrival"])
    alerts = read_csv(data / "security_alerts.csv")
    for a in alerts:
        a["when"] = parse(a["when"])
    checkins = read_csv(data / "checkins.csv")
    for c in checkins:
        c["due"], c["received"] = parse(c["due"]), parse(c["received"])
    escalations = read_csv(data / "escalations.csv")
    for e in escalations:
        e["step"], e["logged_at"] = int(e["step"]), parse(e["logged_at"])
    return {
        "trips": trips,
        "alerts": alerts,
        "checkins": checkins,
        "escalations": escalations,
        "routes": {r["route_id"]: r for r in read_csv(data / "routes.csv")},
        "staff": {s["staff_id"]: s for s in read_csv(data / "staff.csv")},
    }


# ---------------------------------------------------------------------------
# Go/no-go rules. Each takes a trip and the loaded context.
# ---------------------------------------------------------------------------

def red_route(t, ctx):
    """Golden rule 2: no travel on a red-rated route without senior approval."""
    route = ctx["routes"][t["route_id"]]
    if route["route_rating"] != "Red":
        return None
    approver = ctx["staff"].get(t["red_route_approved_by"])
    if approver is None or approver["role"] not in APPROVER_ROLES:
        return f"Red-rated route {t['route_id']} with no approval from an Area or Regional Director"
    return None


def travel_in_dark(t, ctx):
    """Golden rule 1: leave after first light and arrive before dark, on the same day."""
    dep, arr = t["depart"], t["planned_arrival"]
    if dep.time() < DAY_START:
        return f"Leaves at {dep:%H:%M}, before {DAY_START:%H:%M}"
    if arr.date() != dep.date() or arr.time() > DAY_END:
        return f"Arrives at {arr:%H:%M}, after {DAY_END:%H:%M}"
    return None


def no_comms(t, ctx):
    """Golden rule 3: a working phone and satellite phone, tested before leaving."""
    return "Communications check failed" if t["comms_check"] != "Pass" else None


def driver_not_vetted(t, ctx):
    """Golden rule 3: only drivers on the vetted list."""
    driver = ctx["staff"].get(t["driver_id"])
    if driver is None or driver["role"] != "Driver" or driver["driver_vetted"] != "Yes":
        return f"Driver {t['driver_id']} is not on the vetted list"
    return None


def recent_incident(t, ctx):
    """An incident reported on the same route in the hours before departure."""
    since = t["depart"] - timedelta(hours=INCIDENT_WINDOW_HOURS)
    for a in ctx["alerts"]:
        if (a["kind"] == "Incident on route" and a["route_id"] == t["route_id"]
                and since <= a["when"] < t["depart"]):
            return f"Incident on this route in the last {INCIDENT_WINDOW_HOURS} hours ({a['alert_id']})"
    return None


def election_or_curfew(t, ctx):
    """No road travel in a region on an election day or under a curfew."""
    region = ctx["routes"][t["route_id"]]["region"]
    for a in ctx["alerts"]:
        if (a["kind"] in ("Election day", "Curfew") and a["region"] == region
                and a["when"].date() == t["depart"].date()):
            return f"{a['kind']} in {region} ({a['alert_id']})"
    return None


def avoid_route(t, ctx):
    """Golden rule 7: no staff travel where the register's agreed response is Avoid."""
    risk = AVOID_ROUTES.get(t["route_id"])
    return f"Route {t['route_id']} is closed to staff travel under {risk} (Avoid)" if risk else None


GO_NO_GO = [red_route, travel_in_dark, no_comms, driver_not_vetted,
            recent_incident, election_or_curfew, avoid_route]


def decide(t, ctx):
    """Run every go/no-go rule. Any reason at all means NO-GO."""
    reasons = [r for r in (rule(t, ctx) for rule in GO_NO_GO) if r]
    return ("NO-GO" if reasons else "GO"), reasons


# ---------------------------------------------------------------------------
# Partner visits: a shared duty of care
# ---------------------------------------------------------------------------

def duty_of_care_gaps(t):
    """What is missing before a partner visit can go: briefing, partner's security, a contact each side."""
    if t["trip_type"] != "Partner visit":
        return []
    gaps = []
    if t["partner_briefed"] != "Yes":
        gaps.append("partner not briefed")
    if t["partner_security_confirmed"] != "Yes":
        gaps.append("partner's own security arrangements not confirmed")
    if not t["partner_contact"].strip():
        gaps.append("no named contact at the partner")
    if not t["cedarline_contact"].strip():
        gaps.append("no named Cedarline contact")
    return gaps


# ---------------------------------------------------------------------------
# The missed check-in ladder
# ---------------------------------------------------------------------------

def steps_required(due, received):
    """Which ladder steps were needed: every step whose time passed before the check-in came in."""
    needed = []
    for step, (minutes, action) in enumerate(LADDER, start=1):
        trigger = due + timedelta(minutes=minutes)
        if received is None or received > trigger:
            needed.append((step, trigger, action))
    return needed


def escalation_gaps(due, received, logged):
    """Compare the steps needed with the steps logged. `logged` maps step number to time logged."""
    gaps = []
    grace = timedelta(minutes=ESCALATION_GRACE_MIN)
    for step, trigger, action in steps_required(due, received):
        mins = LADDER[step - 1][0]
        when = logged.get(step)
        if when is None:
            gaps.append(f"step {step} at {mins} min not logged ({action.lower()})")
        elif when > trigger + grace:
            late = int((when - trigger).total_seconds() // 60)
            gaps.append(f"step {step} at {mins} min logged {late} min late")
    return gaps


def minutes_late(due, received):
    if received is None:
        return None
    return int((received - due).total_seconds() // 60)


# ---------------------------------------------------------------------------
# The journey exceptions
# ---------------------------------------------------------------------------

def run_checks(ctx):
    """Return (decisions, exceptions). Decisions cover every request; exceptions are what went wrong."""
    decisions, exceptions = [], []
    for t in ctx["trips"]:
        verdict, reasons = decide(t, ctx)
        decisions.append((t["trip_id"], verdict, "; ".join(reasons)))
        travelled = t["status"] == "Completed"
        if travelled and verdict == "NO-GO":
            exceptions.append((t["trip_id"], "went_ahead_on_no_go", "Travelled on a no-go: " + "; ".join(reasons)))
        gaps = duty_of_care_gaps(t)
        if travelled and gaps:
            exceptions.append((t["trip_id"], "partner_duty_of_care_incomplete",
                               "Partner visit went ahead with " + "; ".join(gaps)))

    logged = {}
    for e in ctx["escalations"]:
        logged.setdefault((e["trip_id"], e["checkpoint"]), {})[e["step"]] = e["logged_at"]
    problems = {}
    for c in ctx["checkins"]:
        gaps = escalation_gaps(c["due"], c["received"], logged.get((c["trip_id"], c["checkpoint"]), {}))
        if gaps:
            late = minutes_late(c["due"], c["received"])
            when = f"{late} min late" if late is not None else "never received"
            problems.setdefault(c["trip_id"], []).append(f"{c['checkpoint']} check-in {when}: " + "; ".join(gaps))
    for trip_id, items in problems.items():
        exceptions.append((trip_id, "checkin_not_escalated", " | ".join(items)))
    return decisions, sorted(exceptions)


def main():
    ctx = load()
    decisions, exceptions = run_checks(ctx)
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / "trip_decisions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trip_id", "decision", "reasons"])
        w.writerows(decisions)
    with open(RESULTS / "journey_exceptions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trip_id", "check", "reason"])
        w.writerows(exceptions)
    no_go = sum(d[1] == "NO-GO" for d in decisions)
    print(f"{len(decisions)} trip requests: {len(decisions) - no_go} go, {no_go} no-go")
    print(f"{len(exceptions)} journey exceptions written to results/journey_exceptions.csv")
    for e in exceptions:
        print("  ", e[0], e[1], "-", e[2])


if __name__ == "__main__":
    main()
