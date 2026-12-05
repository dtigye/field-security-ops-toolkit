"""Build the security risk register as an Excel workbook.

The workbook is for people who will never run Python: a security lead,
an area director, an auditor. Scores, bands and governance checks are
Excel formulas, so the register keeps working when someone edits it.

Sheets:
  Read me        what the register is and how to use it
  Scales         what each likelihood and impact rating means, and the bands
  Risk attitude  the sign-off threshold, the as-of date and the golden rules
  Register       one row per risk: present, projected and residual risk
  Heat map       how many risks sit in each cell of the 5 x 5 matrix

Run:  python -m src.register
"""

from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from src.checks import load_risks
from src.generate import AS_OF, SIGNOFF_THRESHOLD

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "register" / "security_risk_register.xlsx"

# Colours from the D.T.Igye design system, plus a muted five-step risk scale
INK, MUTED, LINE, FOREST, PAPER = "1B1F24", "5F666D", "DEDCD6", "1F5C4A", "FAF9F6"
BAND_FILL = {
    "Low": "DCEBE2",
    "Medium": "F4E6B8",
    "High": "F2C99E",
    "Very high": "E5987A",
    "Unacceptable": "B5452E",
}
BANDS = [(1, "Low", "Manage through routine procedures."),
         (5, "Medium", "Named owner; review every quarter."),
         (10, "High", "Specific controls; review every month."),
         (15, "Very high", "Leadership sign-off needed to continue the activity."),
         (20, "Unacceptable", "Stop or avoid the activity until the risk is reduced.")]

LIKELIHOOD = [(1, "Very unlikely", "Not expected in the next 12 months."),
              (2, "Unlikely", "Could happen, but no recent sign of it."),
              (3, "Moderately likely", "Has happened nearby in the past year."),
              (4, "Likely", "Has happened nearby in the past three months."),
              (5, "Very likely", "Happening now, or expected within weeks.")]
IMPACT = [(1, "Negligible", "No injury; little or no disruption."),
          (2, "Minor", "Minor injury or loss; work resumes the same day."),
          (3, "Moderate", "Injury needing treatment; programme paused for days."),
          (4, "Severe", "Serious injury, kidnap or major loss; programme paused for weeks."),
          (5, "Critical", "Death or multiple serious injuries; programme stopped.")]

GOLDEN_RULES = [
    "No road travel after dark.",
    "No travel on a red-rated route without the Area Director's approval.",
    "No trip without a vetted driver and a working check-in plan.",
    "Never resist a robbery or carjacking: property can be replaced.",
    "A missed check-in becomes an incident at 60 minutes.",
    "Safeguarding concerns go to the safeguarding lead within 24 hours. Security refers; it does not investigate.",
    "No staff travel to areas where the agreed response is Avoid.",
    "Travel devices carry only the data the trip needs.",
    "No posting of locations or travel plans on social media.",
    "Report every incident and near miss within 24 hours.",
]

thin = Side(style="thin", color=LINE)
BORDER = Border(bottom=thin)
HEAD_FONT = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor=FOREST)
TITLE_FONT = Font(bold=True, size=16, color=INK)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center")


def fill(hex_colour):
    return PatternFill("solid", fgColor=hex_colour)


def header(ws, row, labels, widths=None):
    for col, text in enumerate(labels, start=1):
        c = ws.cell(row=row, column=col, value=text)
        c.font, c.fill, c.alignment = HEAD_FONT, HEAD_FILL, Alignment(wrap_text=True, vertical="center")
    if widths:
        for col, w in enumerate(widths, start=1):
            ws.column_dimensions[ws.cell(row=row, column=col).column_letter].width = w


def build_read_me(wb):
    ws = wb.active
    ws.title = "Read me"
    ws.column_dimensions["A"].width = 110
    lines = [
        ("Cedarline Relief: security risk register", TITLE_FONT),
        ("A learning project on synthetic data. Cedarline Relief is fictional; this register is not "
         "used by any organisation and is not based on any real organisation's procedures. Cities are fictional "
         "look-alikes of real West African places, in fictional regions; the risks and ratings are illustrative, "
         "not a security assessment or travel advice.", Font(italic=True, color=MUTED)),
        ("", None),
        ("What it is", Font(bold=True, color=FOREST)),
        ("One row per security risk to Cedarline's staff, partners and programmes. Each risk is rated "
         "three times: present (today), projected (if the recommended measures were adopted) and residual "
         "(after the measures leadership has approved).", None),
        ("How to use it", Font(bold=True, color=FOREST)),
        ("1. Rate likelihood and impact from 1 to 5 using the Scales sheet. Scores and bands calculate themselves.", None),
        ("2. Every risk needs an owner and a review date. Reviews follow the band: monthly for High, quarterly for Medium.", None),
        ("3. A residual score at or above the threshold on the Risk attitude sheet needs leadership sign-off.", None),
        ("4. The Checks column flags rows that need attention. An empty Checks column means the row is in order.", None),
        ("5. The Heat map sheet counts risks in each cell of the 5 x 5 matrix, before and after measures.", None),
        ("Method", Font(bold=True, color=FOREST)),
        ("Follows the security risk management approach of the UN Security Management System and GISF guidance: "
         "threats (deliberate) and hazards (accidental), prevention (lowers likelihood) and mitigation (lowers impact), "
         "and four responses: control, avoid, transfer, accept.", None),
    ]
    for i, (text, font) in enumerate(lines, start=1):
        c = ws.cell(row=i, column=1, value=text)
        c.alignment = WRAP
        if font:
            c.font = font


