"""Chapter 6: Reading and Writing Data from an Excel Spreadsheet."""

import re

import pandas as pd

from common import learn
from common.paths import data_file
from common.procs import means
from common.registry import program, skip
from common.report import Output, cell
from common.session import get_spark
from datasets.learn_formats import TABLE_FORMATS

out = Output("ch06")

skip(__name__, "6-1", "Commented out in the SAS source (needs an interactive Import Wizard step)")
skip(__name__, "6-2", "Commented out in the SAS source (Project.Verybig does not exist)")


def read_excel(path: str, sheet: str):
    """``LIBNAME x 'file.xls'; ... x.'Sheet$'n`` -> DataFrame (names made SAS-valid)."""
    pdf = pd.read_excel(data_file(path), sheet_name=sheet)
    pdf.columns = [re.sub(r"\W+", "_", str(c).strip()) for c in pdf.columns]
    return get_spark().createDataFrame(pdf)


@program("6-3")
def program_6_3():
    """Read a worksheet through the Excel engine and run PROC MEANS."""
    permanent = read_excel(r"C:\books\learning\Wages.xls", "Permanent")
    stats = means(permanent, ["Wage", "Hours_Worked"], stats=["mean"])
    out.table(stats, "6-3", "Statistics from Sales Spreadsheet")
    return {"permanent": permanent, "means": stats}


@program("6-4")
def program_6_4():
    """ODS CSV: write SURVEY (formatted values) to a CSV file."""
    survey = learn.load("survey").toPandas()
    fmts = TABLE_FORMATS["survey"]
    for col, fmt in fmts.items():
        survey[col] = [cell(v, fmt) for v in survey[col]]
    path = out.path("ODS_Example", "csv")
    survey.to_csv(path, index=False)
    return {"csv": path, "survey": survey}
