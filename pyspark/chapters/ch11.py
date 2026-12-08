"""Chapter 11: Working with Numeric Functions."""

import numpy as np
from pyspark.sql import Window
from pyspark.sql import functions as F

from common import learn
from common.datastep import N, dif, lag, running_sum, sas_max, sas_mean, sas_min, sas_n, sas_sum, varlist, with_n
from common.formats import put_col, value_format
from common.procs import surveyselect
from common.registry import PARTIAL, program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark
from datasets.create_datasets import work

out = Output("ch11")
TEMPS = "1 60\n2 62\n3 65\n4 70\n"
QUIZZES = """
001 80 70 90 100 88 90 90 51
002 80 70 90 100 88 90 . .
003 60 60 70 70 70 70 80 .
"""
Q = varlist("Quiz", 1, 8)


def _largest(cols):
    """Non-missing values of ``cols`` in descending order (LARGEST(k, of ...) is element k)."""
    return F.sort_array(F.filter(F.array(*[F.col(c) for c in cols]), lambda x: x.isNotNull()), asc=False)


@program("11-1")
def program_11_1():
    """INT, ROUND and CEIL."""
    return {"truncate": work("truncate")}


def _test_miss(df):
    df = with_n(df)
    df = (
        df.withColumn("MissGender", running_sum(F.col("Gender").isNull().cast("double")))
        .withColumn("MissWBC", running_sum(F.col("WBC").isNull().cast("double") + F.col("RBC").isNull().cast("double")))
        .withColumn(
            "Level", F.when(F.col("Chol").isNotNull() & (F.col("Chol") < 200), "Low").when(F.col("Chol") >= 200, "High")
        )
    )
    return df.orderBy(N).drop(N)


@program("11-2")
def program_11_2():
    """Testing for missing values with ``= ' '`` / ``= .`` (the RBC test adds to MissWBC, as in the book)."""
    return {"test_miss": _test_miss(learn.load("blood"))}


@program("11-3")
def program_11_3():
    """The same with the MISSING function."""
    return {"test_miss": _test_miss(learn.load("blood"))}


@program("11-4")
def program_11_4():
    """N, MEAN, MAX and MIN of a variable list."""
    qs = varlist("Q", 1, 10)
    df = datalines(
        get_spark(),
        "ID $ Q1-Q10",
        """
001 4 1 3 9 1 2 3 5 . 3
002 3 5 4 2 . . . 2 4 .
003 9 8 7 6 5 4 3 2 1 5
""",
    )
    df = (
        df.withColumn("Score", F.when(sas_n(*qs) >= 7, sas_mean(*qs)))
        .withColumn("MaxScore", sas_max(*qs))
        .withColumn("MinScore", sas_min(*qs))
    )
    return {"psych": df}


@program("11-5")
def program_11_5():
    """Sum of the three largest values (LARGEST)."""
    qs = varlist("Q", 1, 10)
    psych = program_11_4()["psych"].select("ID", *qs)
    big = _largest(qs)
    return {"three_large": psych.withColumn("SumThree", sas_sum(big[0], big[1], big[2]))}


@program("11-6")
def program_11_6():
    """SUM(0, of ...) so the total is never missing."""
    cols = varlist("Pay", 1, 12) + varlist("Extra", 1, 12)
    return {"sum": learn.load("endofyear").withColumn("Total", sas_sum(F.lit(0.0), *cols))}


@program("11-7")
def program_11_7():
    """ABS, SQRT, EXP and LOG (invalid arguments give missing values)."""
    df = datalines(get_spark(), "x @@", "2 -2 10 100\n")
    x = F.col("x")
    df = (
        df.withColumn("Absolute", F.abs(x))
        .withColumn("Square", F.when(x >= 0, F.sqrt(x)))
        .withColumn("Exponent", F.exp(x))
        .withColumn("Natural", F.when(x > 0, F.log(x)))
    )
    return {"math": df}


@program("11-8")
def program_11_8():
    """CONSTANT('pi'), CONSTANT('e') and CONSTANT('exactint', n)."""
    row = {"Pi": float(np.pi), "e": float(np.e)}
    row.update({f"Integer{n}": float(2 ** (8 * n - 11)) for n in range(3, 9)})
    return {"constants": get_spark().createDataFrame([row])}


