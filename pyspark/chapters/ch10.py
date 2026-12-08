"""Chapter 10: Subsetting and Combining SAS Data Sets."""

from pyspark.sql import functions as F

from common import learn
from common.datastep import N, merge, set_, update, with_n
from common.formats import put_col
from common.procs import means_output
from common.registry import program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark
from datasets.create_datasets import work

out = Output("ch10")


@program("10-1")
def program_10_1():
    """WHERE in a DATA step."""
    return {"females": learn.load("survey").filter(F.col("Gender") == "F")}


@program("10-2")
def program_10_2():
    """KEEP= data set option."""
    df = learn.load("survey").select("ID", "Gender", "Age", *[f"Ques{i}" for i in range(1, 6)])
    return {"females": df.filter(F.col("Gender") == "F")}


@program("10-3")
def program_10_3():
    """Several output data sets from one DATA step."""
    survey = learn.load("survey")
    return {"males": survey.filter(F.col("Gender") == "M"), "females": survey.filter(F.col("Gender") == "F")}


@program("10-4")
def program_10_4():
    """Concatenate with SET."""
    return {"one_two": set_(work("one"), work("two"))}


@program("10-5")
def program_10_5():
    """Concatenate data sets with different variables."""
    return {"one_three": set_(work("one"), work("three"))}


@program("10-6")
def program_10_6():
    """Interleave with SET and BY."""
    return {"interleave": set_(work("one"), work("two"), by=["ID"])}


@program("10-7")
def program_10_7():
    """Combine a summary row with every observation (``IF _N_ = 1 THEN SET``)."""
    blood = learn.load("blood")
    m = means_output(blood, ["Chol"], stats=[("mean", None)], autoname=True).select("Chol_Mean")
    df = (
        with_n(blood.select("Subject", "Chol"))
        .crossJoin(m)
        .withColumn("PercentChol", F.col("Chol") / F.col("Chol_Mean"))
        .orderBy(N)
        .drop(N)
    )
    out.print(df, "10-7", "Percent", obs=10, formats={"PercentChol": "percent8."})
    return {"means": m, "percent": df}


@program("10-8")
def program_10_8():
    """MERGE by ID."""
    return {"combine": merge(work("employee"), work("hours"), ["ID"])}


@program("10-9")
def program_10_9():
    """IN= variables (written with FILE PRINT/PUT)."""
    df = merge(work("employee"), work("hours"), ["ID"], in_left="In_Employee", in_right="In_Hours")
    fmt = lambda v: "." if v is None else (f"{v:g}" if isinstance(v, float) else str(v))  # noqa: E731
    lines = [
        f"ID={r.ID} In_Employee={int(r.In_Employee)} In_Hours={int(r.In_Hours)} Name={fmt(r.Name)} "
        f"JobClass={fmt(r.JobClass)} Hours={fmt(r.Hours)}"
        for r in df.collect()
    ]
    out.text(lines, "10-9")
    return {"new": df.drop("In_Employee", "In_Hours"), "lines": lines}


@program("10-10")
def program_10_10():
    """Keep only IDs present in both data sets."""
    df = merge(work("employee"), work("hours"), ["ID"], in_left="ie", in_right="ih")
    return {"combine": df.filter("ie and ih").drop("ie", "ih")}


@program("10-11")
def program_10_11():
    """Route observations to In_Both / Missing_Name."""
    df = merge(work("employee"), work("hours"), ["ID"], in_left="ie", in_right="ih")
    both = df.filter("ie and ih").drop("ie", "ih")
    missing_name = df.filter("ih and not ie").drop("ie", "ih", "Name")
    return {"in_both": both, "missing_name": missing_name}


@program("10-12")
def program_10_12():
    """Two SET statements: the step stops when the shorter data set runs out."""
    spark = get_spark()
    short = with_n(datalines(spark, "x", "1\n2\n"))
    long_ = with_n(datalines(spark, "x", "3\n4\n5\n6\n"))
    n = short.count()
    a = short.select(N, F.lit(0).alias("k"), "x")
    b = long_.filter(F.col(N) <= n).select(N, F.lit(1).alias("k"), "x")
    return {"new": a.unionByName(b).orderBy(N, "k").select("x")}


@program("10-13")
def program_10_13():
    """RENAME= to merge on differently named keys."""
    return {"sesame": merge(work("bert"), work("ernie").withColumnRenamed("EmpNo", "ID"), ["ID"])}


@program("10-14")
def program_10_14():
    """Convert a numeric SS to character (SSN11.) before merging."""
    d1c = work("division1").withColumnRenamed("SS", "NumSS").withColumn("SS", put_col("NumSS", "ssn11.")).drop("NumSS")
    return {"division1c": d1c, "both_divisions": merge(d1c, work("division2"), ["SS"])}


@program("10-15")
def program_10_15():
    """Convert a character SS to numeric (COMPRESS 'kd' + INPUT)."""
    df = (
        work("division2")
        .withColumnRenamed("SS", "CharSS")
        .withColumn("SS", F.regexp_replace("CharSS", r"\D", "").cast("double"))
        .drop("CharSS")
    )
    return {"division2n": df}


@program("10-16")
def program_10_16():
    """UPDATE a master file with transactions."""
    df = update(work("prices"), work("new15dec2017"), ["ItemCode"])
    out.print(df, "10-16", "Prices_15dec2017")
    return {"prices_15dec2017": df}
