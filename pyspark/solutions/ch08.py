"""Chapter 8 odd-numbered solutions."""

from pyspark.sql import functions as F

from common import charts
from common.datastep import N, running_count, with_n
from common.registry import solution
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("sol08")


@solution("8-1")
def solution_8_1():
    """Nested IF-THEN/DO groups."""
    vitals = datalines(
        get_spark(),
        "ID : $3. Age Pulse SBP DBP",
        """
001 23 68 120 80
002 55 72 188 96
003 78 82 200 100
004 18 58 110 70
005 43 52 120 82
006 37 74 150 98
007  . 82 140 100
""",
    )
    age = F.col("Age")
    young = (age < 50) & age.isNotNull()
    old = age >= 50
    pulse = F.when(young, F.when(F.col("Pulse") < 70, "Low").otherwise("High")).when(
        old, F.when(F.col("Pulse") < 74, "Low").otherwise("High")
    )
    sbp = F.when(young | old, F.when(F.col("SBP") < 140, "Low").otherwise("High"))
    df = vitals.withColumn("PulseGroup", pulse).withColumn("SBPGroup", sbp)
    out.print(df, "8-1", "Listing of NEWVITALS", noobs=True)
    return {"vitals": vitals, "newvitals": df}


@solution("8-3")
def solution_8_3():
    """Sum statement as a subject counter."""
    df = with_n(datalines(get_spark(), "Score1-Score3", "90 88 92\n75 76 88\n88 82 91\n72 68 70\n"))
    df = df.withColumn("Subj", running_count()).orderBy(N).drop(N)
    out.print(df, "8-3", "Listing of TEST", noobs=True)
    return {"test": df}


@solution("8-5")
def solution_8_5():
    """DO loop generating logs."""
    df = get_spark().range(1, 21).select(F.col("id").cast("double").alias("N")).withColumn("LogN", F.log("N"))
    out.print(df, "8-5", "Listing of LOGS", noobs=True)
    return {"logs": df}


@solution("8-7")
def solution_8_7():
    """Plot a quadratic with a SERIES plot."""
    xs = [round(i * 0.1, 10) for i in range(101)]
    df = get_spark().createDataFrame([(x, 3 * x**2 - 5 * x + 10) for x in xs], "x double, y double")
    fig, data = charts.series(df, "x", "y", title="Problem 7")
    return {"plotit": df, "png": out.figure(fig, "8-7_series", "Problem 7")}


@solution("8-9")
def solution_8_9():
    """DO over a list of character values with INPUT @."""
    days = ["Mon", "Tues", "Wed", "Thu", "Fri", "Sat", "Sun"]
    temps = [70, 72, 74, 76, 77, 78, 85]
    df = get_spark().createDataFrame([(d, float(t)) for d, t in zip(days, temps)], "Day string, Temp double")
    out.print(df, "8-9", "Listing of TEMPERATURES", noobs=True)
    return {"temperatures": df}


TEMPS = """80 81 82 83 84 84 87 88 89 89
91 93 93 95 96 97 99 95 92 90 88
86 84 80 78 76 77 78
80 81 82 82 86
88 90 92 92 93 96 94 92 90
88 84 82 78 76 74"""


@solution("8-11")
def solution_8_11():
    """Nested DO loops reading 48 values with INPUT @ (records flow across lines)."""
    values = [float(v) for v in TEMPS.split()]
    rows = [
        (city, float(hour), values[i * 24 + hour - 1])
        for i, city in enumerate(["Dallas", "Houston"])
        for hour in range(1, 25)
    ]
    df = get_spark().createDataFrame(rows, "City string, Hour double, Temp double")
    out.print(df, "8-11", "Temperatures in Dallas and Houston")
    return {"temperature": df}


@solution("8-13")
def solution_8_13():
    """DO UNTIL with nested quarterly compounding."""
    rows, amount, year = [], 0.0, 1
    while year <= 999:
        amount += 1000
        for quarter in range(1, 5):
            amount += amount * (0.0425 / 4)
            rows.append((float(year), amount, float(quarter)))
        if amount >= 30000:
            break
        year += 1
    df = get_spark().createDataFrame(rows, "Year double, Amount double, Quarter double")
    out.print(df, "8-13", "Listing of MONEY", formats={"Amount": "dollar10."})
    return {"money": df}
