"""Chapter 9: Working with Dates."""

import datetime as dt

from pyspark.sql import functions as F

from common import charts, learn
from common.dates import intck, intnx, mdy, weekday, yrdif
from common.registry import program
from common.report import Output
from common.sas_input import infile
from common.session import get_spark

out = Output("ch09")


def _four_dates():
    return infile(
        get_spark(),
        r"C:\books\learning\Dates.txt",
        "@1 Subject $3. @5 DOB mmddyy10. @16 VisitDate mmddyy8. @26 TwoDigit mmddyy8. @34 LastDate date9.",
        truncover=True,
    )


@program("9-1")
def program_9_1():
    """Reading dates with date informats."""
    return {"four_dates": _four_dates()}


@program("9-2")
def program_9_2():
    """Date formats (DATE9. and MMDDYY10.)."""
    df = _four_dates()
    out.print(
        df,
        "9-2",
        "Four_Dates",
        formats={"DOB": "date9.", "VisitDate": "date9.", "TwoDigit": "mmddyy10.", "LastDate": "mmddyy10."},
    )
    return {"four_dates": df}


@program("9-3")
def program_9_3():
    """Age with YRDIF."""
    df = _four_dates().withColumn("Age", yrdif("DOB", "VisitDate"))
    out.print(df, "9-3", "Listing of Ages", noobs=True)
    return {"ages": df}


@program("9-4")
def program_9_4():
    """Age as of a date constant."""
    df = _four_dates().withColumn("Age", yrdif("DOB", F.lit(dt.date(2017, 1, 1))))
    out.print(df, "9-4", "Listing of Ages", formats={"Age": "5.1"})
    return {"ages": df}


@program("9-5")
def program_9_5():
    """Age as of TODAY()."""
    return {"ages": _four_dates().withColumn("Age", yrdif("DOB", F.current_date()))}


@program("9-6")
def program_9_6():
    """WEEKDAY, DAY, MONTH and YEAR functions."""
    df = (
        _four_dates()
        .withColumn("Day", weekday("DOB"))
        .withColumn("DayOfMonth", F.dayofmonth("DOB").cast("double"))
        .withColumn("Month", F.month("DOB").cast("double"))
        .withColumn("Year", F.year("DOB").cast("double"))
    )
    out.print(df, "9-6", "Listing of Extract", noobs=True, var=["DOB", "Day", "DayOfMonth", "Month", "Year"])
    return {"extract": df}


@program("9-7")
def program_9_7():
    """MDY function."""
    return {"mdy_example": learn.load("month_day_year").withColumn("Date", mdy("Month", "Day", "Year"))}


@program("9-8")
def program_9_8():
    """Substitute the 15th for a missing day."""
    df = learn.load("month_day_year").withColumn(
        "Date", F.when(F.col("Day").isNull(), mdy("Month", F.lit(15), "Year")).otherwise(mdy("Month", "Day", "Year"))
    )
    return {"substitute": df}


@program("9-9")
def program_9_9():
    """INTCK by quarter and a VBAR chart of admissions."""
    df = (
        learn.load("hosp")
        .select("AdmitDate")
        .filter(F.col("AdmitDate").between(dt.date(2003, 1, 1), dt.date(2006, 6, 30)))
        .withColumn("Quarter", intck("qtr", F.lit(dt.date(2002, 12, 31)), "AdmitDate"))
    )
    title = "Admissions from January 1, 2003 to June 30, 2006"
    fig, counts = charts.bar(df, "Quarter", title=title)
    png = out.figure(fig, "9-9_vbar", title)
    return {"frequency": df, "counts": counts, "png": png}


@program("9-10")
def program_9_10():
    """INTNX: six months later, aligned to the start of the month."""
    return {"followup": learn.load("hosp_discharge").withColumn("FollowDate", intnx("month", "Discharge", 6))}


@program("9-11")
def program_9_11():
    """INTNX with SAMEDAY alignment."""
    df = learn.load("hosp_discharge").withColumn("FollowDate", intnx("month", "Discharge", 6, "sameday"))
    out.print(
        df, "9-11", "Listing of Data Set Follow-Up", noobs=True, formats={"Discharge": "date9.", "FollowDate": "date9."}
    )
    return {"followup": df}
