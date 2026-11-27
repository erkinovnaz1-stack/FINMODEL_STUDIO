"""Excel workbook generation.

Stage 1 convention: assumption values are blue inputs; statement driver lines come from the
Python engine and are written as values; subtotals, checks, the investment NPV/IRR and
cover-sheet links are live Excel formulas."""
from __future__ import annotations

import math
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.utils import get_column_letter

from excel.formatting import (BLACK, BLUE, GREEN, GREY, HEADER_FILL, NUMBER_FORMAT, PERCENT_FORMAT,
                              PURPLE, TOP_BORDER, font)
from modules.assumptions import FIELD_SPECS, OPEX_CATEGORIES, get_value, source_of
from modules.scenario_analysis import scenario_comparison
from modules.financial_model import ModelResult


def _clean(v):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def _values(df, label):
    return [_clean(v) for v in df.loc[label].values]


def _title(ws, text, subtitle):
    ws["A1"] = text
    ws["A1"].font = font(PURPLE, bold=True, size=14)
    ws["A2"] = subtitle
    ws["A2"].font = font(GREY, italic=True)


def write_statement(ws, title, columns, rows, start_row=4):
    """Write a statement. Each row is a dict with 'label' and either 'values' or 'formula'.
    Formula templates use {key} placeholders that resolve to the same column of row `key`."""
    _title(ws, title, "All amounts in KZT unless stated. Blue = input, black = formula, green = link.")
    header = start_row
    ws.cell(header, 1, "KZT").font = font(PURPLE, bold=True)
    ws.cell(header, 1).fill = HEADER_FILL
    for j, col in enumerate(columns):
        cell = ws.cell(header, 2 + j, col)
        cell.font = font(PURPLE, bold=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="right")

    row_of = {}
    r = header + 1
    for spec in rows:
        if spec.get("key"):
            row_of[spec["key"]] = r
        r += 1

    r = header + 1
    for spec in rows:
        style = spec.get("style", "line")
        label_cell = ws.cell(r, 1, spec["label"])
        label_cell.font = font(BLACK, bold=style in ("total", "header"))
        if spec.get("values") is not None or spec.get("formula") is not None:
            for j in range(len(columns)):
                col = get_column_letter(2 + j)
                if spec.get("formula"):
                    refs = {k: f"{col}{rr}" for k, rr in row_of.items()}
                    value = "=" + spec["formula"].format(**refs)
                else:
                    value = spec["values"][j]
                cell = ws.cell(r, 2 + j, value)
                cell.number_format = PERCENT_FORMAT if spec.get("fmt") == "pct" else NUMBER_FORMAT
                cell.font = font(BLACK, bold=style == "total")
                if style == "total":
                    cell.border = TOP_BORDER
        r += 1

    ws.column_dimensions["A"].width = 44
    for j in range(len(columns)):
        ws.column_dimensions[get_column_letter(2 + j)].width = 16
    ws.freeze_panes = ws.cell(header + 1, 2)
    return row_of


def _cover(ws, model: ModelResult, refs: dict):
    a = model.assumptions
    _title(ws, "FinModel Studio: five-year financial model",
           "Generated from your inputs. Blue = input, black = formula, green = link to another sheet.")
    info = [
        ("Company", a.company_name),
        ("Business type", a.business_type),
        ("Country", a.country),
        ("Reporting currency", a.currency),
        ("First forecast year", a.first_forecast_year),
        ("Projection period (years)", a.projection_years),
        ("Input mode", a.mode),
    ]
    r = 4
    for label, value in info:
        ws.cell(r, 1, label).font = font(BLACK)
        cell = ws.cell(r, 2, value)
        cell.font = font(BLUE)
        r += 1

    r += 1
    ws.cell(r, 1, "Key outputs (linked)").font = font(PURPLE, bold=True)
    r += 1
    last = get_column_letter(1 + len(model.years))
    is_row = refs["is"]
    cf_row = refs["cf"]
    bs_row = refs["bs"]
    links = [
        ("Total revenue, five years",
         f"=SUM('Income Statement'!B{is_row['rev']}:{last}{is_row['rev']})", NUMBER_FORMAT),
        ("Net income, five years",
         f"=SUM('Income Statement'!B{is_row['ni']}:{last}{is_row['ni']})", NUMBER_FORMAT),
        ("Ending cash, final year",
         f"='Cash Flow'!{last}{cf_row['end']}", NUMBER_FORMAT),
        ("Total assets, final year",
         f"='Balance Sheet'!{get_column_letter(2 + len(model.years))}{bs_row['ta']}", NUMBER_FORMAT),
        ("Net present value (NPV)", f"='Investment Appraisal'!B{refs['npv_row']}", NUMBER_FORMAT),
        ("Internal rate of return (IRR)", f"='Investment Appraisal'!B{refs['irr_row']}", PERCENT_FORMAT),
    ]
    for label, formula, fmt in links:
        ws.cell(r, 1, label).font = font(BLACK)
        cell = ws.cell(r, 2, formula)
        cell.font = font(GREEN)
        cell.number_format = fmt
        r += 1

    r += 1
    ws.cell(r, 1, "Notes").font = font(PURPLE, bold=True)
    notes = [
        "Driver lines (revenue, costs, depreciation, interest, tax) are calculated by the FinModel Studio engine and written as values.",
        "Subtotals, the balance check, NPV and IRR are live Excel formulas, so they update if you edit the values in this workbook.",
        "Tax uses the configured rate on positive profit only. Special or simplified tax regimes are not modelled.",
        "Scenario outputs are calculated by the engine and shown as values on the Scenario Analysis sheet.",
        "Seasonality, historical data upload and sensitivity analysis are not included in this version.",
    ]
    for note in notes:
        ws.cell(r, 1, note).font = font(GREY)
        ws.cell(r, 1).alignment = Alignment(wrap_text=False)
        r += 1
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 28


