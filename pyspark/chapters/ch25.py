"""Chapter 25: Introducing the SAS Macro Language.

Macro variables become Python variables / f-strings and macros become functions with
parameters.  CALL SYMPUTX becomes collecting a value to the driver.
"""

import datetime as dt

import numpy as np
from pyspark.sql import functions as F

from common import learn
from common.procs import means, means_output
from common.registry import PARTIAL, program, skip
from common.report import Output
from common.session import get_spark

out = Output("ch25")
RNG_NOTE = "RAND('uniform') stream differs from SAS; NumPy generator used, values are not reproducible"
skip(__name__, "25-7", "Commented-out demonstration of an unresolved macro variable (&Prefix123)")
skip(__name__, "25-9", "Commented-out demonstration of a missing period after &libref")


@program("25-1")
def program_25_1():
    """Automatic macro variables &SYSDATE9 and &SYSTIME in a title."""
    now = dt.datetime.now()
    title = f"The Date is {now.strftime('%d%b%Y').upper()} - the Time is {now.strftime('%H:%M')}"
    df = learn.load("test_scores")
    out.print(df, "25-1", title, noobs=True)
    return {"title": title}


@program("25-2")
def program_25_2():
    """%LET variable list."""
    var_list = "RBC WBC Chol"
    stats = means(learn.load("blood"), var_list.split(), stats=["n", "mean", "min", "max"], maxdec=1)
    out.table(stats, "25-2", "Using a Macro Variable List")
    return {"means": stats}


@program("25-3", PARTIAL, RNG_NOTE)
def program_25_3(n: int = 3, seed: int | None = None):
    """%LET n = 3 in a DO loop."""
    rng = np.random.default_rng(seed)
    rows = [(float(s), float(np.ceil(100 * rng.uniform()))) for s in range(1, n + 1)]
    df = get_spark().createDataFrame(rows, "Subj double, x double")
    out.print(df, "25-3", f"Data Set with {n} Random Numbers", noobs=True)
    return {"generate": df}


def gen(n: int, start: int, end: int, seed: int | None = None, name: str = "25-4"):
    """%MACRO Gen(n, Start, End): n random integers from Start to End."""
    rng = np.random.default_rng(seed)
    rows = [(float(s), float(int(rng.uniform() * (end - start + 1) + start))) for s in range(1, n + 1)]
    df = get_spark().createDataFrame(rows, "Subj double, x double")
    out.print(
        df,
        name,
        [f"Randomly Generated Data Set with {n} Obs", f"Values are Integers from {start} to {end}"],
        noobs=True,
    )
    return df


@program("25-4", PARTIAL, RNG_NOTE)
def program_25_4():
    """Positional macro parameters: %Gen(4, 1, 100)."""
    return {"generate": gen(4, 1, 100)}


@program("25-5", PARTIAL, RNG_NOTE)
def program_25_5():
    """Keyword macro parameters: %Gen(n=4, Start=1, End=100)."""
    return {"generate": gen(n=4, start=1, end=100, name="25-5")}


def print_dsn(dsn: str, n: int = 10):
    """%MACRO Print(Dsn=, n=10)."""
    lib, _, name = dsn.rpartition(".")
    df = learn.load(name, lib.lower() or "learn").limit(n)
    out.print(df, f"25-6_{name.lower()}", [f"Listing of Data Set {dsn}", f"First {n} Observations"], noobs=True)
    return df


@program("25-6")
def program_25_6():
    """%Print(Dsn=Learn.Survey, n=5)."""
    return {"print": print_dsn("Learn.Survey", n=5)}


@program("25-8")
def program_25_8():
    """&prefix.123 resolves to abc123."""
    prefix = "abc"
    name = f"{prefix}123"
    df = get_spark().createDataFrame([(3.0,)], "x double")
    learn.save(df, name, "work")
    return {"name": name, name: df}


@program("25-10")
def program_25_10():
    """&libref..survey resolves to learn.survey."""
    libref = "learn"
    dsn = f"{libref}.survey"
    df = learn.load(dsn.split(".")[1], libref)
    out.print(df, "25-10", "Listing of SURVEY")
    return {"dsn": dsn, "survey": df}


@program("25-11")
def program_25_11():
    """CALL SYMPUTX of PROC MEANS results, then use them in a DATA step."""
    m = means_output(learn.load("blood"), ["RBC", "WBC"], stats=[("mean", None)], autoname=True).first()
    ave_rbc, ave_wbc = m["RBC_Mean"], m["WBC_Mean"]
    df = (
        learn.load("blood")
        .select("Subject", "RBC", "WBC")
        .limit(5)
        .withColumn("Per_RBC", F.col("RBC") / F.lit(ave_rbc))
        .withColumn("Per_WBC", F.col("WBC") / F.lit(ave_wbc))
    )
    out.print(df, "25-11", None, formats={"Per_RBC": "percent8.", "Per_WBC": "percent8."})
    return {"new": df, "AveRBC": ave_rbc, "AveWBC": ave_wbc}
