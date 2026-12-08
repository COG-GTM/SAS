"""Chapter 11 odd-numbered solutions."""

import math

import numpy as np
from pyspark.sql import functions as F

from common import charts, learn
from common.datastep import N, lag, sas_mean, sas_n, sas_round, varlist, with_n
from common.formats import put_col
from common.procs import freq
from common.registry import PARTIAL, solution
from common.report import Output
from common.session import get_spark

out = Output("sol11")


@solution("11-1")
def solution_11_1():
    """BMI with ROUND and INT."""
    bmi = (F.col("Weight") / 2.2) / (F.col("Height") * 0.0254) ** 2
    df = (
        learn.load("health")
        .withColumn("BMI", bmi)
        .withColumn("BMIRound", sas_round("BMI"))
        .withColumn("BMIRound_tenth", sas_round("BMI", 0.1))
        .withColumn("BMIGroup", sas_round("BMI", 5))
        .withColumn("BMITrunc", F.when(F.col("BMI") >= 0, F.floor("BMI")).otherwise(F.ceil("BMI")).cast("double"))
    )
    out.print(df, "11-1", "Listing of HEALTH", noobs=True)
    return {"health": df}


@solution("11-3")
def solution_11_3():
    """CALL MISSING for several variables."""
    df = learn.load("blood")
    for c in ("Gender", "RBC", "Chol"):
        df = df.withColumn(c, F.when(F.col("WBC").isNull(), F.lit(None)).otherwise(F.col(c)))
    out.print(df, "11-3", "Listing of MISS_BLOOD", noobs=True)
    return {"miss_blood": df}


@solution("11-5")
def solution_11_5():
    """LARGEST, N and MEAN over variable lists."""
    scores, ques = varlist("Score", 1, 5), varlist("Ques", 1, 10)
    top = F.slice(F.sort_array(F.filter(F.array(*scores), lambda x: x.isNotNull()), asc=False), 1, 3)
    df = learn.load("psych")
    df = (
        df.withColumn("ScoreAve", F.when(sas_n(*scores) >= 3, F.aggregate(top, F.lit(0.0), lambda a, x: a + x) / 3))
        .withColumn("QuesAve", F.when(sas_n(*ques) >= 7, sas_mean(*ques)))
        .withColumn("Composit", F.col("ScoreAve") + 10 * F.col("QuesAve"))
        .select("ID", "ScoreAve", "QuesAve", "Composit")
    )
    out.print(df, "11-5", "Listing of PSYCHSCORE", noobs=True)
    return {"psychscore": df}


@solution("11-7")
def solution_11_7():
    """ABS, EXP, CONSTANT('pi'); PUT _ALL_."""
    x, y, z = 10, 20, -30
    values = {
        "x": x,
        "y": y,
        "z": z,
        "AbsZ": abs(z),
        "ExpX": round(math.exp(x), 3),
        "Circumference": round(2 * math.pi * y, 3),
    }
    line = " ".join(f"{k}={v:g}" if isinstance(v, int) else f"{k}={v}" for k, v in values.items())
    return {"values": values, "log": line + " _ERROR_=0 _N_=1"}


@solution("11-9", PARTIAL, "RAND('uniform') stream differs from SAS; NumPy generator used")
def solution_11_9(seed: int = 0):
    """Random Gender (40% female) and Age 10-60."""
    rng = np.random.default_rng(seed)
    rows = [
        (float(s), "Female" if rng.uniform() <= 0.4 else "Male", float(9 + math.ceil(rng.uniform() * 51)))
        for s in range(1, 101)
    ]
    df = get_spark().createDataFrame(rows, "Subj double, Gender string, Age double")
    t, _ = freq(df, "Gender")
    out.table(t.drop("CumFrequency", "CumPercent"), "11-9", "Frequencies")
    return {"fake": df, "freq": t}


@solution("11-11")
def solution_11_11():
    """INPUT and PUT conversions (8., SSN11., Z5.)."""
    df = learn.load("char_num").select(
        F.col("Age").cast("double").alias("Age"),
        F.col("Weight").cast("double").alias("Weight"),
        put_col("SS", "ssn11.").alias("SS"),
        put_col("Zip", "z5.").alias("Zip"),
    )
    out.print(df, "11-11", "Listing of CONVERT", noobs=True)
    return {"convert": df}


@solution("11-13")
def solution_11_13():
    """Three-day moving average with LAG/LAG2, plotted."""
    df = with_n(learn.load("stocks"))
    df = (
        df.withColumn("Price1", lag("Price"))
        .withColumn("Price2", lag("Price", 2))
        .withColumn("Average", sas_mean("Price", "Price1", "Price2"))
        .orderBy(N)
        .drop(N)
    )
    pdf = df.toPandas()
    t = "Plot of Price and Moving Average"
    fig, ax = charts.new(t, "Date", "Price")
    ax.plot(pdf["Date"], pdf["Price"], label="Price", color=charts.COLORS[0])
    ax.plot(pdf["Date"], pdf["Average"], label="Average", color=charts.COLORS[1])
    ax.legend()
    fig.autofmt_xdate()
    return {"smooth": df, "png": out.figure(fig, "11-13_series", t)}
