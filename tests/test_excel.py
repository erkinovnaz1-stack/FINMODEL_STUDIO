from io import BytesIO

from openpyxl import load_workbook

from excel.workbook_generator import build_workbook
from modules.financial_model import build_model
from modules.scenario_analysis import run_scenarios

REQUIRED_SHEETS = ["Cover", "Assumptions", "Income Statement", "Balance Sheet", "Cash Flow",
                   "Investment Appraisal", "Scenario Analysis", "Validation Checks"]


def _load(sample_assumptions):
    model = build_model(sample_assumptions)
    data = build_workbook(model, run_scenarios(sample_assumptions))
    return load_workbook(BytesIO(data)), model


def test_workbook_contains_required_sheets(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    assert wb.sheetnames == REQUIRED_SHEETS


def test_subtotals_are_live_formulas(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    ws = wb["Income Statement"]
    labels = {ws.cell(r, 1).value: r for r in range(1, ws.max_row + 1)}
    gp_row = labels["Gross profit"]
    assert str(ws.cell(gp_row, 2).value).startswith("=")


def test_balance_check_formula_present(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    ws = wb["Balance Sheet"]
    labels = {ws.cell(r, 1).value: r for r in range(1, ws.max_row + 1)}
    check = ws.cell(labels["Balance check (should be zero)"], 2).value
    assert str(check).startswith("=ROUND(")


def test_input_cells_use_blue_font(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    ws = wb["Assumptions"]
    assert ws["C5"].font.color.rgb.endswith("0000FF")


def test_cover_links_use_green_font(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    cover = wb["Cover"]
    link_cells = [c for row in cover.iter_rows() for c in row
                  if isinstance(c.value, str) and c.value.startswith("='")]
    assert link_cells
    assert all(c.font.color.rgb.endswith("008000") for c in link_cells)


def test_npv_formula_references_discount_rate(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    ws = wb["Investment Appraisal"]
    npv_cells = [c.value for row in ws.iter_rows() for c in row
                 if isinstance(c.value, str) and "NPV(" in c.value]
    assert npv_cells and "$B$4" in npv_cells[0]


def test_numbers_are_kzt_formatted(sample_assumptions):
    wb, _ = _load(sample_assumptions)
    ws = wb["Income Statement"]
    assert "#,##0" in ws["B5"].number_format
