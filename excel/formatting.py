"""Shared Excel styling: colour conventions and number formats."""
from openpyxl.styles import Border, Font, PatternFill, Side

BLUE = "0000FF"       # hardcoded inputs
BLACK = "000000"      # formulas and calculated values
GREEN = "008000"      # links to other worksheets
PURPLE = "5B2C8F"
GREY = "5C5870"

HEADER_FILL = PatternFill("solid", fgColor="EFE9F7")
NUMBER_FORMAT = '#,##0;(#,##0);"–"'
PERCENT_FORMAT = '0.0%;(0.0%);"–"'
TOP_BORDER = Border(top=Side(style="thin", color="7F7F7F"))


def font(color: str = BLACK, bold: bool = False, italic: bool = False, size: int = 11) -> Font:
    return Font(name="Calibri", color=color, bold=bold, italic=italic, size=size)
