"""Chapter 3 odd-numbered solutions."""

from pyspark.sql import functions as F

from common.registry import solution
from common.report import Output
from common.sas_input import datalines, infile
from common.session import get_spark

out = Output("sol03")


@solution("3-1")
def solution_3_1():
    """List input from scores.txt and an average."""
    df = infile(get_spark(), r"c:\books\learning\scores.txt", "Gender : $1. English History Math Science")
    df = df.withColumn("Average", (F.col("English") + F.col("History") + F.col("Math") + F.col("Science")) / 4)
    out.print(df, "3-1", "Listing of SCORES", noobs=True)
    return {"scores": df}


@solution("3-3")
def solution_3_3():
    """DSD with DLM='$'."""
    df = infile(get_spark(), r"c:\books\learning\company.txt", "LastName $ EmpNo $ Salary", dsd=True, dlm="$")
    out.print(df, "3-3", "Listing of COMPANY", noobs=True, formats={"Salary": "dollar10."})
    return {"company": df}


@solution("3-5")
def solution_3_5():
    """Computed polynomial."""
    df = datalines(get_spark(), "X Y", "1 2\n3 5\n5 9\n9 11\n")
    df = df.withColumn("Z", 100 + 50 * F.col("X") + 2 * F.col("X") ** 2 - 25 * F.col("Y") + F.col("Y") ** 2)
    out.print(df, "3-5", "Listing of TESTDATA", noobs=True)
    return {"testdata": df}


@solution("3-7")
def solution_3_7():
    """Column input."""
    df = infile(
        get_spark(),
        r"c:\books\learning\geocaching.txt",
        "GeoName $ 1-20 LongDeg 21-22 LongMin 23-28 LatDeg 29-30 LatMin 31-36",
        pad=True,
    )
    out.print(df, "3-7", "Listing of CACHE", noobs=True)
    return {"cache": df}


@solution("3-9")
def solution_3_9():
    """Formatted input."""
    df = infile(
        get_spark(),
        r"c:\books\learning\geocaching.txt",
        "@1 GeoName $20. @21 LongDeg 2. @23 LongMin 6. @29 LatDeg 2. @31 LatMin 6.",
        pad=True,
    )
    return {"cache": df}


@solution("3-11")
def solution_3_11():
    """CSV with an INFORMAT statement (DSD MISSOVER)."""
    df = infile(
        get_spark(),
        r"c:\books\learning\employee.csv",
        "ID : $3. Name : $20. Depart : $8. DateHire : mmddyy10. Salary : dollar8.",
        dsd=True,
        missover=True,
    )
    out.print(df, "3-11", "Listing of EMPLOY", noobs=True, formats={"DateHire": "date9."})
    return {"employ": df}
