"""Build the synthetic dataset for Cedarline Relief (a fictional NGO).

Cedarline is made up, and so are its staff, partners, risks, trips and ratings.
Its cities are fictional look-alikes of real West African places, in five
fictional regions. A fixed seed means the same files come out every time, so
the tests can check exact results.

Phase 1: offices, routes, staff and the security risk register.
Phase 2: trip requests, partner visits, security alerts and the check-in log.

Run:  python -m src.generate
"""

import csv
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

SEED = 2026
AS_OF = date(2026, 11, 30)  # the date the register is reviewed against

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# ---------------------------------------------------------------------------
# Places: a regional office in Akkra and area offices in five fictional regions
# ---------------------------------------------------------------------------
OFFICES = [
    # office_id, name, city, region, type
    ("OF1", "Akkra regional office", "Akkra", "Gulf Coast", "Regional office"),
    ("OF2", "Abuza area office", "Abuza", "Central Savanna", "Area office"),
    ("OF3", "Maidugari field office", "Maidugari", "Lake Chad Basin", "Field office"),
    ("OF4", "Dakkar area office", "Dakkar", "Atlantic Coast", "Area office"),
    ("OF5", "Wagadugu area office", "Wagadugu", "Sahel", "Area office"),
]

# Fictional look-alikes of real West African cities and road corridors, so the
# setting feels familiar. Regions are fictional. Ratings are illustrative only:
# they are not a security assessment and not travel advice.
# route_id, from, to, region, km (approx.), hours (approx.), rating, last assessed
ROUTES = [
    ("R01", "Akkra", "Kumassi", "Gulf Coast", 250, 5.0, "Green", "2026-10-02"),
    ("R02", "Akkra", "Tamalle", "Gulf Coast", 600, 11.0, "Amber", "2026-09-14"),
    ("R03", "Akkra", "Lomme", "Gulf Coast", 200, 4.0, "Green", "2026-10-20"),
    ("R04", "Lomme", "Kotonu", "Gulf Coast", 150, 3.5, "Amber", "2026-08-30"),
    ("R05", "Abuza", "Kadunna", "Central Savanna", 190, 3.0, "Red", "2026-11-03"),
    ("R06", "Abuza", "Joss", "Central Savanna", 300, 5.0, "Amber", "2026-11-10"),
    ("R07", "Abuza", "Lokojja", "Central Savanna", 200, 3.5, "Amber", "2026-10-28"),
    ("R08", "Maidugari", "Damaturra", "Lake Chad Basin", 135, 2.5, "Red", "2026-11-10"),
    ("R09", "Maidugari", "Bamma", "Lake Chad Basin", 70, 1.5, "Red", "2026-11-12"),
    ("R10", "Dakkar", "Thiess", "Atlantic Coast", 70, 1.5, "Green", "2026-10-11"),
    ("R11", "Dakkar", "Saint-Lous", "Atlantic Coast", 265, 4.5, "Green", "2026-07-19"),
    ("R12", "Dakkar", "Ziginchor", "Atlantic Coast", 450, 8.0, "Amber", "2026-10-05"),
    ("R13", "Wagadugu", "Bobo-Diulasso", "Sahel", 360, 5.5, "Amber", "2026-11-01"),
    ("R14", "Wagadugu", "Kayya", "Sahel", 100, 2.0, "Red", "2026-11-10"),
    ("R15", "Wagadugu", "Fada N'Gurma", "Sahel", 220, 4.0, "Red", "2026-11-10"),
]

# ---------------------------------------------------------------------------
# Staff: about 60 people across the three offices
# ---------------------------------------------------------------------------
# Names are combined at random, so no name belongs to a real person on purpose.
FIRST = ["Kwame", "Ama", "Kofi", "Efua", "Yaw", "Abena", "Moussa", "Fatou", "Awa",
         "Ibrahima", "Aminata", "Ousmane", "Salif", "Mariam", "Issa", "Adama",
         "Chidi", "Ngozi", "Tunde", "Halima", "Musa", "Zainab", "Cheikh", "A\u00efssatou"]
LAST = ["Mensah", "Owusu", "Asante", "Boateng", "Diop", "Ndiaye", "Fall", "Sow",
        "Ou\u00e9draogo", "Sawadogo", "Kabor\u00e9", "Traor\u00e9", "Diallo", "Okafor",
        "Bello", "Adeyemi", "Ibrahim", "Eze", "Abubakar", "Kone"]