def _uniform(seed=None):
    rng = np.random.default_rng(seed)
    return get_spark().createDataFrame([(float(i), float(rng.random())) for i in range(1, 11)], "i double, X double")


@program("11-9", PARTIAL, "Random numbers come from NumPy, not the SAS Mersenne-Twister stream")
def program_11_9():
    """RAND('uniform') without a seed."""
    return {"uniform": _uniform()}


@program("11-10", PARTIAL, "Seeded NumPy stream (seed 1234567); values differ from SAS")
def program_11_10():
    """CALL STREAMINIT for a repeatable stream."""
    return {"uniform": _uniform(1234567)}


@program("11-11", PARTIAL, "Spark rand() selects different rows than SAS RAND")
def program_11_11():
    """Random ~10% subset."""
    return {"subset": learn.load("blood").filter(F.rand(11) <= 0.1)}


@program("11-12", PARTIAL, "Spark RNG: same sample size as SAS, different rows")
def program_11_12():
    """PROC SURVEYSELECT METHOD=SRS SAMPSIZE=100."""
    return {"subset": surveyselect(learn.load("blood"), n=100, seed=12)}


@program("11-13")
def program_11_13():
    """Character to numeric with INPUT."""
    df = learn.load("chars")
    df = df.select(
        F.col("Height").cast("double").alias("Height"),
        F.col("Weight").cast("double").alias("Weight"),
        F.to_date("Date", "M/d/yyyy").alias("Date"),
    )
    return {"nums": df}


AGEFMT = value_format("Agefmt", "low-<20 = 'Group One' 20-<40 = 'Group Two' 40-high = 'Group Three'")


@program("11-14")
def program_11_14():
    """Numeric to character with PUT."""
    df = learn.load("numeric")
    df = (
        df.withColumn("Char_Date", put_col("Date", "date9."))
        .withColumn("AgeGroup", AGEFMT.col("Age"))
        .withColumn("Char_Cost", put_col("Cost", "dollar10."))
        .drop("Date", "Cost")
    )
    return {"convert": df}


@program("11-15")
def program_11_15():
    """LAG and LAG2."""
    df = (
        with_n(datalines(get_spark(), "Time Temperature", TEMPS))
        .withColumn("Prev_Temp", lag("Temperature"))
        .withColumn("Two_Back", lag("Temperature", 2))
    )
    return {"look_back": df.orderBy(N).drop(N)}


@program("11-16")
def program_11_16():
    """LAG executed conditionally returns the value from the previous *execution*."""
    df = with_n(datalines(get_spark(), "X @@", "9 8 7 1 2 12\n"))
    cond = F.col("X") >= 5
    w = Window.partitionBy(cond).orderBy(N)
    df = df.withColumn("Last_X", F.when(cond, F.lag("X").over(w)))
    return {"laggard": df.orderBy(N).drop(N)}


@program("11-17")
def program_11_17():
    """Difference from the previous value with LAG."""
    df = with_n(datalines(get_spark(), "Time Temperature", TEMPS)).withColumn(
        "Diff_Temp", F.col("Temperature") - lag("Temperature")
    )
    return {"diff": df.orderBy(N).drop(N)}


@program("11-18")
def program_11_18():
    """DIF function."""
    return {
        "diff": with_n(datalines(get_spark(), "Time Temperature", TEMPS))
        .withColumn("Diff_Temp", dif("Temperature"))
        .orderBy(N)
        .drop(N)
    }


@program("11-19")
def program_11_19():
    """Mean of the six largest of eight quizzes when at least seven were taken."""
    df = datalines(get_spark(), "ID $ Quiz1-Quiz8", QUIZZES)
    big = _largest(Q)
    df = df.withColumn("Quiz_Score", F.when(sas_n(*Q) >= 7, sas_mean(*[big[i] for i in range(6)])))
    return {"quizzes": df}


@program("11-20")
def program_11_20():
    """CALL SORTN, then the mean of the six highest."""
    df = datalines(get_spark(), "ID $ Quiz1-Quiz8", QUIZZES)
    sorted_ = F.sort_array(F.array(*[F.col(c) for c in Q]))  # missing values sort first, as in SORTN
    df = df.select("ID", *[sorted_[i].alias(c) for i, c in enumerate(Q)])
    df = df.withColumn("Quiz_Score", F.when(sas_n(*Q) >= 7, sas_mean(*Q[2:])))
    return {"quizzes": df}