def build_scales(wb):
    ws = wb.create_sheet("Scales")
    ws.cell(row=1, column=1, value="Likelihood").font = Font(bold=True, color=FOREST)
    header(ws, 2, ["Rating", "Label", "Meaning"], [10, 20, 70])
    for i, row in enumerate(LIKELIHOOD, start=3):
        for j, v in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=v)
    ws.cell(row=8, column=1, value="Impact").font = Font(bold=True, color=FOREST)
    header(ws, 9, ["Rating", "Label", "Meaning"])
    for i, row in enumerate(IMPACT, start=10):
        for j, v in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=v)
    # Bands: rows 15-19 (A = lowest score in the band, B = band, C = what it means)
    header(ws, 14, ["From score", "Band", "What it means"])
    for i, (floor, name, meaning) in enumerate(BANDS, start=15):
        ws.cell(row=i, column=1, value=floor)
        b = ws.cell(row=i, column=2, value=name)
        b.fill = fill(BAND_FILL[name])
        if name == "Unacceptable":
            b.font = Font(color="FFFFFF", bold=True)
        ws.cell(row=i, column=3, value=meaning)
    for row in ws.iter_rows(min_row=3, max_row=19):
        for c in row:
            c.alignment = WRAP


def build_attitude(wb):
    ws = wb.create_sheet("Risk attitude")
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 90
    ws["A1"] = "Risk attitude"
    ws["A1"].font = TITLE_FONT
    ws["A3"], ws["B3"] = ("Statement", "Cedarline accepts some security risk to reach the people its programmes "
                          "serve, but never at the cost of staff or partner lives. Activities with very high residual "
                          "risk continue only with leadership sign-off; unacceptable risks are avoided.")
    ws["A4"], ws["B4"] = "Register reviewed as at", AS_OF
    ws["B4"].number_format = "dd mmm yyyy"
    ws["A5"], ws["B5"] = "Sign-off threshold (residual score)", SIGNOFF_THRESHOLD
    ws["A7"] = "Golden rules"
    ws["A7"].font = Font(bold=True, color=FOREST)
    for i, rule in enumerate(GOLDEN_RULES, start=8):
        ws.cell(row=i, column=1, value=i - 7).alignment = Alignment(horizontal="right", vertical="top")
        ws.cell(row=i, column=2, value=rule).alignment = WRAP
    for c in ("A3", "A4", "A5"):
        ws[c].font = Font(bold=True)
    ws["B3"].alignment = WRAP
    ws["B4"].alignment = ws["B5"].alignment = Alignment(horizontal="left")
    wb.defined_names["AsOf"] = DefinedName("AsOf", attr_text="'Risk attitude'!$B$4")
    wb.defined_names["Threshold"] = DefinedName("Threshold", attr_text="'Risk attitude'!$B$5")


REG_COLS = [
    ("Risk ID", 8), ("Risk", 38), ("Type", 9), ("Region", 15), ("Owner", 16),
    ("Present L", 9), ("Present I", 9), ("Present score", 9), ("Present band", 12),
    ("Projected L", 9), ("Projected I", 9), ("Projected score", 9),
    ("Residual L", 9), ("Residual I", 9), ("Residual score", 9), ("Residual band", 12),
    ("Prevention (lowers likelihood)", 40), ("Mitigation (lowers impact)", 40), ("Response", 10),
    ("Last review", 12), ("Review due", 12), ("Signed off by", 16), ("Signed off on", 12),
    ("Checks", 40),
]

BAND_LOOKUP = "LOOKUP({cell},Scales!$A$15:$A$19,Scales!$B$15:$B$19)"