ROLES = [("Programme Officer", 16), ("Field Monitor", 12), ("Driver", 10),
         ("Finance Officer", 5), ("Logistics Officer", 5), ("Security Focal Point", 4),
         ("Office Manager", 5), ("Area Director", 4), ("Regional Director", 1),
         ("Regional Security Lead", 1)]

# ---------------------------------------------------------------------------
# The security risk register: 25 risks, written by hand so they read like a
# real register. Threats are deliberate; hazards are accidental.
# Columns: id, title, type, region, owner,
#          present L, I, projected L, I, residual L, I,
#          prevention, mitigation, response, last review, next review due
# ---------------------------------------------------------------------------
RISKS = [
    ("SR01", "Kidnap of staff on road journeys in the Central Savanna", "Threat", "Central Savanna", "Regional Security Lead",
     4, 5, 3, 5, 3, 5, "Daylight travel only; route rating before each trip; low-profile vehicles",
     "Check-in ladder; crisis plan; kidnap response provider on call", "Control", "2026-11-10", "2026-12-10"),
    ("SR02", "Road crash on long-distance routes", "Hazard", "All", "Logistics Officer",
     4, 4, 3, 4, 2, 4, "Vetted drivers; speed limits; vehicle checks before each trip",
     "First-aid kits; trauma kits in vehicles; nearest hospital listed in each trip plan", "Control", "2026-10-15", "2027-01-15"),
    ("SR03", "Armed robbery at an illegal roadblock", "Threat", "Central Savanna", "Area Director",
     3, 4, 3, 3, 2, 3, "Avoid travel near dusk; carry little cash; unbranded vehicles",
     "Staff briefed to comply and not resist; incident reporting within one hour", "Control", "2026-11-10", "2026-12-10"),
    ("SR04", "Protest or unrest near the Akkra regional office", "Threat", "Gulf Coast", "Office Manager",
     3, 3, 2, 3, 2, 3, "Monitor local news and contacts; agreed triggers for early release",
     "Lockdown procedure; safe room; work-from-home plan", "Control", "2026-10-01", "2027-01-01"),
    ("SR05", "Election-period unrest affecting movement", "Threat", "All", "Regional Security Lead",
     3, 4, 2, 4, 2, 4, "Calendar of polling and rally dates; movement limits on those days",
     "Remote-work triggers; stock of fuel, water and cash at each office", "Control", "2026-11-01", "2026-12-15"),
    ("SR06", "Rainy-season flooding cuts roads around Maidugari", "Hazard", "Lake Chad Basin", "Logistics Officer",
     4, 3, 3, 3, 2, 3, "Seasonal travel calendar; alternative routes mapped",
     "Hibernation kit at the Maidugari office; satellite phone", "Control", "2026-09-20", "2026-12-20"),
    ("SR07", "Theft or seizure of a laptop or phone holding staff data", "Threat", "All", "Regional Security Lead",
     3, 4, 2, 3, 2, 3, "Travel devices carry only what the trip needs; full-disk encryption",
     "Remote lock and wipe; password change; data protection report", "Control", "2026-10-25", "2027-01-25"),
    ("SR08", "False information about Cedarline spread on social media", "Threat", "All", "Communications Lead",
     3, 3, 2, 3, 2, 3, "Clear public information about programmes; staff social media guidance",
     "One official response line; monitoring with the communications team", "Control", "2026-10-30", "2027-01-30"),
    ("SR09", "Medical emergency at a remote site far from a hospital", "Hazard", "Sahel", "Area Director",
     3, 4, 3, 3, 3, 3, "Pre-trip health check; staff trained in first aid",
     "Nearest suitable facility listed per site; medical assistance provider", "Control", "2026-10-12", "2027-01-12"),
    ("SR10", "Fire at an office", "Hazard", "All", "Office Manager",
     2, 4, 1, 4, 1, 3, "Electrical checks; no open flames; fire extinguishers serviced",
     "Evacuation drills twice a year; assembly points; backups held off site", "Control", "2026-08-30", "2026-11-30"),
    ("SR11", "Burglary at the Dakkar area office", "Threat", "Atlantic Coast", "Office Manager",
     3, 2, 2, 2, 2, 2, "Guards at night; lighting; lockable store",
     "Insurance; asset register", "Transfer", "2026-09-05", "2026-12-05"),
    ("SR12", "Partner staff harmed during a joint field visit", "Threat", "Lake Chad Basin", "Regional Security Lead",
     3, 4, 2, 4, 2, 4, "Joint trip plans; partner briefed; one named contact each side",
     "Shared incident procedure written into partner agreements", "Control", "2026-11-05", "2026-12-05"),
    ("SR13", "Abuse or exploitation of programme participants", "Threat", "All", "Safeguarding Lead",
     2, 5, 1, 5, 1, 5, "Safeguarding code of conduct; vetting of staff and partner staff",
     "Confidential reporting line; referral to the safeguarding lead within 24 hours", "Control", "2026-10-18", "2027-01-18"),
    ("SR14", "Mobile network shutdown during a security incident", "Hazard", "Sahel", "Regional Security Lead",
     3, 4, 2, 3, 2, 3, "Two phone networks per traveller; satellite phone on red routes",
     "Missed check-in procedure; last-known-location log", "Control", "2026-11-10", "2026-12-10"),
    ("SR15", "Fraud by a security guard contractor", "Threat", "Gulf Coast", "Finance Officer",
     2, 3, 2, 2, 1, 2, "Contract with service levels; monthly attendance checks",
     "Right to audit; replacement clause", "Control", "2026-09-15", "2026-12-15"),
    ("SR16", "Cholera outbreak in a programme area", "Hazard", "Lake Chad Basin", "Office Manager",
     2, 4, 2, 3, 2, 3, "Water treatment kits; hygiene briefings",
     "Pause field visits on outbreak alert; medical provider guidance", "Control", "2026-08-20", "2026-11-20"),
    ("SR17", "Carjacking of a programme vehicle", "Threat", "Central Savanna", "Logistics Officer",
     2, 4, 2, 3, 2, 3, "Vary routes and times; doors locked while moving",
     "Vehicle tracking; staff briefed not to resist", "Control", "2026-10-07", "2027-01-07"),
    ("SR18", "Road travel in the eastern Sahel during armed clashes", "Threat", "Sahel", "Area Director",
     5, 5, 5, 5, 5, 5, "No staff road travel east of Wagadugu while clashes continue",
     "Partner-led delivery with remote monitoring", "Avoid", "2026-11-10", "2026-12-10"),
    ("SR19", "Staff burnout after a serious incident", "Hazard", "All", "HR Lead",
     3, 3, 2, 3, 2, 2, "Leave policy; manageable field rotations",
     "Psychosocial support after incidents; employee assistance line", "Control", "2026-10-22", "2027-01-22"),
    ("SR20", "Unvetted driver hired at short notice", "Hazard", "All", "Logistics Officer",
     3, 4, 2, 4, 1, 4, "Only drivers on the vetted list; emergency vetting route",
     "Trip refused if no vetted driver is free", "Control", "2026-11-02", "2027-02-02"),
    ("SR21", "Detention at a checkpoint or border over travel documents", "Threat", "All", "Area Director",
     2, 4, 2, 3, 2, 3, "Travel letters and IDs carried; authorities informed of visits",
     "Legal contact list; liaison with local leaders", "Control", "2026-10-28", "2027-01-28"),
    ("SR22", "Power outage disables CCTV and alarms at night", "Hazard", "Central Savanna", "Office Manager",
     4, 2, 3, 2, 2, 2, "Inverter and batteries; monthly test",
     "Guards' patrol log; alarm company response", "Control", "2026-09-28", "2026-12-28"),
    ("SR23", "Phishing email gives access to staff accounts", "Threat", "All", "IT Lead",
     4, 3, 3, 3, 2, 3, "Awareness training; email filtering; multi-factor sign-in",
     "Account lock-out procedure; incident response with IT", "Control", "2026-10-09", "2027-01-09"),
    ("SR24", "Snake or animal bite at a rural site", "Hazard", "Atlantic Coast", "Office Manager",
     2, 3, 2, 2, 2, 2, "Boots and torches; briefings on site hazards",
     "First aid; nearest antivenom location listed", "Accept", "2026-08-15", "2026-11-15"),
    ("SR25", "Hostility from a community that feels excluded from a programme", "Threat", "All", "Programme Manager",
     3, 3, 2, 3, 2, 3, "Community meetings before programme start; fair, explained selection",
     "Pause visits and meet community leaders if hostility rises", "Control", "2026-11-04", "2027-02-04"),
]

