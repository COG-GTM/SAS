"""Chapter 8: Performing Iterative Processing: Looping.

DO loops that generate data without reading input have no DataFrame equivalent to
iterate over; they are written as Python loops (or ``spark.range``) that build the rows.
"""

from pyspark.sql import functions as F
from pyspark.sql import Window

from common import charts
from common.datastep import N, running_sum, with_n
from common.registry import program
from common.report import Output
from common.sas_input import datalines, infile
from common.session import get_spark

out = Output("ch08")
REVENUE = """
Mon $1,000
Tue $1,500
Wed  .
Thu $2,000
Fri $3,000
"""
DOLLAR8 = {"Revenue": "dollar8.", "Total": "dollar8."}
DOLLAR10 = {"Total": "dollar10.2"}
INTEREST = 0.0375


def _grades():
    df = infile(
        get_spark(),
        r"C:\books\learning\Grades.txt",
        "Age Gender Midterm Quiz FinalExam",
        missover=True,
        lengths={"Gender": 1, "Quiz": 2, "AgeGroup": 13},
    )
    return df.filter(F.col("Age").isNotNull())


def _with_grade(df):
    young = F.col("Age") <= 39
    return df.withColumn("AgeGroup", F.when(young, "Younger group").otherwise("Older group")).withColumn(
        "Grade",
        F.when(young, 0.4 * F.col("Midterm") + 0.6 * F.col("FinalExam")).otherwise(
            (F.col("Midterm") + F.col("FinalExam")) / 2
        ),
    )


@program("8-1")
def program_8_1():
    """Several IF statements for each condition."""
    df = _with_grade(_grades()).select("Gender", "Quiz", "AgeGroup", "Age", "Midterm", "FinalExam", "Grade")
    out.print(df, "8-1", "Listing of Grades", noobs=True)
    return {"grades": df}


@program("8-2")
def program_8_2():
    """DO groups after IF/ELSE IF."""
    df = _with_grade(_grades()).select("Gender", "Quiz", "AgeGroup", "Age", "Midterm", "FinalExam", "Grade")
    out.print(df, "8-2", "Listing of Grades", noobs=True)
    return {"grades": df}


@program("8-3")
def program_8_3():
    """``Total = Total + Revenue`` without RETAIN: Total is always missing."""
    df = (
        with_n(datalines(get_spark(), "Day : $3. Revenue : dollar6.", REVENUE))
        .withColumn("Total", F.lit(None).cast("double"))
        .drop(N)
    )
    out.print(df, "8-3", "Listing of Revenue", noobs=True, formats=DOLLAR8)
    return {"revenue": df}


@program("8-4")
def program_8_4():
    """RETAIN Total 0 with ``+``: one missing Revenue makes every later Total missing."""
    df = with_n(datalines(get_spark(), "Day : $3. Revenue : dollar6.", REVENUE))
    upto = Window.orderBy(N).rowsBetween(Window.unboundedPreceding, 0)
    seen_missing = F.max(F.col("Revenue").isNull().cast("int")).over(upto) == 1
    df = (
        df.select(F.lit(0.0).alias("Total"), "Day", "Revenue", N)
        .withColumn("Total", F.when(seen_missing, None).otherwise(running_sum("Revenue")))
        .orderBy(N)
        .drop(N)
    )
    out.print(df, "8-4", "Listing of Revenue", noobs=True, formats=DOLLAR8)
    return {"revenue": df}


@program("8-5")
def program_8_5():
    """RETAIN with a NOT MISSING test."""
    df = with_n(datalines(get_spark(), "Day : $3. Revenue : dollar6.", REVENUE)).select(
        F.lit(0.0).alias("Total"), "Day", "Revenue", N
    )
    df = df.withColumn("Total", running_sum(F.coalesce("Revenue", F.lit(0.0)))).orderBy(N).drop(N)
    out.print(df, "8-5", "Listing of Revenue", noobs=True, formats=DOLLAR8)
    return {"revenue": df}


@program("8-6")
def program_8_6():
    """Sum statement ``Total + Revenue;`` (retained, ignores missing values)."""
    df = (
        with_n(datalines(get_spark(), "Day : $3. Revenue : dollar6.", REVENUE))
        .withColumn("Total", running_sum(F.coalesce("Revenue", F.lit(0.0))))
        .orderBy(N)
        .drop(N)
    )
    return {"revenue": df}


@program("8-7")
def program_8_7():
    """Counting missing values with a sum statement."""
    df = with_n(datalines(get_spark(), "x", "2\n.\n7\n.\n"))
    df = df.withColumn("MissCounter", running_sum(F.col("x").isNull().cast("double"))).orderBy(N).drop(N)
    return {"test": df}


