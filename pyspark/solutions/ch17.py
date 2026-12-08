"""Chapter 17 odd-numbered solutions (PROC FREQ)."""

from common import learn
from common.formats import value_format
from common.procs import crosstab, freq
from common.registry import solution
from common.report import Output

out = Output("sol17")
CHOLGRP = value_format("cholgrp", "low-200 = 'Normal' 201-high = 'High' . = 'Missing'")
RANK = value_format("rank", "low-70 = 'Low to 70' 71-high = '71 and higher'")


@solution("17-1")
def solution_17_1():
    """One-way tables, NOCUM NOPERCENT."""
    blood = learn.load("blood")
    tables = {v: freq(blood, v)[0].select(v, "Frequency") for v in ("Gender", "BloodType", "AgeGroup")}
    out.tables(list(tables.items()), "17-1", "One-way Frequencies from BLOOD Data Set")
    return tables


@solution("17-3")
def solution_17_3():
    """Without and with the MISSING option."""
    blood = learn.load("blood")
    without, nmiss = freq(blood, "Chol", fmt=CHOLGRP)
    with_, _ = freq(blood, "Chol", fmt=CHOLGRP, missing=True)
    out.table(
        without.drop("CumFrequency", "CumPercent"),
        "17-3a",
        ["Demonstrating the MISSING Option", "Without MISSING Option"],
        note=f"Frequency Missing = {nmiss}",
    )
    out.table(
        with_.drop("CumFrequency", "CumPercent"), "17-3b", ["Demonstrating the MISSING Option", "With MISSING Option"]
    )
    return {"without": without, "with": with_, "nmiss": nmiss}


@solution("17-5")
def solution_17_5():
    """Two-way table with a grouping format."""
    t = crosstab(learn.load("college"), "Scholarship", "ClassRank", formats={"ClassRank": RANK})
    out.table(t, "17-5", "Scholarship by Class Rank")
    return {"table": t}


@solution("17-7")
def solution_17_7():
    """ORDER=FREQ."""
    t = freq(learn.load("blood"), "BloodType", order="freq")[0].select("BloodType", "Frequency")
    out.table(t, "17-7", "Blood Types in Decreasing Frequency Order")
    return {"freq": t}