# ---------------------------------------------------------------------------
# Planted exceptions: deliberate mistakes the governance checks must find.
# Each is recorded in the answer key so the tests can prove the checks work.
# ---------------------------------------------------------------------------
# Thresholds from the risk attitude sheet
SIGNOFF_THRESHOLD = 15  # residual score at or above this needs leadership sign-off

# ---------------------------------------------------------------------------
# Journey rules (Phase 2). These follow the golden rules on the risk attitude
# sheet; src/rules.py applies them to every trip request.
# ---------------------------------------------------------------------------
DAY_START = time(6, 30)    # no departure before this (golden rule 1: no travel after dark)
DAY_END = time(18, 0)      # planned arrival no later than this
INCIDENT_WINDOW_HOURS = 48  # an incident on the route this recently means no-go
APPROVER_ROLES = ("Area Director", "Regional Director")  # who may approve red-route travel
AVOID_ROUTES = {"R15": "SR18"}  # routes where the register's response is Avoid
# The missed check-in ladder: minutes after a check-in was due, and what happens
LADDER = [
    (15, "Call every number for the traveller and driver"),
    (30, "Alert the Regional Security Lead quietly"),
    (60, "Declare an incident and activate the crisis plan"),
]
ESCALATION_GRACE_MIN = 5  # a step logged within 5 minutes of its trigger is on time