def build_register(wb, risks):
    ws = wb.create_sheet("Register")
    header(ws, 1, [c for c, _ in REG_COLS], [w for _, w in REG_COLS])
    ws.row_dimensions[1].height = 45
    for i, r in enumerate(risks, start=2):
        vals = [
            r["risk_id"], r["title"], r["type"], r["region"], r["owner"] or None,
            int(r["present_likelihood"]), int(r["present_impact"]), f"=F{i}*G{i}",
            "=" + BAND_LOOKUP.format(cell=f"H{i}"),
            int(r["projected_likelihood"]), int(r["projected_impact"]), f"=J{i}*K{i}",
            int(r["residual_likelihood"]), int(r["residual_impact"]), f"=M{i}*N{i}",
            "=" + BAND_LOOKUP.format(cell=f"O{i}"),
            r["prevention"] or None, r["mitigation"] or None, r["response"],
            date.fromisoformat(r["last_review"]), date.fromisoformat(r["review_due"]),
            r["signed_off_by"] or None,
            date.fromisoformat(r["signed_off_date"]) if r["signed_off_date"] else None,
            # Governance checks, the same rules as src/checks.py
            (f'=TRIM(IF(E{i}="","No owner. ","")'
             f'&IF(U{i}<AsOf,"Review overdue. ","")'
             f'&IF(AND(O{i}>=Threshold,V{i}=""),"Needs sign-off. ","")'
             f'&IF(O{i}>H{i},"Residual above present. ","")'
             f'&IF(Q{i}="","No prevention. ","")'
             f'&IF(R{i}="","No mitigation. ",""))'),
        ]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.alignment = WRAP
            c.border = BORDER
        for col in ("T", "U", "W"):
            ws[f"{col}{i}"].number_format = "dd mmm yyyy"
        for col in ("F", "G", "H", "J", "K", "L", "M", "N", "O"):
            ws[f"{col}{i}"].alignment = CENTER
    last = len(risks) + 1

    # Colour the band columns by band
    for col in ("I", "P"):
        rng = f"{col}2:{col}{last}"
        for name, colour in BAND_FILL.items():
            font = Font(color="FFFFFF", bold=True) if name == "Unacceptable" else None
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=[f'"{name}"'], fill=fill(colour), font=font))
    # Highlight rows that fail a check
    ws.conditional_formatting.add(
        f"X2:X{last}", FormulaRule(formula=[f'LEN(X2)>0'], fill=fill("F6DCCF"), font=Font(color="7A2E14")))

    # Keep entries valid
    rating = DataValidation(type="whole", operator="between", formula1="1", formula2="5",
                            error="Use a whole number from 1 to 5 (see the Scales sheet).", showErrorMessage=True)
    rtype = DataValidation(type="list", formula1='"Threat,Hazard"', showErrorMessage=True)
    resp = DataValidation(type="list", formula1='"Control,Avoid,Transfer,Accept"', showErrorMessage=True)
    for dv in (rating, rtype, resp):
        ws.add_data_validation(dv)
    for col in ("F", "G", "J", "K", "M", "N"):
        rating.add(f"{col}2:{col}200")
    rtype.add("C2:C200")
    resp.add("S2:S200")

    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:X{last}"
    return last


def build_heat_map(wb):
    ws = wb.create_sheet("Heat map")
    ws["A1"] = "Heat map: number of risks in each cell"
    ws["A1"].font = TITLE_FONT
    blocks = [("Present risk (today)", "F", "G", 1), ("Residual risk (after approved measures)", "M", "N", 9)]
    for title, lcol, icol, start_col in blocks:
        ws.cell(row=3, column=start_col, value=title).font = Font(bold=True, color=FOREST)
        ws.cell(row=4, column=start_col, value="Likelihood ↓ / Impact →").font = Font(color=MUTED, size=9)
        for k in range(1, 6):
            c = ws.cell(row=4, column=start_col + k, value=k)
            c.font, c.alignment = Font(bold=True), CENTER
        for r_off, likelihood in enumerate(range(5, 0, -1)):
            row = 5 + r_off
            lc = ws.cell(row=row, column=start_col, value=likelihood)
            lc.font, lc.alignment = Font(bold=True), CENTER
            for impact in range(1, 6):
                c = ws.cell(row=row, column=start_col + impact,
                            value=(f"=COUNTIFS(Register!${lcol}$2:${lcol}$200,{likelihood},"
                                   f"Register!${icol}$2:${icol}$200,{impact})"))
                score = likelihood * impact
                name = [n for floor, n, _ in BANDS if score >= floor][-1]
                c.fill = fill(BAND_FILL[name])
                c.alignment = CENTER
                c.font = Font(bold=True, color="FFFFFF" if name == "Unacceptable" else INK)
                c.border = Border(left=Side(style="thin", color="FFFFFF"), right=Side(style="thin", color="FFFFFF"),
                                  top=Side(style="thin", color="FFFFFF"), bottom=Side(style="thin", color="FFFFFF"))
        ws.column_dimensions[ws.cell(row=4, column=start_col).column_letter].width = 22
        for k in range(1, 6):
            ws.column_dimensions[ws.cell(row=4, column=start_col + k).column_letter].width = 7
    for row in range(5, 10):
        ws.row_dimensions[row].height = 30
    ws["A11"] = "Colours show the band of each cell (likelihood x impact); numbers count risks from the Register sheet."
    ws["A11"].font = Font(color=MUTED, italic=True)


def main():
    risks = load_risks()
    wb = Workbook()
    build_read_me(wb)
    build_scales(wb)
    build_attitude(wb)
    build_register(wb, risks)
    build_heat_map(wb)
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"Wrote {OUT.name} ({len(risks)} risks)")


if __name__ == "__main__":
    main()
