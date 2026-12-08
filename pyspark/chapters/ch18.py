"""Chapter 18: Creating Tabular Reports (PROC TABULATE).

``procs.tabulate`` returns every table cell as a row; ``tabulate_wide`` pivots it into the
two-dimensional table written to HTML/CSV.
"""

from common import learn
from common.procs import tabulate, tabulate_wide
from common.registry import program
from common.report import Output

out = Output("ch18")


def pctfmt(v):
    """PICTURE Pctfmt low-high='009.9%'."""
    return "" if v is None else f"{v:5.1f}%"


def _tab(df, name, title, rows, cols, fmt=None, cell_formats=None, **kw):
    long = tabulate(df, rows, cols, **kw)
    out.table(tabulate_wide(long, fmt, cell_formats), name, title)
    return {"cells": long}


@program("18-1")
def program_18_1():
    """One CLASS variable, all defaults."""
    return _tab(learn.load("blood"), "18-1", "All Defaults with One CLASS Variable", [[]], [["Gender"]])


@program("18-2")
def program_18_2():
    """Concatenation (blank between variables)."""
    return _tab(learn.load("blood"), "18-2", "Demonstrating Concatenation", [[]], [["Gender"], ["BloodType"]], fmt="6.")


@program("18-3")
def program_18_3():
    """Row and column dimensions (comma)."""
    return _tab(learn.load("blood"), "18-3", "Demonstrating Table Dimensions", [["Gender"]], [["BloodType"]], fmt="6.")


@program("18-4")
def program_18_4():
    """Nesting (asterisk)."""
    return _tab(learn.load("blood"), "18-4", "Demonstrating Nesting", [[]], [["Gender", "BloodType"]], fmt="6.")


@program("18-5")
def program_18_5():
    """ALL keyword."""
    return _tab(
        learn.load("blood"),
        "18-5",
        "Adding the Keyword ALL to the TABLE Request",
        [["Gender"], ["ALL"]],
        [["BloodType"], ["ALL"]],
        fmt="6.",
    )


@program("18-6")
def program_18_6():
    """Analysis variables (default statistic SUM)."""
    return _tab(
        learn.load("blood"), "18-6", "Demonstrating Analysis Variables", [[]], [[]], var=["RBC", "WBC"], stats=["sum"]
    )


@program("18-7")
def program_18_7():
    """Specifying a statistic (MEAN)."""
    return _tab(learn.load("blood"), "18-7", "Specifying Statistics", [[]], [[]], var=["RBC", "WBC"], stats=["mean"])


@program("18-8")
def program_18_8():
    """More than one statistic."""
    return _tab(
        learn.load("blood"),
        "18-8",
        "Specifying More than One Statistic",
        [[]],
        [[]],
        var=["RBC", "WBC"],
        stats=["mean", "min", "max"],
        fmt="comma9.2",
    )


ROWS_GA = [["Gender", "AgeGroup"], ["Gender", "ALL"], ["ALL", "AgeGroup"], ["ALL", "ALL"]]


@program("18-9")
def program_18_9():
    """CLASS and analysis variables: (Gender ALL)*(AgeGroup ALL), (RBC WBC Chol)*mean."""
    return _tab(
        learn.load("blood"),
        "18-9",
        "Combining CLASS and Analysis Variables",
        ROWS_GA,
        [[]],
        var=["RBC", "WBC", "Chol"],
        stats=["mean"],
        fmt="comma11.2",
    )


@program("18-10")
def program_18_10():
    """Formats per cell (f=)."""
    return _tab(
        learn.load("blood"),
        "18-10",
        "Specifying Formats",
        [[]],
        [[]],
        var=["RBC", "WBC"],
        stats=["mean"],
        cell_formats={"RBC": "7.2", "WBC": "comma7."},
    )


@program("18-11")
def program_18_11():
    """Mean and std with KEYLABEL renaming."""
    return _tab(
        learn.load("blood"),
        "18-11",
        "Specifying Formats and Renaming Keywords",
        [["Gender"], ["ALL"]],
        [[]],
        var=["RBC", "WBC"],
        stats=["mean", "std"],
        cell_formats={"RBC|mean": "9.1", "RBC|std": "9.2", "WBC|mean": "comma9.", "WBC|std": "comma9.1"},
    )


