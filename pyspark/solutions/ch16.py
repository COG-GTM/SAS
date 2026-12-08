"""Chapter 16 odd-numbered solutions (PROC MEANS)."""

from pyspark.sql import functions as F

from common import learn
from common.formats import value_format
from common.procs import means, means_output
from common.registry import solution
from common.report import Output

out = Output("sol16")
STATS = ["n", "mean", "median", "min", "max"]
RANK = value_format("rank", "0-50 = 'Bottom Half' 51-74 = 'Third Quartile' 75-100 = 'Top Quarter'")


@solution("16-1")
def solution_16_1():
    """Selected statistics with MAXDEC=2."""
    df = means(
        learn.load("college"), ["ClassRank", "GPA"], stats=["n", "nmiss", "mean", "median", "min", "max"], maxdec=2
    )
    out.table(df, "16-1", "Statistics on the College Data Set")
    return {"means": df}


@solution("16-3")
def solution_16_3():
    """BY versus CLASS."""
    college = learn.load("college")
    by = means(college, ["ClassRank", "GPA"], stats=STATS, by=["SchoolSize"], maxdec=2)
    cls = means(college, ["ClassRank", "GPA"], ["SchoolSize"], stats=STATS, maxdec=2)
    out.table(by, "16-3_by", ["Statistics on the College Data Set - Using BY", "Broken down by School Size"])
    out.table(cls, "16-3_class", ["Statistics on the College Data Set - Using CLASS", "Broken down by School Size"])
    return {"by": by, "class": cls}


@solution("16-5")
def solution_16_5():
    """A format to group a CLASS variable."""
    df = means(
        learn.load("college"), ["GPA"], ["ClassRank"], stats=["n", "mean"], maxdec=2, formats={"ClassRank": RANK}
    )
    out.table(df, "16-5", ["Statistics on the College Data Set", "Broken down by School Size"])
    return {"means": df}


@solution("16-7")
def solution_16_7():
    """CHARTYPE output split into four data sets by _TYPE_."""
    summary = means_output(
        learn.load("college"),
        ["ClassRank", "GPA"],
        ["Gender", "SchoolSize"],
        stats=[(s, None) for s in STATS],
        autoname=True,
        chartype=True,
    ).drop("_FREQ_")
    parts = {
        "grand": ("00", ["Gender", "SchoolSize"]),
        "bygender": ("10", ["SchoolSize"]),
        "bysize": ("01", ["Gender"]),
        "cell": ("11", []),
    }
    res = {name: summary.filter(F.col("_TYPE_") == t).drop(*drop) for name, (t, drop) in parts.items()}
    for name, df in res.items():
        out.print(df, f"16-7_{name}", f"Listing of {name.upper()}", noobs=True)
    return res