def _assumptions(ws, a):
    _title(ws, "Assumptions", "Every input used to build this model, with its source. Blue cells are inputs; changing them here does not re-run the model.")
    headers = ["Category", "Assumption", "Value", "Source type", "Source", "Explanation"]
    for j, h in enumerate(headers):
        cell = ws.cell(4, 1 + j, h)
        cell.font = font(PURPLE, bold=True)
        cell.fill = HEADER_FILL
    r = 5
    for spec in FIELD_SPECS:
        value = get_value(a, spec.path)
        src = source_of(a, spec.path)
        ws.cell(r, 1, spec.category).font = font(BLACK)
        ws.cell(r, 2, spec.label).font = font(BLACK)
        if spec.unit == "pct":
            cell = ws.cell(r, 3, float(value))
            cell.number_format = PERCENT_FORMAT
        elif spec.unit == "kzt":
            cell = ws.cell(r, 3, float(value))
            cell.number_format = NUMBER_FORMAT
        else:
            cell = ws.cell(r, 3, float(value))
            cell.number_format = "0"
        cell.font = font(BLUE)
        ws.cell(r, 4, src.get("kind", "")).font = font(BLACK)
        ws.cell(r, 5, src.get("source", "")).font = font(BLACK)
        ws.cell(r, 6, src.get("explanation", "")).font = font(GREY)
        r += 1
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 46
    ws.column_dimensions["C"].width = 16
    ws.column_dimensions["D"].width = 36
    ws.column_dimensions["E"].width = 36
    ws.column_dimensions["F"].width = 80
    ws.freeze_panes = "A5"


def _investment(ws, model: ModelResult):
    inv = model.investment
    _title(ws, "Investment Appraisal",
           "Unlevered project cash flows. No terminal value: results reflect the five-year horizon only.")
    ws["A4"] = "Discount rate (input)"
    ws["A4"].font = font(BLACK)
    ws["B4"] = float(inv["discount_rate"])
    ws["B4"].font = font(BLUE)
    ws["B4"].number_format = PERCENT_FORMAT

    header_row = 6
    ws.cell(header_row, 1, "KZT").font = font(PURPLE, bold=True)
    labels = ["Year 0 (investment)"] + [str(y) for y in model.years]
    for j, lab in enumerate(labels):
        cell = ws.cell(header_row, 2 + j, lab)
        cell.font = font(PURPLE, bold=True)
        cell.fill = HEADER_FILL
    cf_row = header_row + 1
    ws.cell(cf_row, 1, "Free cash flow").font = font(BLACK)
    for j, v in enumerate(inv["cash_flows"]):
        cell = ws.cell(cf_row, 2 + j, float(v))
        cell.number_format = NUMBER_FORMAT
        cell.font = font(BLACK)
    last = get_column_letter(1 + len(inv["cash_flows"]))
    first_year_col = "C"

    r = cf_row + 2
    ws.cell(r, 1, "Net present value (NPV)").font = font(BLACK, bold=True)
    npv_cell = ws.cell(r, 2, f"=B{cf_row}+NPV($B$4,{first_year_col}{cf_row}:{last}{cf_row})")
    npv_cell.number_format = NUMBER_FORMAT
    npv_cell.font = font(BLACK, bold=True)
    npv_row = r
    r += 1
    ws.cell(r, 1, "Internal rate of return (IRR)").font = font(BLACK, bold=True)
    irr_cell = ws.cell(r, 2, f'=IFERROR(IRR(B{cf_row}:{last}{cf_row}),"n/a")')
    irr_cell.number_format = PERCENT_FORMAT
    irr_cell.font = font(BLACK, bold=True)
    irr_row = r
    r += 1
    items = [
        ("Payback period (years)", inv["payback_years"], "0.00"),
        ("Discounted payback period (years)", inv["discounted_payback_years"], "0.00"),
        ("Profitability index", inv["profitability_index"], "0.00"),
        ("ROI (5-year net income ÷ initial investment)", inv["roi"], PERCENT_FORMAT),
    ]
    for label, value, fmt in items:
        ws.cell(r, 1, label).font = font(BLACK)
        cell = ws.cell(r, 2, value if value is not None else "n/a")
        cell.number_format = fmt
        cell.font = font(BLACK)
        r += 1
    r += 1
    for note in inv["notes"]:
        ws.cell(r, 1, note).font = font(GREY)
        r += 1
    ws.column_dimensions["A"].width = 46
    for j in range(len(labels)):
        ws.column_dimensions[get_column_letter(2 + j)].width = 18
    return {"npv_row": npv_row, "irr_row": irr_row}


