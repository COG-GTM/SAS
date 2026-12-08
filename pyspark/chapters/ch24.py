"""Chapter 24: Working with Multiple Observations per Subject (BY groups, FIRST./LAST., LAG)."""

from pyspark.sql import Window
from pyspark.sql import functions as F

from common import learn
from common.datastep import N, by_flags, drop_flags, lag, running_count, with_n
from common.procs import freq
from common.registry import program
from common.report import Output

out = Output("ch24")
VITALS = ["HR", "SBP", "DBP"]


@program("24-1")
def program_24_1():
    """FIRST. and LAST.: keep the last visit."""
    df = by_flags(with_n(learn.load("clinic").orderBy("ID", "VisitDate")), ["ID"])
    log = [
        f"ID={r.ID} VisitDate={r.VisitDate} First.ID={int(r.FIRST_ID)} Last.ID={int(r.LAST_ID)}"
        for r in df.orderBy(N).collect()
    ]
    out.text(log, "24-1_log", "PUT statement output")
    last = drop_flags(df.filter("LAST_ID").orderBy(N))
    return {"last": last, "log": log}


@program("24-2")
def program_24_2():
    """Count visits per patient (counter reset at FIRST.ID, output at LAST.ID)."""
    df = by_flags(with_n(learn.load("clinic").orderBy("ID", "VisitDate")), ["ID"]).withColumn(
        "N_visits", running_count(by="ID")
    )
    return {"count": drop_flags(df.filter("LAST_ID").orderBy(N))}


@program("24-3")
def program_24_3():
    """PROC FREQ OUT= data set of counts."""
    counts, _ = freq(learn.load("clinic"), "ID")
    counts = counts.select("ID", F.col("Frequency").alias("COUNT"), "Percent")
    return {"counts": counts}


@program("24-4")
def program_24_4():
    """Merge the counts back onto every observation."""
    counts = program_24_3()["counts"].select("ID", F.col("COUNT").alias("N_Visits"))
    clinic = with_n(learn.load("clinic"))
    df = clinic.join(counts, "ID", "left").orderBy(N).drop(N)
    return {"clinic": df}


def _multi_visit():
    df = by_flags(with_n(learn.load("clinic").orderBy("ID", "VisitDate")), ["ID"])
    return df.filter(~(F.col("FIRST_ID") & F.col("LAST_ID")))


@program("24-5")
def program_24_5():
    """Visit-to-visit differences with LAG (lag runs on every kept observation)."""
    df = _multi_visit()
    for v in VITALS:
        df = df.withColumn(f"Diff_{v}", F.col(v) - lag(v))
    return {"difference": drop_flags(df.filter(~F.col("FIRST_ID")).orderBy(N))}


@program("24-6")
def program_24_6():
    """Last minus first visit with LAG executed only on the first and last observations."""
    df = _multi_visit().filter(F.col("FIRST_ID") | F.col("LAST_ID"))
    for v in VITALS:
        df = df.withColumn(f"Diff_{v}", F.col(v) - lag(v))
    return {"first_last": drop_flags(df.filter("LAST_ID").orderBy(N))}


@program("24-7")
def program_24_7():
    """Last minus first visit with RETAINed first values."""
    df = _multi_visit()
    for v in VITALS:
        df = df.withColumn(f"First_{v}", F.first(v).over(Window.partitionBy("ID").orderBy(N)))
        df = df.withColumn(f"Diff_{v}", F.col(v) - F.col(f"First_{v}"))
    df = df.filter("LAST_ID").drop(*[f"First_{v}" for v in VITALS])
    return {"first_last": drop_flags(df.orderBy(N))}


@program("24-8")
def program_24_8():
    """Flag a patient whose SBP was ever above 140 (RETAIN reset at FIRST.ID)."""
    df = by_flags(with_n(learn.load("clinic")), ["ID"])
    w = Window.partitionBy("ID").orderBy(N).rowsBetween(Window.unboundedPreceding, Window.currentRow)
    df = df.withColumn(
        "HighBP", F.when(F.max(F.when(F.col("SBP") > 140, 1).otherwise(0)).over(w) == 1, "Yes").otherwise("No ")
    )
    return {"hypertension": drop_flags(df.filter("LAST_ID").orderBy(N))}
