"""Chapter 9 odd-numbered solutions."""

from pyspark.sql import functions as F

from common import learn
from common.dates import date_literal, intck, intnx, mdy, weekday, yrdif
from common.formats import value_format
from common.procs import freq
from common.registry import solution
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("sol09")
DAYS = value_format("days", "1='Sun' 2='Mon' 3='Tue' 4='Wed' 5='Thu' 6='Fri' 7='Sat'")
MONTHS = value_format(
    "months",
    """1='Jan' 2='Feb' 3='Mar' 4='Apr' 5='May' 6='Jun' 7='Jul' 8='Aug'
                                   9='Sep' 10='Oct' 11='Nov' 12='Dec'""",
)


@solution("9-1")
def solution_9_1():
    """Dates and YRDIF(..., 'Actual')."""
    df = datalines(
        get_spark(),
        "@1 Subj $3. @4 DOB mmddyy10. @14 Visit date9.",
        """
00110/21/195011Nov2006
00201/02/195525May2005
00312/25/200525Dec2006
""",
    )
    df = df.withColumn("Age", yrdif("DOB", "Visit", "ACTUAL"))
    out.print(df, "9-1", "Listing of DATES", noobs=True, formats={"DOB": "date9.", "Visit": "date9."})
    return {"dates": df}


@solution("9-3")
def solution_9_3():
    """YEARCUTOFF=1910."""
    df = datalines(get_spark(), "@1 Date mmddyy8.", "01/01/11\n02/23/05\n03/15/15\n05/09/06\n", yearcutoff=1910)
    out.print(df, "9-3", "Listing of YEAR1910_2006", noobs=True, formats={"Date": "date9."})
    return {"year1910_2006": df}


@solution("9-5")
def solution_9_5():
    """WEEKDAY/MONTH/YEAR frequencies."""
    df = (
        learn.load("hosp")
        .select("AdmitDate")
        .withColumn("Day", weekday("AdmitDate"))
        .withColumn("Month", F.month("AdmitDate").cast("double"))
        .withColumn("Year", F.year("AdmitDate").cast("double"))
    )
    tables = {
        v: freq(df, v, fmt=f)[0].select(v, "Frequency") for v, f in (("Day", DAYS), ("Month", MONTHS), ("Year", None))
    }
    out.tables(list(tables.items()), "9-5", "Frequencies for Hospital Admissions")
    return {"freq": df, **tables}


@solution("9-7")
def solution_9_7():
    """WHERE with a date constant."""
    df = learn.load("hosp").filter(F.col("AdmitDate") <= F.lit(date_literal("15Jul2002")))
    out.print(df, "9-7", "Admissions before July 15, 2002")
    return {"hosp": df}


@solution("9-9")
def solution_9_9():
    """MDY with a substitute day for missing values."""
    df = datalines(get_spark(), "Day Month Year", "25 12 2005\n.  5  2002\n12 8     2006\n")
    df = df.withColumn("Date", mdy("Month", F.coalesce(F.col("Day"), F.lit(15.0)), "Year"))
    out.print(df, "9-9", "Listing of DATES", noobs=True, formats={"Date": "mmddyy10."})
    return {"dates": df}


@solution("9-11")
def solution_9_11():
    """INTCK('qtr', ...)."""
    df = learn.load("medical").withColumn("Quarters", intck("qtr", F.lit(date_literal("01Jan2006")), "VisitDate"))
    out.print(df, "9-11", "Listing of INTERVALS", noobs=True)
    return {"intervals": df}


@solution("9-13")
def solution_9_13():
    """INTNX('month', ..., 6, 'sameday')."""
    df = (
        learn.load("medical")
        .select("Patno", "VisitDate")
        .withColumn("Return", intnx("month", "VisitDate", 6, "sameday"))
    )
    out.print(
        df,
        "9-13",
        "Return Visits for Medical Patients",
        noobs=True,
        formats={"VisitDate": "worddate.", "Return": "worddate."},
    )
    return {"return": df}
