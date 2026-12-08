"""Chapter 18 odd-numbered solutions (PROC TABULATE)."""

from pyspark.sql import functions as F

from common import learn
from common.datastep import N, with_n
from common.formats import value_format
from common.procs import tabulate, tabulate_wide
from common.registry import solution
from common.report import Output

out = Output("sol18")
GENDER = value_format("$gender", "'F' = 'Female' 'M' = 'Male'")


def _tab(df, name, title, rows, cols, **kw):
    long = tabulate(df, rows, cols, **kw)
    out.table(tabulate_wide(long), name, title)
    return {"cells": long}


@solution("18-1")
def solution_18_1():
    """Concatenated row variables by SchoolSize."""
    return _tab(
        learn.load("college"),
        "18-1",
        "Demographics from COLLEGE Data Set",
        [["Gender"], ["Scholarship"], ["ALL"]],
        [["SchoolSize"]],
    )


@solution("18-3")
def solution_18_3():
    """(Gender ALL)*(Scholarship ALL) by SchoolSize ALL."""
    rows = [["Gender", "Scholarship"], ["Gender", "ALL"], ["ALL", "Scholarship"], ["ALL", "ALL"]]
    return _tab(
        learn.load("college"),
        "18-3",
        "Demographics from COLLEGE Data Set",
        rows,
        [["SchoolSize"], ["ALL"]],
        formats={"Gender": GENDER},
    )


@solution("18-5")
def solution_18_5():
    """GPA*(N MEAN MIN MAX) by Gender ALL."""
    return _tab(
        learn.load("college"),
        "18-5",
        "Descriptive Statistics",
        [[]],
        [["Gender"], ["ALL"]],
        var=["GPA"],
        stats=["n", "mean", "min", "max"],
    )


@solution("18-7")
def solution_18_7():
    """Medians, minima and maxima of two analysis variables."""
    return _tab(
        learn.load("college"),
        "18-7",
        "More Descriptive Statistics",
        [["SchoolSize"], ["ALL"]],
        [[]],
        var=["GPA", "ClassRank"],
        stats=["median", "min", "max"],
        class_=["Gender", "SchoolSize"],
    )


@solution("18-9")
def solution_18_9():
    """COLPCTN with ORDER=DATA after sorting by descending Scholarship."""
    college = with_n(learn.load("college").orderBy(F.col("Scholarship").desc()))
    long = tabulate(
        college.drop(N),
        [["Gender"], ["ALL"]],
        [["Scholarship"], ["ALL"]],
        stats=["colpctn"],
        formats={"Gender": GENDER},
    )
    wide = tabulate_wide(long)
    order = (
        ["Row"]
        + sorted([c for c in wide.columns if c != "Row" and not c.startswith("All")], reverse=True)
        + [c for c in wide.columns if c.startswith("All")]
    )
    wide = wide[order]
    out.table(wide, "18-9", "Demonstrating Column Percents")
    return {"cells": long, "wide": wide}
