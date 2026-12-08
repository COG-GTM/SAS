"""Chapter 12 odd-numbered solutions."""

from pyspark.sql import functions as F

from chapters.ch12 import compbl, compress_keep_digits
from common import learn
from common.registry import PARTIAL, solution
from common.report import Output
from common.session import get_spark

out = Output("sol12")


@solution(
    "12-1",
    PARTIAL,
    "Spark strings have no storage length; the SAS compile-time length rules are applied "
    "explicitly to reproduce the LENGTHC values",
)
def solution_12_1():
    """Storage lengths of character variables."""
    name = "Goldstein"
    lengths = {"A": 4, "B": 4}
    lengths["Name"] = len(name)  # length of the first literal assigned
    lengths["AandB"] = lengths["A"] + lengths["B"]  # || adds the operand lengths
    lengths["Cat"] = 200  # CAT functions default to $200
    lengths["Match"] = len("No")  # first assignment seen by the compiler
    lengths["Substring"] = lengths["Name"]  # SUBSTR inherits the source length
    df = get_spark().createDataFrame([{f"L_{k}": float(v) for k, v in lengths.items()}])
    out.print(df, "12-1", "Lengths of Character Variables", noobs=True)
    return {"storage": df}


@solution("12-3")
def solution_12_3():
    """COMPBL and COMPRESS(..., 'kd')."""
    df = (
        learn.load("names_and_more")
        .withColumn("Name", compbl(F.col("Name")))
        .withColumn("Phone", compress_keep_digits(F.col("Phone")))
    )
    out.print(df, "12-3", "Listing of NAMES_AND_MORE", noobs=True)
    return {"names_and_more": df}


@solution("12-5")
def solution_12_5():
    """SCAN with blank and slash delimiters to convert mixed fractions."""
    parts = F.filter(F.split(F.trim(F.col("Mixed")), "[ /]+"), lambda x: x != "")
    integer, num, den = (F.element_at(parts, i).cast("double") for i in (1, 2, 3))
    price = F.when(F.size(parts) < 2, integer).otherwise(integer + num / den)
    df = learn.load("names_and_more").select("Mixed").withColumn("Price", F.round(price, 3))
    out.print(df, "12-5", "Listing of CONVERT", noobs=True)
    return {"convert": df}


@solution("12-7")
def solution_12_7():
    """CATX and the || equivalent."""
    study = learn.load("study").select("Group", "Subgroup")
    a = study.withColumn(
        "Combined", F.substring(F.concat_ws("-", F.trim("Group"), F.col("Subgroup").cast("int").cast("string")), 1, 3)
    )
    b = study.withColumn(
        "Combined",
        F.substring(F.concat(F.rtrim("Group"), F.lit("-"), F.col("Subgroup").cast("int").cast("string")), 1, 3),
    )
    out.print(a, "12-7", "Listing of CONCAT", noobs=True)
    return {"catx": a, "concat": b}


@solution("12-9")
def solution_12_9():
    """FIND with the 'i' modifier."""
    df = learn.load("sales").filter(F.lower("Customer").contains("spirit"))
    out.print(df, "12-9", "Listing of SPIRITED", noobs=True)
    return {"spirited": df}


@solution("12-11")
def solution_12_11():
    """ANYDIGIT."""
    df = learn.load("errors").filter(F.col("Name").rlike(r"\d")).select("Subj", "Name")
    out.print(df, "12-11", "Subjects from ERRORS with Digits in the Name", noobs=True)
    return {"errors": df}


@solution("12-13", PARTIAL, "SPEDIS replaced by levenshtein()*100/length (see 12-15); WITHIN25 may differ from SAS")
def solution_12_13():
    """Exact and fuzzy SSN matches."""
    social = learn.load("social")
    score = F.round(F.levenshtein("SS1", "SS2") * 100 / F.length("SS1"))
    exact = social.filter(F.col("SS1") == F.col("SS2"))
    within = social.filter(
        ~F.coalesce(F.col("SS1") == F.col("SS2"), F.lit(False))
        & (score <= 25)
        & F.col("SS1").isNotNull()
        & F.col("SS2").isNotNull()
    )
    out.print(exact, "12-13a", "Listing of EXACT", noobs=True)
    out.print(within, "12-13b", "Listing of WITHIN25", noobs=True)
    return {"exact": exact, "within25": within}


@solution("12-15")
def solution_12_15():
    """SUBSTR to extract the area code."""
    df = learn.load("names_and_more").select("Phone").withColumn("AreaCode", F.substring("Phone", 2, 3))
    out.print(df, "12-15", "Listing of NUMBERS")
    return {"numbers": df}


@solution("12-17")
def solution_12_17():
    """SUBSTR on the left of '=' (masking); the 6-character value is padded to 7."""
    df = (
        learn.load("personal")
        .drop(*[f"Food{i}" for i in range(1, 9)])
        .withColumn("SS", F.overlay("SS", F.lit("****** "), 1, 7))
        .withColumn("AcctNum", F.overlay("AcctNum", F.lit("-"), 5, 1))
    )
    out.print(df, "12-17", "Listing of PERSONAL (with masked values)", noobs=True)
    return {"personal": df}
