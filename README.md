# FinModel Studio: Stage 1

Automated five-year financial models for retail businesses in Kazakhstan, in KZT.
All financial calculations are deterministic Python formulas. No AI API is used to calculate results.

## Project status

No earlier Stage 1 project was present when this work started, so Stage 1 was built from the specification.

| Feature | Status |
|---|---|
| Welcome page, Basic and Advanced modes | Available |
| Guided business questionnaire (Basic mode) | Available |
| Assumptions review with source, explanation and editing for every value | Available |
| Validation (errors block generation, warnings are shown) | Available |
| Integrated income statement, balance sheet and cash flow | Available |
| Debt schedule (equal annual principal instalments) | Available |
| Straight-line depreciation, additional investment | Available |
| NPV, IRR, payback, discounted payback, profitability index, ROI | Available |
| Optimistic, base and pessimistic scenarios with explicit adjustments | Available |
| Dashboard with KPIs and charts, integrity checks | Available |
| Excel workbook export (8 sheets, live subtotals, NPV and IRR formulas) | Available |
| Historical data upload | Not yet available (planned) |
| Seasonality | Not yet available (planned) |
| Sensitivity analysis | Not yet available (planned) |
| Revenue and COGS sheets, Excel charts | Not yet available (planned) |
| Special and simplified tax regimes | Not yet available (planned) |

## Requirements

- Windows, Python 3.10 or newer (tested on Python 3.12)

## Installation (Windows, PowerShell or Command Prompt)

```bat
cd finmodel_studio
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run the application

```bat
streamlit run app.py
```

Streamlit opens the app in your browser (usually http://localhost:8501).

## Run the tests

```bat
pytest
```

## Project structure

```
finmodel_studio/
├── app.py                          Welcome page and mode selection
├── pages/
│   ├── 1_Business_Information.py   Basic questionnaire or Advanced basics
│   ├── 2_Assumptions_Review.py     Review, edit and save every assumption
│   └── 3_Financial_Model.py        Statements, investment, scenarios, checks, download
├── modules/
│   ├── assumptions.py              Assumption model, field registry, sources, questionnaire translation
│   ├── validation.py               Input validation (errors and warnings)
│   ├── depreciation.py             Straight-line depreciation
│   ├── financial_model.py          Integrated three-statement engine and integrity checks
│   ├── investment_appraisal.py     NPV, IRR, payback, profitability index, ROI
│   ├── scenario_analysis.py        Scenario adjustments and comparison
│   └── session.py                  Session state, styling, shared UI helpers
├── calculations/
│   ├── formulas.py                 NPV, IRR, payback and other pure formulas
│   └── financial_ratios.py         Margins, growth and leverage
├── excel/
│   ├── formatting.py               Colour conventions and number formats
│   └── workbook_generator.py       .xlsx generation
├── tests/                          pytest suite
├── conftest.py                     Shared test fixtures
├── requirements.txt
└── README.md
```

## Modelling conventions

- **Revenue**: Year 1 revenue is monthly sales × 12 × stores, or products × price × units × 12 × stores. Later years compound at the growth rate.
- **COGS**: a percentage of revenue. From purchase amounts, it equals purchases divided by revenue. Separate logistics costs are added once, never twice.
- **Operating expenses**: annual amounts in Year 1, inflated from Year 2.
- **Depreciation**: straight line. Assets start depreciating the year after purchase and never exceed their cost.
- **Tax**: applied to positive profit only. Losses create no tax credit in this version.
- **Debt**: interest on the opening balance. The principal is repaid in equal annual instalments over the loan term.
- **Working capital**: receivables on revenue, inventory and payables on COGS, all in days.
- **Cash**: the balance sheet cash is taken directly from the cash flow statement.
- **Investment appraisal**: unlevered free cash flow. The initial investment is equipment, renovation, vehicles and opening inventory. There is no terminal value, so results reflect five years only.

## Integrity checks

Each model build runs these checks and displays the results on the Validation tab:

1. Opening balance sheet balances.
2. Balance sheet balances in every forecast year.
3. Ending cash equals balance sheet cash.
4. Retained earnings reconcile to net income less dividends.
5. Debt roll-forward reconciles.
6. Depreciation does not exceed the depreciable cost.
7. Revenue and COGS are non-negative.
8. Cash never negative (warning).

## Excel workbook

Sheets: Cover, Assumptions, Income Statement, Balance Sheet, Cash Flow, Investment Appraisal, Scenario Analysis, Validation Checks.

Colour convention: blue for inputs, black for formulas and calculated values, green for links between sheets.

Subtotals, the balance check, NPV, IRR and cover-sheet links are live Excel formulas. Driver lines (revenue, costs, depreciation, interest, tax) come from the Python engine as values. Editing those values in Excel does not re-run the engine. Linking every driver to the Assumptions sheet is planned for a later stage.

I checked the workbook by recalculating it in LibreOffice. The balance check is zero in every column, and NPV, IRR and ending cash match the Python engine.

## Tax and professional confirmation

The standard 20% corporate income tax rate is the default. The tool does not model special or simplified tax regimes. Confirm the tax rate, calculation method, depreciation lives and loan terms with a qualified accountant before relying on any result. This tool does not provide tax, legal or investment advice.