def build_risks():
    rows = []
    for r in RISKS:
        (rid, title, rtype, region, owner, pl, pi, jl, ji, rl, ri,
         prevention, mitigation, response, last_review, review_due) = r
        rows.append({
            "risk_id": rid, "title": title, "type": rtype, "region": region, "owner": owner,
            "present_likelihood": pl, "present_impact": pi,
            "projected_likelihood": jl, "projected_impact": ji,
            "residual_likelihood": rl, "residual_impact": ri,
            "prevention": prevention, "mitigation": mitigation, "response": response,
            "last_review": last_review, "review_due": review_due,
            "signed_off_by": "", "signed_off_date": "",
        })
    by_id = {r["risk_id"]: r for r in rows}

    # SR18 is handled by avoidance; leadership has signed it off.
    by_id["SR18"]["signed_off_by"] = "Regional Director"
    by_id["SR18"]["signed_off_date"] = "2026-11-12"

    answer_key = []

    # 1. A risk with no owner
    by_id["SR11"]["owner"] = ""
    answer_key.append(("SR11", "no_owner"))

    # 2. Reviews overdue at the as-of date (review_due before 30 Nov 2026)
    #    SR16 (due 20 Nov) and SR24 (due 15 Nov) are already in the data as written.
    answer_key.append(("SR16", "review_overdue"))
    answer_key.append(("SR24", "review_overdue"))

    # 3. Residual risk at or above the threshold with no sign-off
    by_id["SR01"]["residual_likelihood"] = 3
    by_id["SR01"]["residual_impact"] = 5  # 15, needs sign-off, none recorded
    answer_key.append(("SR01", "needs_signoff"))

    # 4. Residual risk higher than present risk (controls cannot raise risk)
    by_id["SR22"]["residual_likelihood"] = 5
    by_id["SR22"]["residual_impact"] = 2  # 10 vs present 8
    answer_key.append(("SR22", "residual_above_present"))

    # 5. A threat with no mitigation recorded
    by_id["SR17"]["mitigation"] = ""
    answer_key.append(("SR17", "no_mitigation"))

    return rows, sorted(answer_key)


def build_staff(rng):
    people = []
    n = 0
    offices = ["OF1", "OF2", "OF3", "OF4", "OF5"]
    area_offices = ["OF2", "OF4", "OF5", "OF1"]  # one Area Director each (Gulf Coast from Akkra)
    for role, count in ROLES:
        for i in range(count):
            n += 1
            if role in ("Regional Director", "Regional Security Lead"):
                office = "OF1"
            elif role == "Area Director":
                office = area_offices[i]
            else:
                office = offices[i % 5]
            is_driver = role == "Driver"
            # the third driver is deliberately not vetted (used in Phase 2)
            vetted = ("No" if i == 2 else "Yes") if is_driver else ""
            trained = AS_OF - timedelta(days=rng.randint(20, 500))
            people.append({
                "staff_id": f"ST{n:03d}",
                "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                "role": role,
                "office_id": office,
                "driver_vetted": vetted,
                "security_training_date": trained.isoformat(),
            })
    return people


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


