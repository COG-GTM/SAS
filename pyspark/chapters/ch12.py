"""Chapter 12: Working with Character Functions."""

from pyspark.sql import functions as F

from common import learn
from common.datastep import merge
from common.registry import PARTIAL, program
from common.report import Output
from common.sas_input import datalines, infile
from common.session import get_spark

out = Output("ch12")


def compbl(c):
    return F.regexp_replace(c, " {2,}", " ")


def compress_keep_digits(c):
    return F.regexp_replace(c, r"\D", "")


def first_not_matching(c, cls: str):
    """NOTALPHA/NOTDIGIT/NOTALNUM: 1-based position of the first character outside ``cls`` (0 if none)."""
    return F.coalesce(F.expr(f"regexp_instr({c}, '[^{cls}]')"), F.lit(0)).cast("double")


@program("12-1")
def program_12_1():
    """LENGTHN to subset long names."""
    return {"long_names": learn.load("sales").filter(F.length(F.rtrim("Name")) > 12)}


@program("12-2")
def program_12_2():
    """UPCASE before merging on a character key."""
    mixed = learn.load("mixed").withColumn("Name", F.upper("Name"))
    return {"both": merge(mixed, learn.load("upper"), ["Name"])}


@program("12-3", note="PROPCASE uses Spark initcap (capitalises after blanks only)")
def program_12_3():
    """COMPBL and PROPCASE to standardise addresses."""
    df = learn.load("address")
    for c in ("Name", "Street", "City"):
        df = df.withColumn(c, compbl(F.initcap(c)))
    return {"standard": df.withColumn("State", F.upper("State"))}


@program("12-4")
def program_12_4():
    """Concatenation operators and CAT, CATS, CATX (LENGTH $15)."""
    first, last = F.lit("Ron  "), F.lit("Cody  ")
    trunc = lambda c: F.rtrim(F.substring(c, 1, 15))  # noqa: E731  LENGTH ... $ 15
    df = (
        get_spark()
        .range(1)
        .select(
            trunc(F.concat(F.lit(":"), first, F.lit(":"))).alias("Join"),
            trunc(F.concat(first, last)).alias("Name1"),
            trunc(F.concat(first, last)).alias("Name2"),
            trunc(F.concat(F.trim(first), F.trim(last))).alias("Name3"),
            trunc(F.concat_ws(" ", F.trim(first), F.trim(last))).alias("Name4"),
        )
    )
    r = df.first()
    lines = [f"{k}={r[k]}" for k in ("Join", "Name1", "Name2", "Name3", "Name4")]
    out.text(lines, "12-4", "Demonstrating the Concatenation Functions")
    return {"values": df, "lines": lines}


@program("12-5")
def program_12_5():
    """LEFT, TRIMN and STRIP."""
    s = F.lit("  ABC ")
    df = (
        get_spark()
        .range(1)
        .select(
            s.alias("String"),
            F.concat(F.lit(":"), F.rpad(F.ltrim(s), 6, " "), F.lit(":")).alias("JoinLeft"),
            F.concat(F.lit(":"), F.rtrim(s), F.lit(":")).alias("JoinTrim"),
            F.concat(F.lit(":"), F.trim(s), F.lit(":")).alias("JoinStrip"),
        )
    )
    return {"blanks": df}


@program("12-6")
def program_12_6():
    """COMPRESS with a list of characters to remove."""
    df = learn.load("phone").select(
        F.substring(F.regexp_replace("Phone", r"[ ()\-.]", ""), 1, 10).alias("PhoneNumber"), "Phone"
    )
    return {"phone": df}


@program("12-7")
def program_12_7():
    """COMPRESS with the 'kd' modifiers (keep digits)."""
    return {
        "phone": learn.load("phone").select(
            F.substring(compress_keep_digits("Phone"), 1, 10).alias("PhoneNumber"), "Phone"
        )
    }


@program("12-8")
def program_12_8():
    """FIND with the 'i' modifier to convert mixed units."""
    df = learn.load("mixed_units")
    wt = compress_keep_digits("Weight").cast("double")
    ht = compress_keep_digits("Height").cast("double")
    df = df.withColumn("Wt_Kg", F.when(F.lower("Weight").contains("lb"), wt / 2.2).otherwise(wt)).withColumn(
        "Ht_Cm", F.when(F.lower("Height").contains("in"), ht * 2.54).otherwise(ht)
    )
    return {"metric": df}


@program("12-9")
def program_12_9():
    """FINDW: whole-word, case-insensitive search."""
    df = datalines(
        get_spark(),
        "String $40.",
        """
Will Rogers
Roger Cody
Was roger here?
Was Roger here?
""",
    )
    df = df.withColumn("Match", F.when(F.col("String").rlike(r"(?i)(^| )Roger( |$)"), "Yes").otherwise("No"))
    return {"look_for_roger": df}


