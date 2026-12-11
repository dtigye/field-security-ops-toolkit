"""Phase 2 tests: the journey data, each go/no-go rule, partner duty of care and the check-in ladder."""

import csv
from datetime import datetime, timedelta

import pytest

from src import generate, rules


@pytest.fixture(scope="module")
def ctx():
    """Generate the data once and load it the way the rules do."""
    generate.main()
    return rules.load()


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dt(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def trip(**changes):
    """A clean trip on a green route that passes every rule. Tests change one thing at a time."""
    t = {
        "trip_id": "T1", "trip_type": "Field visit", "route_id": "R01",
        "depart": dt("2026-03-03 07:00"), "planned_arrival": dt("2026-03-03 12:00"),
        "comms_check": "Pass", "driver_id": "D1", "red_route_approved_by": "",
        "partner_briefed": "", "partner_security_confirmed": "", "partner_contact": "",
        "cedarline_contact": "", "status": "Completed",
    }
    t.update(changes)
    return t


@pytest.fixture
def small():
    """A tiny hand-made context: two routes, three people, two alerts."""
    return {
        "routes": {"R01": {"route_id": "R01", "region": "Gulf Coast", "route_rating": "Green"},
                   "R05": {"route_id": "R05", "region": "Central Savanna", "route_rating": "Red"},
                   "R15": {"route_id": "R15", "region": "Sahel", "route_rating": "Red"}},
        "staff": {"D1": {"role": "Driver", "driver_vetted": "Yes"},
                  "D2": {"role": "Driver", "driver_vetted": "No"},
                  "AD": {"role": "Area Director", "driver_vetted": ""},
                  "PO": {"role": "Programme Officer", "driver_vetted": ""}},
        "alerts": [
            {"alert_id": "A1", "when": dt("2026-03-02 16:00"), "region": "Gulf Coast",
             "route_id": "R01", "kind": "Incident on route"},
            {"alert_id": "A2", "when": dt("2026-03-10 00:00"), "region": "Gulf Coast",
             "route_id": "", "kind": "Curfew"},
        ],
    }


# --- The data --------------------------------------------------------------

def test_journey_data_is_reproducible(ctx):
    first = (generate.DATA / "trips.csv").read_text(encoding="utf-8")
    generate.main()
    assert (generate.DATA / "trips.csv").read_text(encoding="utf-8") == first


def test_trip_data_is_valid(ctx):
    trips = ctx["trips"]
    assert len(trips) == generate.TRIP_COUNT
    assert len({t["trip_id"] for t in trips}) == len(trips)
    for t in trips:
        assert t["route_id"] in ctx["routes"]
        assert ctx["staff"][t["driver_id"]]["role"] == "Driver"
        assert t["planned_arrival"] > t["depart"]
        assert t["trip_type"] in ("Field visit", "Partner visit")
        assert t["status"] in ("Completed", "Cancelled", "Not travelled")
        assert generate.TRIP_START <= t["depart"].date() <= generate.AS_OF


def test_checkins_only_for_trips_that_went_ahead(ctx):
    went = {t["trip_id"] for t in ctx["trips"] if t["status"] == "Completed"}
    assert {c["trip_id"] for c in ctx["checkins"]} == went


# --- Each go/no-go rule on its own -----------------------------------------

def test_clean_trip_is_go(small):
    assert rules.decide(trip(depart=dt("2026-03-05 07:00"), planned_arrival=dt("2026-03-05 12:00")), small) == ("GO", [])


def test_red_route_needs_senior_approval(small):
    assert rules.red_route(trip(route_id="R05"), small)
    assert rules.red_route(trip(route_id="R05", red_route_approved_by="PO"), small)  # wrong role
    assert rules.red_route(trip(route_id="R05", red_route_approved_by="AD"), small) is None


@pytest.mark.parametrize("depart, arrive, fails", [
    ("2026-03-05 06:30", "2026-03-05 11:30", False),   # first light
    ("2026-03-05 06:00", "2026-03-05 11:00", True),    # before first light
    ("2026-03-05 13:00", "2026-03-05 18:00", False),   # arrives exactly at the limit
    ("2026-03-05 14:00", "2026-03-05 19:00", True),    # arrives after dark
    ("2026-03-05 16:00", "2026-03-06 03:00", True),    # overnight
])
def test_travel_in_dark(small, depart, arrive, fails):
    result = rules.travel_in_dark(trip(depart=dt(depart), planned_arrival=dt(arrive)), small)
    assert bool(result) is fails


def test_no_comms(small):
    assert rules.no_comms(trip(comms_check="Fail"), small)
    assert rules.no_comms(trip(), small) is None


def test_driver_must_be_vetted(small):
    assert rules.driver_not_vetted(trip(driver_id="D2"), small)
    assert rules.driver_not_vetted(trip(driver_id="PO"), small)   # not a driver at all
    assert rules.driver_not_vetted(trip(driver_id="XX"), small)   # not on the staff list
    assert rules.driver_not_vetted(trip(), small) is None


@pytest.mark.parametrize("depart, fails", [
    ("2026-03-03 07:00", True),    # 15 hours after the incident
    ("2026-03-04 16:00", True),    # exactly 48 hours: still counts
    ("2026-03-04 16:01", False),   # just over 48 hours: clear
    ("2026-03-02 15:00", False),   # before the incident happened
])
def test_recent_incident_window(small, depart, fails):
    assert bool(rules.recent_incident(trip(depart=dt(depart)), small)) is fails


def test_election_or_curfew_in_region(small):
    assert rules.election_or_curfew(trip(depart=dt("2026-03-10 07:00")), small)
    assert rules.election_or_curfew(trip(depart=dt("2026-03-11 07:00")), small) is None
    # a curfew in another region does not stop this trip
    assert rules.election_or_curfew(trip(route_id="R05", depart=dt("2026-03-10 07:00")), small) is None


def test_avoid_route(small):
    assert rules.avoid_route(trip(route_id="R15"), small)
    assert rules.avoid_route(trip(), small) is None


def test_every_rule_refuses_at_least_one_request(ctx):
    refused = [t for t in ctx["trips"] if t["decision"] == "Refused"]
    for rule in rules.GO_NO_GO:
        assert any(rule(t, ctx) for t in refused), rule.__name__


def test_refused_requests_are_all_no_go(ctx):
    for t in ctx["trips"]:
        if t["decision"] == "Refused":
            assert rules.decide(t, ctx)[0] == "NO-GO", t["trip_id"]


# --- Partner duty of care --------------------------------------------------

def test_duty_of_care():
    full = dict(trip_type="Partner visit", partner_briefed="Yes", partner_security_confirmed="Yes",
                partner_contact="A. Partner", cedarline_contact="ST001")
    assert rules.duty_of_care_gaps(trip(**full)) == []
    assert rules.duty_of_care_gaps(trip(**{**full, "partner_contact": ""})) == ["no named contact at the partner"]
    assert len(rules.duty_of_care_gaps(trip(**{**full, "partner_briefed": "No", "cedarline_contact": ""}))) == 2
    assert rules.duty_of_care_gaps(trip()) == []  # field visits have no partner


# --- The missed check-in ladder --------------------------------------------

DUE = dt("2026-03-05 12:00")


@pytest.mark.parametrize("late, steps", [
    (10, []), (15, []), (16, [1]), (30, [1]), (31, [1, 2]), (60, [1, 2]), (61, [1, 2, 3]), (None, [1, 2, 3]),
])
def test_steps_required(late, steps):
    received = None if late is None else DUE + timedelta(minutes=late)
    assert [s for s, _, _ in rules.steps_required(DUE, received)] == steps


def test_escalation_on_time_has_no_gaps():
    received = dt("2026-03-05 12:40")
    logged = {1: dt("2026-03-05 12:15"), 2: dt("2026-03-05 12:34")}  # step 2 within the 5-minute grace
    assert rules.escalation_gaps(DUE, received, logged) == []


def test_escalation_missing_and_late_steps():
    received = dt("2026-03-05 13:10")
    logged = {1: dt("2026-03-05 12:15"), 2: dt("2026-03-05 12:40")}
    gaps = rules.escalation_gaps(DUE, received, logged)
    assert gaps[0].startswith("step 2 at 30 min logged 10 min late")
    assert gaps[1].startswith("step 3 at 60 min not logged")


# --- The journey exceptions ------------------------------------------------

def test_rules_find_exactly_the_planted_exceptions(ctx):
    _, exceptions = rules.run_checks(ctx)
    found = sorted((tid, chk) for tid, chk, _ in exceptions)
    key = sorted((r["trip_id"], r["check"]) for r in read_csv(generate.DATA / "answer_key_phase2.csv"))
    assert found == key
    assert len(found) == len(set(found))  # each found exactly once


def test_every_request_gets_a_decision(ctx):
    decisions, _ = rules.run_checks(ctx)
    assert len(decisions) == len(ctx["trips"])
    assert {d[1] for d in decisions} == {"GO", "NO-GO"}