# ===========================================================================
# Phase 2: journey management
# ===========================================================================
TRIP_START = date(2025, 12, 1)  # twelve months of trips, up to AS_OF
TRIP_COUNT = 300
REGION_OFFICE = {"Gulf Coast": "OF1", "Central Savanna": "OF2", "Lake Chad Basin": "OF3",
                 "Atlantic Coast": "OF4", "Sahel": "OF5"}

# Local partners. The names are invented.
PARTNERS = [
    ("PT01", "Tidewell Community Water", "Gulf Coast"),
    ("PT02", "Amberleaf Health", "Central Savanna"),
    ("PT03", "Lakeline Health Collective", "Lake Chad Basin"),
    ("PT04", "Sorrel Clinics Network", "Atlantic Coast"),
    ("PT05", "Shea Grove Water Trust", "Sahel"),
]

ROUTE_INCIDENT_NOTES = [
    "Armed robbery reported at an illegal roadblock",
    "Clash between armed groups reported near the road",
    "Carjacking of a private vehicle reported",
    "Road blocked by a protest",
    "Bridge damaged by flooding",
]

# Regional days with movement limits: (date, region, kind)
REGIONAL_ALERTS = [
    ("2026-02-12", "Central Savanna", "Election day"),
    ("2026-02-13", "Central Savanna", "Curfew"),
    ("2026-04-22", "Sahel", "Curfew"),
    ("2026-04-23", "Sahel", "Curfew"),
    ("2026-05-28", "Gulf Coast", "Election day"),
    ("2026-07-09", "Lake Chad Basin", "Curfew"),
    ("2026-07-10", "Lake Chad Basin", "Curfew"),
    ("2026-08-18", "Atlantic Coast", "Election day"),
    ("2026-09-03", "Sahel", "Curfew"),
    ("2026-10-12", "Central Savanna", "Curfew"),
    ("2026-11-05", "Lake Chad Basin", "Election day"),
]

FMT = "%Y-%m-%d %H:%M"


def fmt(dt):
    return dt.strftime(FMT) if dt else ""


def weekdays(start, end):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def build_alerts(rng):
    """Security alerts the focal points log: incidents on routes, election days and curfews."""
    alerts = []
    days = weekdays(TRIP_START, AS_OF)
    # Incidents reported on routes, mostly on amber and red routes
    routes = [r for r in ROUTES]
    weights = [{"Green": 1, "Amber": 3, "Red": 5}[r[6]] for r in routes]
    for _ in range(24):
        r = rng.choices(routes, weights)[0]
        when = datetime.combine(rng.choice(days), time(rng.randint(6, 20), rng.choice([0, 15, 30, 45])))
        alerts.append({"when": when, "region": r[3], "route_id": r[0],
                       "kind": "Incident on route", "note": rng.choice(ROUTE_INCIDENT_NOTES)})
    for d, region, kind in REGIONAL_ALERTS:
        note = ("Polling day: movement limited" if kind == "Election day"
                else "Curfew declared by local authorities")
        alerts.append({"when": datetime.combine(date.fromisoformat(d), time(0, 0)), "region": region,
                       "route_id": "", "kind": kind, "note": note})
    alerts.sort(key=lambda a: (a["when"], a["region"]))
    for i, a in enumerate(alerts, 1):
        a["alert_id"] = f"AL{i:03d}"
    return alerts


def blocked(route, depart, alerts):
    """True if an alert would stop this trip (used to keep the clean trips clean)."""
    for a in alerts:
        if a["kind"] == "Incident on route":
            if a["route_id"] == route[0] and depart - timedelta(hours=INCIDENT_WINDOW_HOURS) <= a["when"] < depart:
                return True
        elif a["region"] == route[3] and a["when"].date() == depart.date():
            return True
    return False


