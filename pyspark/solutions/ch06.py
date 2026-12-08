"""Chapter 6 odd-numbered solutions."""

from chapters.ch06 import read_excel
from common.registry import skip, solution
from common.report import Output

out = Output("sol06")
skip(__name__, "6-1", "Answer is SAS Import Wizard menu instructions (no code)", kind="solution")


@solution("6-3")
def solution_6_3():
    """Read the soccer worksheet (Excel engine -> pandas/openpyxl/xlrd)."""
    df = read_excel(r"c:\books\learning\soccer.xls", "soccer")
    out.print(df, "6-3", "Using the Excel Engine to read data", noobs=True)
    return {"soccer": df}
