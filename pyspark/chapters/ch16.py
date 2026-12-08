"""Chapter 16: Summarizing Your Data (PROC MEANS)."""

import itertools

from pyspark.sql import functions as F

from common import learn
from common.formats import value_format
from common.procs import means, means_output
from common.registry import program
from common.report import Output

out = Output("ch16")
SEL = ["n", "nmiss", "mean", "median", "min", "max"]
CHOL_GROUP = value_format("Chol_Group", "low -< 200 = 'Low' 200 - high = 'High'")


@program("16-1")
def program_16_1():
    """All numeric variables, default statistics."""
    df = learn.load("blood")
    num = [f.name for f in df.schema.fields if f.dataType.typeName() == "double"]
    stats = means(df, num)
    out.table(stats, "16-1", "PROC MEANS With All the Defaults")
    return {"means": stats}


@program("16-2")
def program_16_2():
    """Selected statistics with MAXDEC=1."""
    stats = means(learn.load("blood"), ["RBC", "WBC"], stats=SEL, maxdec=1)
    out.table(stats, "16-2", "Selected Statistics Using PROC MEANS")
    return {"means": stats}


@program("16-3")
def program_16_3():
    """BY Gender (the BY variable must be sorted; missing Gender is its own BY group)."""
    stats = means(learn.load("blood"), ["RBC", "WBC"], stats=SEL, by=["Gender"], maxdec=1, missing=True)
    out.table(stats, "16-3", "Adding a BY Statement to PROC MEANS")
    return {"means": stats}


@program("16-4")
def program_16_4():
    """CLASS Gender."""
    stats = means(learn.load("blood"), ["RBC", "WBC"], ["Gender"], stats=SEL, maxdec=1)
    out.table(stats, "16-4", "Using a CLASS Statement with PROC MEANS")
    return {"means": stats}


@program("16-5")
def program_16_5():
    """CLASS on a formatted numeric variable."""
    stats = means(
        learn.load("blood"),
        ["RBC", "WBC"],
        ["Chol"],
        stats=["n", "nmiss", "mean", "median"],
        maxdec=1,
        formats={"Chol": CHOL_GROUP},
    )
    out.table(stats, "16-5", "Using a CLASS Statement with PROC MEANS")
    return {"means": stats}


@program("16-6")
def program_16_6():
    """OUTPUT OUT= with named statistics."""
    df = means_output(learn.load("blood"), ["RBC", "WBC"], stats=[("mean", ["MeanRBC", "MeanWBC"])])
    out.print(df, "16-6", "Listing of My_Summary", noobs=True)
    return {"my_summary": df}


@program("16-7")
def program_16_7():
    """Several statistics in the output data set."""
    df = means_output(
        learn.load("blood"),
        ["RBC", "WBC"],
        stats=[
            ("mean", ["M_RBC", "M_WBC"]),
            ("n", ["N_RBC", "N_WBC"]),
            ("nmiss", ["Miss_RBC", "Miss_WBC"]),
            ("median", ["Med_RBC", "Med_WBC"]),
        ],
    )
    return {"many_stats": df}


@program("16-8")
def program_16_8():
    """AUTONAME."""
    df = means_output(
        learn.load("blood"),
        ["RBC", "WBC"],
        stats=[("mean", None), ("n", None), ("nmiss", None), ("median", None)],
        autoname=True,
    )
    return {"many_stats": df}


MEAN_N = [("mean", None), ("n", None)]


@program("16-9")
def program_16_9():
    """Output data set with BY Gender."""
    return {
        "by_gender": means_output(
            learn.load("blood"), ["RBC", "WBC"], by=["Gender"], stats=MEAN_N, autoname=True, missing=True
        )
    }


@program("16-10")
def program_16_10():
    """Output data set with CLASS Gender (_TYPE_ 0 and 1)."""
    return {"with_class": means_output(learn.load("blood"), ["RBC", "WBC"], ["Gender"], stats=MEAN_N, autoname=True)}


@program("16-11")
def program_16_11():
    """NWAY: only the highest _TYPE_."""
    return {
        "with_class": means_output(
            learn.load("blood"), ["RBC", "WBC"], ["Gender"], stats=MEAN_N, autoname=True, nway=True
        )
    }


@program("16-12")
def program_16_12():
    """Two CLASS variables (_TYPE_ 0-3)."""
    return {
        "summary": means_output(
            learn.load("blood"), ["RBC", "WBC"], ["Gender", "AgeGroup"], stats=MEAN_N, autoname=True
        )
    }


@program("16-13")
def program_16_13():
    """CHARTYPE: _TYPE_ as a string of 0s and 1s."""
    return {
        "summary": means_output(
            learn.load("blood"), ["RBC", "WBC"], ["Gender", "AgeGroup"], stats=MEAN_N, autoname=True, chartype=True
        )
    }


@program("16-14")
def program_16_14():
    """Select one _TYPE_ from the summary data set."""
    df = (
        means_output(
            learn.load("blood"), ["RBC", "WBC"], ["Gender", "AgeGroup"], stats=MEAN_N, autoname=True, chartype=True
        )
        .filter(F.col("_TYPE_") == "10")
        .drop("_FREQ_")
    )
    out.print(df, "16-14", "Statistics Broken Down by Gender", noobs=True)
    return {"summary": df}


@program("16-15")
def program_16_15():
    """Split the summary data set by _TYPE_."""
    s = means_output(
        learn.load("blood"), ["RBC", "WBC"], ["Gender", "AgeGroup"], stats=MEAN_N, autoname=True, chartype=True
    ).withColumnRenamed("_FREQ_", "Number")
    pick = lambda t: s.filter(F.col("_TYPE_") == t).drop("_TYPE_")  # noqa: E731
    return {
        "grand": pick("00").drop("Gender", "AgeGroup"),
        "by_age": pick("01").drop("Gender"),
        "by_gender": pick("10").drop("AgeGroup"),
        "cellmeans": pick("11"),
    }


@program("16-16")
def program_16_16():
    """Different statistics for different variables; DROP=_: removes _TYPE_ and _FREQ_."""
    df = means_output(
        learn.load("blood"),
        ["RBC", "WBC", "Chol"],
        ["Gender", "AgeGroup"],
        stats=[("mean", None), ("n", None), ("median", None)],
        autoname=True,
        nway=True,
    )
    df = df.select("Gender", "AgeGroup", "RBC_Mean", "WBC_Mean", "RBC_N", "WBC_N", "Chol_N", "Chol_Median")
    return {"summary": df}


@program("16-17")
def program_16_17():
    """PRINTALLTYPES: statistics for every combination of CLASS variables."""
    blood = learn.load("blood").dropna(subset=["Gender", "AgeGroup"])
    tables = {}
    classes = ["Gender", "AgeGroup"]
    for r in range(len(classes) + 1):
        for subset in itertools.combinations(classes, r):
            tables[" * ".join(subset) or "Overall"] = means(blood, ["RBC", "WBC"], list(subset))
    out.tables(list(tables.items()), "16-17", "Demonstrating the PRINTALLTYPES Option")
    return tables