@program("18-12")
def program_18_12():
    """Remove the N heading (Gender*n=' ')."""
    return _tab(learn.load("blood"), "18-12", "Eliminating the 'N' Row from the Table", [[]], [["Gender"]], fmt="6.")


@program("18-13")
def program_18_13():
    """N and MEAN for three analysis variables."""
    return _tab(
        learn.load("blood"),
        "18-13",
        "Combining CLASS and Analysis Variables",
        ROWS_GA,
        [[]],
        var=["RBC", "WBC", "Chol"],
        stats=["n", "mean"],
        fmt="comma9.2",
        cell_formats={
            "RBC|n": "3.",
            "RBC|mean": "5.1",
            "WBC|n": "3.",
            "WBC|mean": "comma7.",
            "Chol|n": "4.",
            "Chol|mean": "7.1",
        },
    )


@program("18-14")
def program_18_14():
    """Counts and percentages (N, PCTN)."""
    return _tab(
        learn.load("blood"), "18-14", "Counts and Percentages", [[]], [["BloodType"]], stats=["n", "pctn"], fmt="6."
    )


@program("18-15")
def program_18_15():
    """PICTURE format for percentages."""
    res = _tab(
        learn.load("blood"),
        "18-15",
        "Counts and Percentages",
        [[]],
        [["BloodType"], ["ALL"]],
        stats=["n", "pctn"],
        cell_formats={"n": "5.", "pctn": "7.1", "colpctn": "7.1"},
    )
    res["pctfmt"] = pctfmt
    return res


@program("18-16")
def program_18_16():
    """Two-way table with N and PCTN."""
    return _tab(
        learn.load("blood"),
        "18-16",
        "Counts and Percentages in a Two-way Table",
        [["BloodType"], ["ALL"]],
        [["Gender"], ["ALL"]],
        stats=["n", "pctn"],
        cell_formats={"n": "5.", "pctn": "7.1", "colpctn": "7.1"},
    )


@program("18-17")
def program_18_17():
    """COLPCTN: percentages within each column."""
    return _tab(
        learn.load("blood"),
        "18-17",
        "Percents on the Column Dimension",
        [["BloodType"], ["ALL"]],
        [["Gender"], ["ALL"]],
        stats=["n", "colpctn"],
        cell_formats={"n": "5.", "pctn": "7.1", "colpctn": "7.1"},
    )


@program("18-18")
def program_18_18():
    """PCTSUM on a numeric variable."""
    return _tab(
        learn.load("sales"),
        "18-18",
        "Computing Percentages on a Numerical Value",
        [["Region"], ["ALL"]],
        [[]],
        var=["TotalSales"],
        stats=["n", "sum", "pctsum"],
        cell_formats={"n": "6.", "sum": "dollar8.", "pctsum": "7."},
    )


def _missing_tab(name, title, fmt="4.", **kw):
    return _tab(learn.load("missing"), name, title, [["A"], ["ALL"]], [["B"], ["ALL"]], fmt=fmt, **kw)


@program("18-19")
def program_18_19():
    """Missing CLASS values drop the observation."""
    return _missing_tab("18-19", "The Effect of Missing Values on CLASS variables")


@program("18-20")
def program_18_20():
    """An unused CLASS variable (C) with missing values still drops observations."""
    return _missing_tab("18-20", "The Effect of Missing Values on CLASS variables", class_=["A", "B", "C"])


@program("18-21")
def program_18_21():
    """MISSING option: missing values form their own class level."""
    return _missing_tab("18-21", "The Effect of Missing Values on CLASS variables", missing=True)


@program("18-22")
def program_18_22():
    """MISSTEXT= for empty cells."""
    res = _missing_tab("18-22x", "Demonstrating the MISSTEXT TABLES Option", missing=True)
    wide = tabulate_wide(res["cells"], "7.").fillna("No Data")
    out.table(wide, "18-22", "Demonstrating the MISSTEXT TABLES Option")
    return {**res, "wide": wide}
