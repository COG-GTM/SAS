"""Chapter 7 odd-numbered solutions."""

from pyspark.sql import functions as F

from common import learn
from common.registry import solution
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("sol07")


@solution("7-1")
def solution_7_1():
    """IF/ELSE IF chains (unmatched conditions leave missing values)."""
    df = datalines(
        get_spark(),
        "Age Quiz : $1. Midterm Final",
        """
12 A 92 95
12 B 88 88
13 C 78 75
13 A 92 93
12 F 55 62
13 B 88 82
""",
    )
    grade = F.when(F.col("Age") == 12, 6.0).when(F.col("Age") == 13, 9.0)
    quiz = F.col("Quiz")
    qg = (
        F.when(quiz == "A", 95.0)
        .when(quiz == "B", 85.0)
        .when(quiz == "C", 75.0)
        .when(quiz == "D", 70.0)
        .when(quiz == "F", 65.0)
    )
    df = (
        df.withColumn("Grade", grade)
        .withColumn("QuizGrade", qg)
        .withColumn("CourseGrade", 0.2 * F.col("QuizGrade") + 0.3 * F.col("Midterm") + 0.5 * F.col("Final"))
    )
    out.print(df, "7-1", "Listing of SCHOOL", noobs=True)
    return {"school": df}


@solution("7-3")
def solution_7_3():
    """WHERE with OR and with IN."""
    sales = learn.load("sales")
    a = sales.filter((F.col("EmpID") == "9888") | (F.col("EmpID") == "0177"))
    b = sales.filter(F.col("EmpID").isin("9888", "0177"))
    out.print(a, "7-3", "Selected Employees from SALES")
    return {"or": a, "in": b}


@solution("7-5")
def solution_7_5():
    """SELECT/WHEN groups."""
    chol = F.col("Chol")
    df = learn.load("blood").withColumn(
        "CholGroup",
        F.when(chol.isNull(), F.lit(None)).when(chol <= 110, "Low").when(chol <= 140, "Medium").otherwise("High"),
    )
    out.print(df, "7-5", "Listing of BLOOD", noobs=True)
    return {"blood": df}


@solution("7-7")
def solution_7_7():
    """AND binds tighter than OR."""
    m, cost = F.col("Model"), F.col("UnitCost")
    df = learn.load("bicycles").filter(((m == "Road Bike") & (cost > 2500)) | ((m == "Hybrid") & (cost > 660)))
    out.print(df, "7-7", "Selected Observations from BIBYCLES", noobs=True)
    return {"bicycles": df}
