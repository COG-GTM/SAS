"""Chapter 13: Working with Arrays.

SAS arrays are lists of column names; the DO loop over the array becomes a Python loop
that builds one column expression per element.
"""

from pyspark.sql import functions as F

from common import learn
from common.datastep import varlist
from common.registry import program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark
from pyspark.sql import types as T

out = Output("ch13")
KEY = list("ABCDEEDCBA")
ANSWERS = """
123 ABCDEDDDCA
126 ABCDEEDCBA
129 DBCBCEDDEB
"""


def _set_999_missing(df, cols):
    for c in cols:
        df = df.withColumn(c, F.when(F.col(c) != 999, F.col(c)))
    return df


@program("13-1")
def program_13_1():
    """Replace 999 with missing, one IF per variable."""
    return {"new": _set_999_missing(learn.load("spss"), ["Height", "Weight", "Age"])}


@program("13-2")
def program_13_2():
    """The same with an array and a DO loop."""
    myvars = ["Height", "Weight", "Age"]
    return {"new": _set_999_missing(learn.load("spss"), myvars)}


def _character_(df):
    return [f.name for f in df.schema.fields if isinstance(f.dataType, T.StringType)]


@program("13-3")
def program_13_3():
    """_CHARACTER_ array: 'NA' and '?' become missing."""
    df = learn.load("chars")
    for c in _character_(df):
        df = df.withColumn(c, F.when(~F.col(c).isin("NA", "?"), F.col(c)))
    return {"missing": df}


@program("13-4")
def program_13_4():
    """PROPCASE every character variable."""
    df = learn.load("careless")
    for c in _character_(df):
        df = df.withColumn(c, F.initcap(c))
    return {"proper": df}


@program("13-5")
def program_13_5():
    """Two parallel arrays: Fahrenheit to Celsius."""
    fahren = varlist("Fahren", 1, 24)
    df = datalines(
        get_spark(),
        "Fahren1-Fahren24 @@",
        """
35 37 40 42 44 48 55 59 62 62 64 66 68 70 72 75 75
72 66 55 53 52 50 45
""",
    )
    for i, f in enumerate(fahren, 1):
        df = df.withColumn(f"Celsius{i}", (F.col(f) - 32) / 1.8)
    return {"temp": df}


@program("13-6")
def program_13_6():
    """Arrays indexed 2010-2017."""
    df = datalines(
        get_spark(),
        "ID Income2010-Income2017",
        """
001 45000 47000 47500 48000 48000 52000 53000 55000
002 67130 68000 72000 70000 65000 52000 49000 40100
""",
    )
    for year in range(2010, 2018):
        df = df.withColumn(f"Taxes{year}", 0.25 * F.col(f"Income{year}"))
    return {"account": df.withColumn("Year", F.lit(2018.0))}


def _score(df, key):
    raw = sum((F.col(f"Ans{i}") == k).cast("double") for i, k in enumerate(key, 1))
    return df.select("ID", raw.alias("RawScore")).withColumn("Percent", 100 * F.col("RawScore") / 10)


@program("13-7")
def program_13_7():
    """Score a test against a _TEMPORARY_ answer key."""
    df = datalines(get_spark(), "ID (Ans1-Ans10)($1.)", ANSWERS)
    return {"score": _score(df, KEY)}


@program("13-8")
def program_13_8():
    """Read the answer key from the first data line."""
    text = "ABCDEEDCBA" + ANSWERS
    key_line, *rest = text.strip().splitlines()
    df = datalines(get_spark(), "ID (Ans1-Ans10)($1.)", "\n".join(rest))
    return {"score": _score(df, list(key_line[:10]))}


LEVELS = """220 180 210 110 90
202 170 208 100 85
150 110 150 60 50
105 56 88 40 30
60 30 40 20 10
45 22 22 10 8"""


@program("13-9")
def program_13_9():
    """Two-dimensional lookup table (Year x JobCode) as a broadcast join."""
    rows = [
        (float(1944 + i), job, float(v))
        for i, line in enumerate(LEVELS.splitlines())
        for job, v in zip("ABCDE", line.split())
    ]
    level = get_spark().createDataFrame(rows, "Year double, JobCode string, Benzene double")
    expose = learn.load("expose")
    df = expose.join(F.broadcast(level), ["Year", "JobCode"], "left").select(*expose.columns, "Benzene")
    return {"look_up": df.orderBy("Worker")}