def _scenarios(ws, scenarios):
    _title(ws, "Scenario Analysis",
           "Explicit adjustments to revenue growth, COGS, operating expenses and investment. Values from the engine.")
    table = scenario_comparison(scenarios)
    ws.cell(4, 1, "Scenario").font = font(PURPLE, bold=True)
    ws.cell(4, 1).fill = HEADER_FILL
    for j, col in enumerate(table.columns):
        cell = ws.cell(4, 2 + j, col)
        cell.font = font(PURPLE, bold=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(wrap_text=True)
    for i, (name, row) in enumerate(table.iterrows()):
        ws.cell(5 + i, 1, name).font = font(BLACK, bold=True)
        for j, col in enumerate(table.columns):
            v = row[col]
            if col == "IRR":
                cell = ws.cell(5 + i, 2 + j, float(v) if v is not None else "n/a")
                cell.number_format = PERCENT_FORMAT
            else:
                cell = ws.cell(5 + i, 2 + j, _clean(v) if _clean(v) is not None else "n/a")
                cell.number_format = NUMBER_FORMAT
            cell.font = font(BLACK)
    ws.column_dimensions["A"].width = 18
    for j in range(len(table.columns)):
        ws.column_dimensions[get_column_letter(2 + j)].width = 22
    r = 5 + len(table) + 1
    adj_text = []
    for name, res in scenarios.items():
        adj_text.append(f"{name}: revenue growth {res.assumptions.revenue_growth:.1%}, "
                        f"COGS {res.assumptions.cogs_pct:.1%} of revenue")
    for line in adj_text:
        ws.cell(r, 1, line).font = font(GREY)
        r += 1


def _validation(ws, model: ModelResult):
    _title(ws, "Validation Checks", "Integrity checks run by the engine on every model build.")
    for j, h in enumerate(["Check", "Status", "Detail"]):
        cell = ws.cell(4, 1 + j, h)
        cell.font = font(PURPLE, bold=True)
        cell.fill = HEADER_FILL
    for i, row in enumerate(model.checks.itertuples(index=False)):
        ws.cell(5 + i, 1, row.Check).font = font(BLACK)
        ws.cell(5 + i, 2, row.Status).font = font(BLACK, bold=True)
        ws.cell(5 + i, 3, row.Detail).font = font(GREY)
    ws.column_dimensions["A"].width = 60
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 70



def build_workbook(model: ModelResult, scenarios: dict | None = None) -> bytes:
    """Build the .xlsx workbook and return its bytes."""
    wb = Workbook()
    wb.remove(wb.active)
    cover = wb.create_sheet("Cover")
    _assumptions(wb.create_sheet("Assumptions"), model.assumptions)

    years = model.years
    is_df, bs_df, cf_df = model.income_statement, model.balance_sheet, model.cash_flow

    # Income statement
    is_rows = [{"key": "rev", "label": "Revenue", "values": _values(is_df, "Revenue")},
               {"key": "cogs", "label": "Cost of goods sold", "values": _values(is_df, "Cost of goods sold")},
               {"key": "gp", "label": "Gross profit", "formula": "{rev}+{cogs}", "style": "total"}]
    for i, cat in enumerate(OPEX_CATEGORIES):
        is_rows.append({"key": f"op{i}", "label": cat, "values": _values(is_df, cat)})
    is_rows += [
        {"key": "topex", "label": "Total operating expenses",
         "formula": "+".join("{op%d}" % i for i in range(len(OPEX_CATEGORIES))), "style": "total"},
        {"key": "ebitda", "label": "EBITDA", "formula": "{gp}+{topex}", "style": "total"},
        {"key": "dep", "label": "Depreciation and amortisation", "values": _values(is_df, "Depreciation and amortisation")},
        {"key": "ebit", "label": "EBIT", "formula": "{ebitda}+{dep}", "style": "total"},
        {"key": "int", "label": "Interest expense", "values": _values(is_df, "Interest expense")},
        {"key": "ebt", "label": "Profit before tax", "formula": "{ebit}+{int}", "style": "total"},
        {"key": "tax", "label": "Income tax", "values": _values(is_df, "Income tax")},
        {"key": "ni", "label": "Net income", "formula": "{ebt}+{tax}", "style": "total"},
        {"label": "Key ratios", "style": "header"},
    ]
    for name in ["Revenue growth", "Gross margin", "EBITDA margin", "Net profit margin"]:
        is_rows.append({"label": name, "values": [_clean(v) for v in model.ratios.loc[name].values], "fmt": "pct"})
    is_refs = write_statement(wb.create_sheet("Income Statement"), "Income Statement", [str(y) for y in years], is_rows)

    # Balance sheet (columns: Opening + years)
    bs_cols = ["Opening"] + [str(y) for y in years]
    bs_rows = [
        {"key": "cash", "label": "Cash", "values": _values(bs_df, "Cash")},
        {"key": "ar", "label": "Accounts receivable", "values": _values(bs_df, "Accounts receivable")},
        {"key": "inv", "label": "Inventory", "values": _values(bs_df, "Inventory")},
        {"key": "ppe", "label": "Property, plant and equipment (net)", "values": _values(bs_df, "Property, plant and equipment (net)")},
        {"key": "ta", "label": "Total assets", "formula": "{cash}+{ar}+{inv}+{ppe}", "style": "total"},
        {"key": "ap", "label": "Accounts payable", "values": _values(bs_df, "Accounts payable")},
        {"key": "std", "label": "Short-term debt", "values": _values(bs_df, "Short-term debt")},
        {"key": "ltd", "label": "Long-term debt", "values": _values(bs_df, "Long-term debt")},
        {"key": "tl", "label": "Total liabilities", "formula": "{ap}+{std}+{ltd}", "style": "total"},
        {"key": "sc", "label": "Share capital", "values": _values(bs_df, "Share capital")},
        {"key": "re", "label": "Retained earnings", "values": _values(bs_df, "Retained earnings")},
        {"key": "te", "label": "Total equity", "formula": "{sc}+{re}", "style": "total"},
        {"key": "tle", "label": "Total liabilities and equity", "formula": "{tl}+{te}", "style": "total"},
        {"key": "chk", "label": "Balance check (should be zero)", "formula": "ROUND({ta}-{tle},2)", "style": "line"},
    ]
    bs_refs = write_statement(wb.create_sheet("Balance Sheet"), "Balance Sheet", bs_cols, bs_rows)

    # Cash flow statement
    cf_rows = [
        {"key": "ni", "label": "Net income", "values": _values(cf_df, "Net income")},
        {"key": "dep", "label": "Depreciation", "values": _values(cf_df, "Depreciation")},
        {"key": "dar", "label": "(Increase) / decrease in receivables", "values": _values(cf_df, "(Increase) / decrease in receivables")},
        {"key": "dinv", "label": "(Increase) / decrease in inventory", "values": _values(cf_df, "(Increase) / decrease in inventory")},
        {"key": "dap", "label": "Increase / (decrease) in payables", "values": _values(cf_df, "Increase / (decrease) in payables")},
        {"key": "cfo", "label": "Cash flow from operating activities", "formula": "{ni}+{dep}+{dar}+{dinv}+{dap}", "style": "total"},
        {"key": "capex", "label": "Capital expenditure", "values": _values(cf_df, "Capital expenditure")},
        {"key": "cfi", "label": "Cash flow from investing activities", "formula": "{capex}", "style": "total"},
        {"key": "repay", "label": "Loan repayments", "values": _values(cf_df, "Loan repayments")},
        {"key": "div", "label": "Dividends paid", "values": _values(cf_df, "Dividends paid")},
        {"key": "cff", "label": "Cash flow from financing activities", "formula": "{repay}+{div}", "style": "total"},
        {"key": "net", "label": "Net change in cash", "formula": "{cfo}+{cfi}+{cff}", "style": "total"},
        {"key": "beg", "label": "Beginning cash", "values": _values(cf_df, "Beginning cash")},
        {"key": "end", "label": "Ending cash", "formula": "{beg}+{net}", "style": "total"},
    ]
    cf_refs = write_statement(wb.create_sheet("Cash Flow"), "Cash Flow Statement", [str(y) for y in years], cf_rows)

    inv_refs = _investment(wb.create_sheet("Investment Appraisal"), model)
    if scenarios:
        _scenarios(wb.create_sheet("Scenario Analysis"), scenarios)
    _validation(wb.create_sheet("Validation Checks"), model)

    _cover(cover, model, {"is": is_refs, "bs": bs_refs, "cf": cf_refs, **inv_refs})

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