@program("12-10")
def program_12_10():
    """ANYDIGIT."""
    df = infile(get_spark(), r"c:\books\learning\ID.txt", "ID : $10.")
    df = df.withColumn("Position", F.expr("regexp_instr(ID, '[0-9]')").cast("double"))
    return {"any_digit": df.filter(F.col("Position") > 0)}


@program("12-11")
def program_12_11():
    """NOTALPHA, NOTDIGIT and NOTALNUM for data cleaning."""
    rows = (
        learn.load("cleaning")
        .select(
            "Subject",
            "Letters",
            "Digits",
            "Both",
            first_not_matching("Letters", "A-Za-z").alias("a"),
            first_not_matching("Digits", "0-9").alias("d"),
            first_not_matching("Both", "A-Za-z0-9").alias("b"),
        )
        .collect()
    )
    lines = []
    for r in rows:
        for flag, var in (("a", "Letters"), ("d", "Digits"), ("b", "Both")):
            if r[flag]:
                lines.append(f"Subject={r.Subject:g} {var}={r[var]}")
    out.text(lines, "12-11", "Data Cleaning Application")
    return {"lines": lines}


@program("12-12")
def program_12_12():
    """SUBSTR to extract pieces of an ID."""
    df = datalines(get_spark(), "ID : $10. @@", "NJ12M99 NY76F4512 TX91M5\n")
    df = df.select(
        "ID",
        F.substring("ID", 1, 2).alias("State"),
        F.substring("ID", 5, 1).alias("Gender"),
        F.substring(F.expr("substr(ID, 6)"), 1, 5).alias("Last"),
        F.substring("ID", 3, 2).cast("double").alias("Number"),
    )
    return {"extract": df.select("ID", "State", "Gender", "Last", "Number")}


def _original():
    return datalines(
        get_spark(),
        "Name $ 30.",
        """
Jeffrey Smith
Ron Cody
Alan Wilson
Alfred E. Newman
""",
    )


@program("12-13")
def program_12_13():
    """SCAN for the first and second words."""
    df = _original().withColumn("First", F.split("Name", " +")[0]).withColumn("Last", F.split("Name", " +")[1])
    return {"first_last": df}


@program("12-14")
def program_12_14():
    """SCAN with a negative count (last word), then sort by it."""
    df = _original().withColumn("Last_Name", F.element_at(F.split("Name", " +"), -1)).orderBy("Last_Name")
    out.print(df, "12-14", "Alphabetical List of Names", noobs=True, var=["Name", "Last_Name"])
    return {"last": df}


@program("12-15", PARTIAL, "SPEDIS cost table replaced by Spark levenshtein()*100/length; values differ from SAS")
def program_12_15():
    """Fuzzy matching (SPEDIS)."""
    df = datalines(
        get_spark(),
        "Name $20.",
        """
Friedman
Freedman
Xriedman
Freidman
Friedmann
Alfred
FRIEDMAN
""",
    )
    df = df.withColumn("Value", F.round(F.levenshtein("Name", F.lit("Friedman")) * 100 / F.length("Name")))
    return {"fuzzy": df}


@program("12-16")
def program_12_16():
    """TRANSLATE characters 1-5 to A-E."""
    df = datalines(get_spark(), "Answer : $5.", "14325\nAB123\n51492\n")
    return {"trans": df.withColumn("Answer", F.translate("Answer", "12345", "ABCDE"))}


def tranwrd(c, find: str, replace: str):
    import re

    return F.regexp_replace(c, re.escape(find), replace.replace("\\", "\\\\").replace("$", r"\$"))


@program("12-17")
def program_12_17():
    """TRANWRD to standardise titles and street suffixes."""
    df = datalines(
        get_spark(),
        "#1 Name $30. #2 Line1 $40. #3 City & $20. State : $2. Zip : $5.",
        """
Dr. Peter Benchley
123 River Road
Oceanside, NY 11518
Mr. Robert Merrill
878 Ocean Avenue
Long Beach, CA 90818
Mrs. Laura Smith
80 Lazy Brook Road
Flemington, NJ 08822
""",
        dlm=" ,",
    )
    name = F.col("Name")
    for t in ("Mr.", "Mrs.", "Dr.", "Ms."):
        name = tranwrd(name, t, " ")
    line1 = F.col("Line1")
    for a, b in (("Street", "St."), ("Road", "Rd."), ("Avenue", "Ave.")):
        line1 = tranwrd(line1, a, b)
    return {"address": df.withColumn("Name", F.ltrim(name)).withColumn("Line1", line1)}