def _compound(years):
    total, year, rows = 100.0, 0.0, []
    for _ in range(years):
        year += 1
        total += INTEREST * total
        rows.append((INTEREST, total, year))
    return get_spark().createDataFrame(rows, "Interest double, Total double, Year double")


@program("8-8")
def program_8_8():
    """Three explicit OUTPUT statements."""
    df = _compound(3)
    out.print(df, "8-8", "Listing of Compound", noobs=True, formats=DOLLAR10)
    return {"compound": df}


@program("8-9")
def program_8_9():
    """Iterative DO loop."""
    df = _compound(3).select("Interest", "Total", "Year")
    out.print(df, "8-9", "Listing of Data Set Compound", noobs=True, formats=DOLLAR10)
    return {"compound": df}


@program("8-10")
def program_8_10():
    """Table of squares and square roots."""
    df = get_spark().range(1, 11).select(F.col("id").cast("double").alias("n"))
    df = df.withColumn("Square", F.col("n") * F.col("n")).withColumn("SquareRoot", F.sqrt("n"))
    out.print(df, "8-10", "Table of Squares and Square Roots", noobs=True)
    return {"table": df}


@program("8-11")
def program_8_11():
    """Plot an equation with PROC SGPLOT SERIES."""
    df = get_spark().range(0, 2001).select((F.lit(-10.0) + F.col("id") * 0.01).alias("X"))
    df = df.withColumn("Y", 2 * F.pow("X", 3) - 5 * F.pow("X", 2) + 15 * F.col("X") - 8)
    fig, _ = charts.series(df, "X", "Y", title="Plot of Y = 2*X**3  5*X**2 + 15*X -8")
    png = out.figure(fig, "8-11_series", "Plot of Y = 2*X**3  5*X**2 + 15*X -8")
    return {"equation": df, "png": png}


@program("8-12")
def program_8_12():
    """DO loop over character values with INPUT ... @."""
    tokens = "250 222 230 210 199\n166 183 123 129 234".split()
    rows, i = [], 0
    for group in ("Placebo", "Active"):
        for subj in range(1, 6):
            rows.append((group, float(subj), float(tokens[i])))
            i += 1
    df = get_spark().createDataFrame(rows, "Group string, Subj double, Score double")
    out.print(df, "8-12", "Listing of Data Set Easyway", noobs=True)
    return {"easyway": df}


def _double(start, cond, until=True, max_years=None, skip_le=None):
    total, year, rows = start, 0.0, []
    if not until and not cond(total):
        return rows
    while True:
        year += 1
        total = total + INTEREST * total
        if skip_le is None or total > skip_le:
            rows.append((INTEREST, total, year))
        if (until and cond(total)) or (not until and not cond(total)) or (max_years and year >= max_years):
            break
    return rows


def _double_df(rows, cols="Interest double, Total double, Year double"):
    return get_spark().createDataFrame(rows, cols)


@program("8-13")
def program_8_13():
    """DO UNTIL (tested at the bottom of the loop)."""
    df = _double_df(_double(100, lambda t: t >= 200))
    out.print(df, "8-13", "Listing of Double", noobs=True, formats=DOLLAR10)
    return {"double": df}


@program("8-14")
def program_8_14():
    """DO UNTIL always executes at least once."""
    df = _double_df(_double(300, lambda t: t > 200))
    out.print(df, "8-14", "Listing of Double", noobs=True, formats=DOLLAR10)
    return {"double": df}


@program("8-15")
def program_8_15():
    """DO WHILE (tested at the top of the loop)."""
    df = _double_df(_double(100, lambda t: t <= 200, until=False))
    out.print(df, "8-15", "Listing of Double", noobs=True, formats=DOLLAR10)
    return {"double": df}


@program("8-16")
def program_8_16():
    """DO WHILE whose condition is false at the start: no observations."""
    return {"double": _double_df(_double(300, lambda t: t < 200, until=False))}


@program("8-17")
def program_8_17():
    """Iterative DO combined with UNTIL."""
    return {"double": _double_df(_double(100, lambda t: t > 200, max_years=100))}


@program("8-18")
def program_8_18():
    """LEAVE statement."""
    return {"leave_it": _double_df(_double(100, lambda t: t >= 200, max_years=100))}


@program("8-19")
def program_8_19():
    """CONTINUE statement: skip the OUTPUT while Total <= 150."""
    df = _double_df(_double(100, lambda t: t >= 200, max_years=100, skip_le=150))
    out.print(df, "8-19", "Listing of Data Set Continue_on", noobs=True, formats=DOLLAR10)
    return {"continue_on": df}
