"""Chapter 25 odd-numbered solutions (macro language)."""

import datetime as dt

from pyspark.sql import functions as F

from common import learn
from common.procs import means_output
from common.registry import solution
from common.report import Output

out = Output("sol25")


@solution("25-1")
def solution_25_1():
    """&SYSDAY, &SYSDATE9 and &SYSTIME in a title."""
    now = dt.datetime.now()
    title = f"Listing produced on {now.strftime('%A')}, {now.strftime('%d%b%Y').upper()} at {now.strftime('%H:%M')}"
    df = learn.load("stocks").limit(5)
    out.print(df, "25-1", title, noobs=True)
    return {"title": title, "stocks": df}


def print_n(dsn: str, nobs: int):
    """%MACRO print_n(dsn, nobs)."""
    lib, _, name = dsn.rpartition(".")
    df = learn.load(name, lib.lower() or "learn").limit(nobs)
    out.print(df, f"25-3_{name.lower()}", f"Listing of the first {nobs} Observations from Data set {dsn}", noobs=True)
    return df


@solution("25-3")
def solution_25_3():
    """%print_n(learn.bicycles, 4)."""
    return {"print": print_n("learn.bicycles", 4)}


@solution("25-5")
def solution_25_5():
    """CALL SYMPUT of grand means, used to compute percentages."""
    fitness = learn.load("fitness")
    m = means_output(
        fitness, ["TimeMile", "RestPulse", "MaxPulse"], stats=[("mean", None)], autoname=True, nway=True
    ).first()
    grand = {"TimeMile": m["TimeMile_Mean"], "RestPulse": m["RestPulse_Mean"], "MaxPulse": m["MaxPulse_Mean"]}
    df = (
        fitness.withColumn("P_TimeMile", F.round(100 * F.col("TimeMile") / grand["TimeMile"]))
        .withColumn("P_RestPulse", F.round(100 * F.col("RestPulse") / grand["RestPulse"]))
        .withColumn("R_MaxPulse", F.round(100 * F.col("MaxPulse") / grand["MaxPulse"]))
    )
    out.print(df, "25-5", "Fitness Stats as a Percent of Mean", noobs=True)
    return {"compute_percents": df, "grand": grand}
