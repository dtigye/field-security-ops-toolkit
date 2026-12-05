# Field Security Operations Toolkit

[![tests](https://github.com/dtigye/field-security-ops-toolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/dtigye/field-security-ops-toolkit/actions/workflows/tests.yml)

> **A learning project on synthetic data.** Cedarline Relief is a fictional NGO. This toolkit is not used by any organisation and is not based on any real organisation's procedures. Its staff, risks and incidents are made up. Its cities are fictional look-alikes of real West African places, set in five fictional regions; route ratings and risk scores are illustrative, **not a security assessment and not travel advice**.

The everyday tools of a field security lead, built as working, tested code: a security risk register, journey management with go/no-go rules, an incident log, and a monthly security report for leadership. It follows published methods: the UN Security Management System's security risk management approach, GISF guidance for NGOs, and the ASIS Certified Protection Professional (CPP) body of knowledge.

Cedarline Relief runs health and water programmes with local partners across five regions of West Africa: a regional office in Akkra (Gulf Coast), area offices in Abuza (Central Savanna), Dakkar (Atlantic Coast) and Wagadugu (Sahel), and a field office in Maidugari (Lake Chad Basin). Its staff travel 15 road corridors, from Akkra–Kumassi on the coast to Wagadugu–Fada N'Gurma in the Sahel.

## Roadmap

Built in phases. Each phase is complete and tested on its own.

| Phase | Content | Status |
| --- | --- | --- |
| 1 | Dataset and security risk register | ✅ Complete |
| 2 | Journey management: go/no-go rules, partner visits, missed check-in procedure | Planned |
| 3 | Incident log and analysis, including safeguarding referrals | Planned |
| 4 | Monthly security report and method notes | Planned |

## Phase 1: The security risk register

[`register/security_risk_register.xlsx`](register/security_risk_register.xlsx) holds 25 risks to Cedarline's staff, partners and programmes across five regions. Each risk is a **threat** (deliberate, such as kidnap on road journeys) or a **hazard** (accidental, such as a road crash or flooding), rated for likelihood and impact on a 5 × 5 scale three times:

- **Present:** the risk today, with current measures.
- **Projected:** the risk if the recommended measures were adopted.
- **Residual:** the risk after the measures leadership has approved.

Measures are split into **prevention** (lowers likelihood) and **mitigation** (lowers impact). Each risk has one of four responses: control, avoid, transfer or accept. Scores, bands and checks are Excel formulas, so the register keeps working for someone who never runs the code.

| Sheet | What it holds |
| --- | --- |
| Read me | Purpose and how to use the register |
| Scales | What each likelihood and impact rating means; the five bands, from Low to Unacceptable |
| Risk attitude | The risk statement, the sign-off threshold (residual score 15) and ten golden rules |
| Register | One row per risk, with a Checks column that flags rows needing attention |
| Heat map | How many risks sit in each cell of the matrix, before and after measures |

### Governance checks

A register is only useful if it is kept up. [`src/checks.py`](src/checks.py) runs six checks, and the same rules run as formulas in the workbook's Checks column:

| Check | What it finds | Found on the sample |
| --- | --- | --- |
| No owner | A risk nobody is responsible for | SR11 burglary at the Dakkar office |
| Review overdue | Review date passed at the as-of date (30 Nov 2026) | SR16 cholera outbreak, SR24 animal bites |
| Needs sign-off | Residual score at or above 15 with no leadership sign-off | SR01 kidnap on road journeys in the Central Savanna |
| Residual above present | A residual score higher than the present one: controls can't raise a risk | SR22 power outage at night |
| No prevention / no mitigation | A risk with one half of its measures missing | SR17 carjacking (no mitigation) |

Six exceptions in all, matching the planted answer key exactly. Full list: [`results/register_exceptions.csv`](results/register_exceptions.csv).

**What the results say (sample data):** the kidnap risk on road journeys in the Central Savanna stays Very high even after measures, so the decision to keep travelling belongs to leadership and must be recorded. Both overdue reviews are health and site risks that change with the seasons. And a residual score that went up after "controls" points to a data-entry error or a measure that isn't working.

## Run it

Python 3.10 or later:

```bash
pip install -r requirements.txt
python -m src.generate    # build the synthetic dataset in data/
python -m src.checks      # run the governance checks, write results/
python -m src.register    # build the Excel register
python -m pytest          # check every planted exception is found exactly once
```

## The data

| File | Rows | Contents |
| --- | --- | --- |
| `data/offices.csv` | 5 | Offices, cities and regions |
| `data/routes.csv` | 15 | Road corridors with an illustrative Green, Amber or Red rating |
| `data/staff.csv` | 63 | Staff (names combined at random), roles, office, driver vetting, last security training |
| `data/risks.csv` | 25 | The risk register's source data |
| `data/answer_key_phase1.csv` | 6 | The planted exceptions the checks must find |

Generated from a fixed seed, so every run produces the same files.

## Author

Dominic IGYE: security risk & operations · ICT governance · CBAP · E|CIH · CPSM · [LinkedIn](https://www.linkedin.com/in/dominicti)

Licensed under the [MIT Licence](LICENSE).
