"""Chapter 7: Performing Conditional Processing.

SAS treats a missing numeric value as smaller than every number, so ``Age lt 20`` is
true when Age is missing.  Spark comparisons with NULL are NULL, so the ports spell the
missing case out where it matters (7-1).
"""

from pyspark.sql import functions as F

from common import learn
from common.registry import program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("ch07")

GRADES = """
21 M 80 B- 82
.  F 90 A  93
35 M 87 B+ 85
48 F  . .  76
59 F 95 A+ 97
15 M 88 .  93
67 F 97 A  91
.  M 62 F  67
35 F 77 C- 77
49 M 59 C  81
"""


def _else_if_agegroup(age):
    return (
        F.when(age.isNull(), F.lit(None))
        .when(age < 20, 1.0)
        .when(age < 40, 2.0)
        .when(age < 60, 3.0)
        .when(age >= 60, 4.0)
    )


@program("7-1")
def program_7_1():
    """Independent IF statements (missing Age falls into AgeGroup 1)."""
    df = datalines(get_spark(), "Age Gender Midterm Quiz FinalExam", GRADES, lengths={"Gender": 1, "Quiz": 2})
    age = F.col("Age")
    lt = lambda v: age.isNull() | (age < v)  # noqa: E731  SAS ordering of missing values
    group = F.lit(None).cast("double")
    for cond, val in [(lt(20), 1.0), ((age >= 20) & lt(40), 2.0), ((age >= 40) & lt(60), 3.0), (age >= 60, 4.0)]:
        group = F.when(F.coalesce(cond, F.lit(False)), val).otherwise(group)
    df = df.withColumn("AgeGroup", group)
    out.print(df, "7-1", "Listing of Conditional", noobs=True)
    return {"conditional": df}


@program("7-2")
def program_7_2():
    """ELSE IF with an explicit NOT MISSING test."""
    df = datalines(get_spark(), "Age Gender Midterm Quiz FinalExam", GRADES, lengths={"Gender": 1, "Quiz": 2})
    age = F.col("Age")
    df = df.withColumn(
        "AgeGroup",
        F.when(age.isNotNull() & (age < 20), 1.0)
        .when((age >= 20) & (age < 40), 2.0)
        .when((age >= 40) & (age < 60), 3.0)
        .when(age >= 60, 4.0),
    )
    out.print(df, "7-2", "Listing of Conditional", noobs=True)
    return {"conditional": df}


@program("7-3")
def program_7_3():
    """Test for missing first, then a chain of ELSE IFs."""
    df = datalines(
        get_spark(), "Age Gender Midterm Quiz FinalExam", GRADES, lengths={"Gender": 1, "Quiz": 2}
    ).withColumn("AgeGroup", _else_if_agegroup(F.col("Age")).cast("double"))
    out.print(df, "7-3", "Listing of Conditional", noobs=True)
    return {"conditional": df}


@program("7-4")
def program_7_4():
    """Subsetting IF."""
    df = datalines(get_spark(), "Age Gender Midterm Quiz FinalExam", GRADES, lengths={"Gender": 1, "Quiz": 2}).filter(
        F.col("Gender") == "F"
    )
    out.print(df, "7-4", "Listing of Conditional", noobs=True)
    return {"females": df}


@program("7-5")
def program_7_5():
    """SELECT / WHEN groups."""
    df = datalines(
        get_spark(), "Age Gender Midterm Quiz FinalExam", GRADES, lengths={"Gender": 1, "Quiz": 2}
    ).withColumn("AgeGroup", _else_if_agegroup(F.col("Age")).cast("double"))
    out.print(df, "7-5", "Listing of Conditional", noobs=True)
    return {"conditional": df}


@program("7-6")
def program_7_6():
    """Boolean WHERE expression in PROC PRINT."""
    df = learn.load("medical").filter(
        (F.col("Clinic") == "HMC") & (F.col("DX").isin("7", "9") | (F.col("Weight") > 180))
    )
    df = df.select("Patno", "Clinic", "DX", "Weight", "VisitDate")
    out.print(
        df, "7-6", "Example of Boolan Expressions", id="Patno", var=["Patno", "Clinic", "DX", "Weight", "VisitDate"]
    )
    return {"medical": df}


@program("7-7")
def program_7_7():
    """``X = 3 or 4`` is always true (4 is a true value)."""
    df = datalines(get_spark(), "X", "3\n7\n.\n")
    df = df.withColumn("Match", F.when((F.col("X") == 3) | F.lit(True), "Yes").otherwise("No"))
    out.print(df, "7-7", "Listing of Believe_it_or_Not", noobs=True)
    return {"believe_it_or_not": df}


@program("7-8")
def program_7_8():
    """WHERE statement in a DATA step (Conditional from 7-5)."""
    return {"females": program_7_5()["conditional"].filter(F.col("Gender") == "F")}
