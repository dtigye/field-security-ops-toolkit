"""Phase 1 tests: the dataset, the governance checks and the Excel register."""

import csv
from datetime import date

import pytest
from openpyxl import load_workbook

from src import checks, generate, register


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Generate the data and the workbook once for all tests."""
    generate.main()
    out = tmp_path_factory.mktemp("reg") / "register.xlsx"
    register.OUT = out
    register.main()
    return out


def read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --- The data --------------------------------------------------------------

def test_dataset_is_reproducible(built):
    first = (generate.DATA / "risks.csv").read_text(encoding="utf-8")
    generate.main()
    assert (generate.DATA / "risks.csv").read_text(encoding="utf-8") == first


def test_risk_data_is_valid(built):
    risks = read_csv(generate.DATA / "risks.csv")
    assert len(risks) == 25
    assert len({r["risk_id"] for r in risks}) == 25
    for r in risks:
        assert r["type"] in ("Threat", "Hazard")
        assert r["response"] in ("Control", "Avoid", "Transfer", "Accept")
        for k in ("present", "projected", "residual"):
            assert 1 <= int(r[f"{k}_likelihood"]) <= 5
            assert 1 <= int(r[f"{k}_impact"]) <= 5
        date.fromisoformat(r["review_due"])


def test_staff_and_routes(built):
    staff = read_csv(generate.DATA / "staff.csv")
    routes = read_csv(generate.DATA / "routes.csv")
    assert len(staff) == sum(n for _, n in generate.ROLES)
    assert {s["office_id"] for s in staff} == {o[0] for o in generate.OFFICES}
    assert {r["route_rating"] for r in routes} == {"Green", "Amber", "Red"}
    drivers = [s for s in staff if s["role"] == "Driver"]
    assert sum(s["driver_vetted"] == "No" for s in drivers) == 1


# --- The governance checks -------------------------------------------------

def test_checks_find_exactly_the_planted_exceptions(built):
    found = {(rid, chk) for rid, chk, _ in checks.run_checks(checks.load_risks())}
    expected = {(r["risk_id"], r["check"]) for r in read_csv(generate.DATA / "answer_key_phase1.csv")}
    assert found == expected


def make(**over):
    row = {"owner": "Security Lead", "review_due": "2027-01-01", "signed_off_by": "",
           "prevention": "x", "mitigation": "y", "present_score": 12, "residual_score": 6}
    row.update(over)
    return row


@pytest.mark.parametrize("check, row, fails", [
    (checks.no_owner, make(owner=""), True),
    (checks.no_owner, make(), False),
    (checks.review_overdue, make(review_due="2026-11-29"), True),
    (checks.review_overdue, make(review_due="2026-11-30"), False),  # due on the as-of date is not late
    (checks.needs_signoff, make(residual_score=15), True),
    (checks.needs_signoff, make(residual_score=15, signed_off_by="Country Director"), False),
    (checks.needs_signoff, make(residual_score=14), False),
    (checks.residual_above_present, make(present_score=8, residual_score=10), True),
    (checks.residual_above_present, make(present_score=8, residual_score=8), False),
    (checks.no_prevention, make(prevention=" "), True),
    (checks.no_mitigation, make(mitigation=""), True),
])
def test_each_check(check, row, fails):
    assert (check(row) is not None) == fails


@pytest.mark.parametrize("score, name", [(1, "Low"), (4, "Low"), (5, "Medium"), (9, "Medium"),
                                         (10, "High"), (15, "Very high"), (20, "Unacceptable"), (25, "Unacceptable")])
def test_bands(score, name):
    assert checks.band(score) == name


# --- The Excel register ----------------------------------------------------

def test_workbook_structure(built):
    wb = load_workbook(built)
    assert wb.sheetnames == ["Read me", "Scales", "Risk attitude", "Register", "Heat map"]
    assert {"AsOf", "Threshold"} <= set(wb.defined_names.keys())
    ws = wb["Register"]
    assert ws.max_row == 26  # header + 25 risks
    assert ws["H2"].value == "=F2*G2"
    checks_formula = ws["X2"].value
    for needle in ("AsOf", "Threshold", "No owner", "Needs sign-off", "Residual above present"):
        assert needle in checks_formula


def test_golden_rules_are_ten_or_fewer():
    assert 1 <= len(register.GOLDEN_RULES) <= 10