def build_trips(rng, staff, alerts):
    """About 300 trip requests, mostly clean, some refused, and a few planted exceptions."""
    route_by_id = {r[0]: r for r in ROUTES}
    by_office = {}
    for s in staff:
        by_office.setdefault(s["office_id"], []).append(s)
    def pick(office, roles):
        return rng.choice([s for s in by_office[office] if s["role"] in roles])
    travellers_roles = ("Programme Officer", "Field Monitor", "Logistics Officer", "Finance Officer")
    days = weekdays(TRIP_START, AS_OF)
    partner_by_region = {p[2]: p for p in PARTNERS}
    area_director = {s["office_id"]: s["staff_id"] for s in staff if s["role"] == "Area Director"}
    regional_director = next(s["staff_id"] for s in staff if s["role"] == "Regional Director")
    focal_point = {s["office_id"]: s["staff_id"] for s in staff if s["role"] == "Security Focal Point"}

    def approver(office):
        # The Maidugari field office has no Area Director; the Regional Director approves.
        return area_director.get(office, regional_director)

    def decider(office):
        return focal_point.get(office, area_director.get(office, regional_director))

    def new_trip(route, depart, partner_visit=None, tag=""):
        office = REGION_OFFICE[route[3]]
        hours = route[5]
        drivers = [s for s in by_office[office] if s["role"] == "Driver" and s["driver_vetted"] == "Yes"]
        if partner_visit is None:
            partner_visit = rng.random() < 0.25
        t = {
            "_tag": tag,
            "request_date": (depart.date() - timedelta(days=rng.randint(1, 6))).isoformat(),
            "trip_type": "Partner visit" if partner_visit else "Field visit",
            "office_id": office,
            "route_id": route[0],
            "lead_traveller": pick(office, travellers_roles)["staff_id"],
            "travellers": rng.randint(1, 4),
            "driver_id": rng.choice(drivers)["staff_id"],
            "depart": depart,
            "planned_arrival": depart + timedelta(hours=hours),
            "comms_check": "Pass",
            "red_route_approved_by": approver(office) if route[6] == "Red" else "",
            "partner_id": "", "partner_briefed": "", "partner_security_confirmed": "",
            "partner_contact": "", "cedarline_contact": "",
            "decision": "Approved",
            "decided_by": decider(office),
            "status": "Completed",
        }
        if partner_visit:
            p = partner_by_region[route[3]]
            t.update({"partner_id": p[0], "partner_briefed": "Yes", "partner_security_confirmed": "Yes",
                      "partner_contact": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                      "cedarline_contact": t["lead_traveller"]})
        return t

    def clean_depart(route):
        """A weekday departure in daylight, arriving before dark, with no alert in the way."""
        hours = route[5]
        latest = datetime.combine(TRIP_START, DAY_END) - timedelta(hours=hours)
        latest_min = min(latest.hour * 60 + latest.minute, 10 * 60)
        first_min = DAY_START.hour * 60 + DAY_START.minute
        while True:
            m = rng.randrange(first_min, latest_min + 1, 15)
            depart = datetime.combine(rng.choice(days), time(m // 60, m % 60))
            if not blocked(route, depart, alerts):
                return depart

    usable = [r for r in ROUTES if r[0] not in AVOID_ROUTES]
    weights = [{"Green": 4, "Amber": 3, "Red": 2}[r[6]] for r in usable]
    trips = []

    # --- Requests the focal points correctly refused (one trigger each) -----
    refused = []
    for _ in range(5):  # red route, no approval
        r = rng.choice([x for x in usable if x[6] == "Red"])
        t = new_trip(r, clean_depart(r)); t["red_route_approved_by"] = ""; refused.append(t)
    for i in range(5):  # would travel in the dark
        r = rng.choice([x for x in usable if x[5] >= 4])
        d = clean_depart(r)
        if i % 2:
            d = d.replace(hour=5, minute=30)  # leaves before dawn
        else:
            d = datetime.combine(d.date(), time(15, 0))  # arrives after dark
        while blocked(r, d, alerts):
            d += timedelta(days=7)
        t = new_trip(r, d); refused.append(t)
    for _ in range(3):  # communications check failed
        r = rng.choices(usable, weights)[0]
        t = new_trip(r, clean_depart(r)); t["comms_check"] = "Fail"; refused.append(t)
    unvetted = next(s["staff_id"] for s in staff if s["role"] == "Driver" and s["driver_vetted"] == "No")
    for _ in range(3):  # only an unvetted driver was free
        r = rng.choice([x for x in usable if x[3] == "Lake Chad Basin"])
        t = new_trip(r, clean_depart(r)); t["driver_id"] = unvetted; refused.append(t)
    route_incidents = [a for a in alerts if a["kind"] == "Incident on route" and a["route_id"] not in AVOID_ROUTES]
    for a in rng.sample(route_incidents, 4):  # incident on the route in the last 48 hours
        r = route_by_id[a["route_id"]]
        d = datetime.combine(a["when"].date() + timedelta(days=1), time(7, 0))
        t = new_trip(r, d); refused.append(t)
    regional = [a for a in alerts if a["kind"] != "Incident on route"]
    for a in rng.sample(regional, 4):  # election day or curfew in the region
        r = rng.choice([x for x in usable if x[3] == a["region"] and x[5] <= 10])
        t = new_trip(r, datetime.combine(a["when"].date(), time(7, 30))); refused.append(t)
    for _ in range(2):  # a route the register says to avoid
        r = route_by_id["R15"]
        t = new_trip(r, clean_depart(r)); t["red_route_approved_by"] = ""; refused.append(t)
    for t in refused:
        t["decision"], t["status"] = "Refused", "Not travelled"
    trips += refused

    # --- Planted exceptions: trips that went ahead on a no-go ----------------
    answer_key = []
    r = route_by_id["R05"]
    t = new_trip(r, clean_depart(r), partner_visit=False, tag="J1")
    t["red_route_approved_by"] = ""  # red route, nobody senior approved
    trips.append(t); answer_key.append(("J1", "went_ahead_on_no_go"))
    r = route_by_id["R12"]
    d = clean_depart(r).replace(hour=11, minute=0)  # 8 hours: arrives 19:00, after dark
    t = new_trip(r, d, partner_visit=False, tag="J2")
    trips.append(t); answer_key.append(("J2", "went_ahead_on_no_go"))
    r = route_by_id["R09"]
    t = new_trip(r, clean_depart(r), partner_visit=False, tag="J3")
    t["driver_id"] = unvetted  # approved and driven by the one unvetted driver
    trips.append(t); answer_key.append(("J3", "went_ahead_on_no_go"))

    # --- Planted exceptions: partner visits without the duty of care in place
    r = route_by_id["R07"]
    t = new_trip(r, clean_depart(r), partner_visit=True, tag="P1")
    t["partner_contact"] = ""  # no named contact on the partner's side
    trips.append(t); answer_key.append(("P1", "partner_duty_of_care_incomplete"))
    r = route_by_id["R11"]
    t = new_trip(r, clean_depart(r), partner_visit=True, tag="P2")
    t["partner_briefed"] = "No"  # partner never briefed on the trip plan
    trips.append(t); answer_key.append(("P2", "partner_duty_of_care_incomplete"))

    # --- Clean trips, approved and (mostly) completed ------------------------
    while len(trips) < TRIP_COUNT:
        r = rng.choices(usable, weights)[0]
        t = new_trip(r, clean_depart(r))
        if rng.random() < 0.05:
            t["status"] = "Cancelled"  # approved, then called off (vehicle fault, partner unavailable)
        trips.append(t)

    # The three check-in exceptions go on clean, completed trips of 4 hours or more
    pool = [t for t in trips if not t["_tag"] and t["status"] == "Completed"
            and t["decision"] == "Approved" and route_by_id[t["route_id"]][5] >= 4]
    for tag, t in zip(["C1", "C2", "C3"], rng.sample(pool, 3)):
        t["_tag"] = tag
        answer_key.append((tag, "checkin_not_escalated"))

    # IDs in date order
    trips.sort(key=lambda t: (t["depart"], t["route_id"]))
    tag_to_id = {}
    for i, t in enumerate(trips, 1):
        t["trip_id"] = f"TR{i:03d}"
        if t["_tag"]:
            tag_to_id[t["_tag"]] = t["trip_id"]
    answer_key = sorted((tag_to_id[tag], chk) for tag, chk in answer_key)
    return trips, answer_key


def build_checkins(rng, trips):
    """Check-ins for every trip that went ahead, and the escalation log for late ones."""
    route_by_id = {r[0]: r for r in ROUTES}
    checkins, escalations = [], []
    done = [t for t in trips if t["status"] == "Completed"]
    clean_late = [t for t in done if not t["_tag"].startswith("C")]
    late_small = set(t["trip_id"] for t in rng.sample(clean_late, 8))   # 16-28 min: step 1
    late_mid = set(t["trip_id"] for t in rng.sample(clean_late, 3)) - late_small  # 32-55 min: steps 1-2
    late_big = [t["trip_id"] for t in clean_late if t["trip_id"] not in late_small | late_mid
                and route_by_id[t["route_id"]][5] >= 4][0]  # 72 min: all three steps

    def log(t, cp, step, logged_at):
        escalations.append({"trip_id": t["trip_id"], "checkpoint": cp, "step": step,
                            "action": LADDER[step - 1][1], "logged_at": fmt(logged_at),
                            "logged_by": t["decided_by"] if step < 3 else t["red_route_approved_by"] or t["decided_by"]})

    for t in done:
        hours = route_by_id[t["route_id"]][5]
        points = [("Departure", t["depart"])]
        if hours >= 4:
            points.append(("Midway", t["depart"] + timedelta(hours=hours / 2)))
        points.append(("Arrival", t["planned_arrival"]))
        for cp, due in points:
            late = rng.randint(-10, 12) if cp != "Departure" else rng.randint(-5, 10)
            steps = []
            if cp == "Arrival":
                if t["trip_id"] in late_small:
                    late, steps = rng.randint(16, 28), [(1, rng.randint(15, 19))]
                elif t["trip_id"] in late_mid:
                    late, steps = rng.randint(32, 55), [(1, rng.randint(15, 18)), (2, rng.randint(30, 34))]
                elif t["trip_id"] == late_big:
                    late, steps = 72, [(1, 15), (2, 31), (3, 61)]
                elif t["_tag"] == "C1":
                    late, steps = 35, [(2, 31)]            # no call at 15 minutes
                elif t["_tag"] == "C3":
                    late, steps = 75, [(1, 16), (2, 30)]   # never declared an incident
            if cp == "Midway" and t["_tag"] == "C2":
                late, steps = 48, [(1, 16), (2, 44)]       # alert to the security lead 14 minutes late
            received = due + timedelta(minutes=late)
            checkins.append({"trip_id": t["trip_id"], "checkpoint": cp, "due": fmt(due), "received": fmt(received)})
            for step, after in steps:
                log(t, cp, step, due + timedelta(minutes=after))
    return checkins, escalations


def trip_rows(trips):
    out = []
    for t in trips:
        row = {k: v for k, v in t.items() if not k.startswith("_")}
        row["depart"], row["planned_arrival"] = fmt(t["depart"]), fmt(t["planned_arrival"])
        out.append(row)
    return out


TRIP_FIELDS = ["trip_id", "request_date", "trip_type", "office_id", "route_id", "lead_traveller",
               "travellers", "driver_id", "depart", "planned_arrival", "comms_check",
               "red_route_approved_by", "partner_id", "partner_briefed", "partner_security_confirmed",
               "partner_contact", "cedarline_contact", "decision", "decided_by", "status"]


def build_phase2(staff):
    rng = random.Random(SEED + 2)  # its own stream, so Phase 1 data never changes
    alerts = build_alerts(rng)
    trips, answer_key = build_trips(rng, staff, alerts)
    checkins, escalations = build_checkins(rng, trips)
    write_csv(DATA / "partners.csv", [dict(zip(["partner_id", "name", "region"], p)) for p in PARTNERS])
    write_csv(DATA / "security_alerts.csv",
              [{"alert_id": a["alert_id"], "when": fmt(a["when"]), "region": a["region"],
                "route_id": a["route_id"], "kind": a["kind"], "note": a["note"]} for a in alerts])
    write_csv(DATA / "trips.csv", trip_rows(trips), TRIP_FIELDS)
    write_csv(DATA / "checkins.csv", checkins)
    write_csv(DATA / "escalations.csv", escalations)
    write_csv(DATA / "answer_key_phase2.csv", [{"trip_id": tid, "check": chk} for tid, chk in answer_key])
    return trips, answer_key


def main():
    rng = random.Random(SEED)
    DATA.mkdir(exist_ok=True)

    write_csv(DATA / "offices.csv",
              [dict(zip(["office_id", "name", "city", "region", "type"], o)) for o in OFFICES])
    write_csv(DATA / "routes.csv",
              [dict(zip(["route_id", "from_city", "to_city", "region", "distance_km",
                         "typical_hours", "route_rating", "last_assessed"], r)) for r in ROUTES])
    staff = build_staff(rng)
    write_csv(DATA / "staff.csv", staff)

    risks, answer_key = build_risks()
    write_csv(DATA / "risks.csv", risks)
    write_csv(DATA / "answer_key_phase1.csv",
              [{"risk_id": rid, "check": chk} for rid, chk in answer_key])
    print(f"Phase 1: {len(risks)} risks, {len(answer_key)} planted exceptions")

    trips, answer_key2 = build_phase2(staff)
    print(f"Phase 2: {len(trips)} trip requests, {len(answer_key2)} planted exceptions")


if __name__ == "__main__":
    main()
