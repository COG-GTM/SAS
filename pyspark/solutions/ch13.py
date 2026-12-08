"""Chapter 13 odd-numbered solutions."""

from pyspark.sql import functions as F
from pyspark.sql.types import NumericType

from common import learn
from common.datastep import varlist
from common.registry import solution
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("sol13")


@solution("13-1")
def solution_13_1():
    """Reverse a 1-5 scale with TRANSLATE over a character array."""
    df = learn.load("survey1")
    for q in varlist("Q", 1, 5):
        df = df.withColumn(q, F.translate(q, "12345", "54321"))
    out.print(df, "13-1", "List of SURVEY1 (rescaled)")
    return {"survey1": df}


@solution("13-3")
def solution_13_3():
    """999 -> missing for every numeric variable (_NUMERIC_)."""
    df = learn.load("nines")
    for f in df.schema.fields:
        if isinstance(f.dataType, NumericType):
            df = df.withColumn(f.name, F.when(F.col(f.name) != 999, F.col(f.name)))
    out.print(df, "13-3", "Listing of NONINES")
    return {"nonines": df}


@solution("13-5")
def solution_13_5():
    """_TEMPORARY_ array of passing scores."""
    pass_score = [65, 70, 60, 62, 68]
    df = datalines(
        get_spark(),
        "ID : $3. Score1-Score5",
        """
001   90 88 92 95 90
002   64 64 77 72 71
003   68 69 80 75 70
004   88 77 66 77 67
""",
    )
    passed = sum((F.when(F.col(f"Score{i + 1}") >= p, 1).otherwise(0) for i, p in enumerate(pass_score)), F.lit(0))
    df = df.withColumn("NumberPassed", passed.cast("double"))
    out.print(df, "13-5", "Listing of PASSING", id="ID")
    return {"passing": df}
