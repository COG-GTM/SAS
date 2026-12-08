"""Chapter 22: Using Advanced Features of User-Defined Formats and Informats.

22-9 rewrites LEARN.CODES with an ICD10 column in the book; here it goes to a CH22
library so the shared LEARN.CODES (ICD9) table is unchanged.
"""

import itertools

from pyspark.sql import functions as F

from common import learn
from common.formats import format_from_cntlin, invalue_format, value_format
from common.procs import freq, means, tabulate, tabulate_wide
from common.registry import program, skip
from common.report import Output
from common.sas_input import datalines, infile
from common.session import get_spark

out = Output("ch22")
skip(__name__, "22-21", "Commented-out demonstration program (incomplete PROC FORMAT with '. . .')")

AGEFMT = value_format("Agefmt", "0 - <20 = '< 20' 20 - <40 = '20 to 39' 40 - <60 = '40 to 59' 60 - high = '60+'")
GRADES = "'A+' = 100 'A' = 96 'A-' = 92 'B+' = 88 'B' = 84 'B-' = 80 'C+' = 76 'C' = 72 'F' = 65"
CONVERT = invalue_format("Convert", GRADES)
CONVERT_UJ = invalue_format("Convert", GRADES + " other = .", upcase=True)  # (UPCASE JUST)
READTEMP = invalue_format("Readtemp", "96 - 106 = _same_ 'N' = 98.6 other = .", upcase=True)
READGRADE = invalue_format("ReadGrade", "'A' = 95 'B' = 85 'C' = 75 'F' = 65 other = _same_", upcase=True)
NAMELOOKUP = value_format("NameLookup", "122 = 'Salt' 188 = 'Sugar' 101 = 'Cereal' 755 = 'Eggs' other = ' '")
PRICELOOKUP = invalue_format("PriceLookup", "'Salt' = 3.76 'Sugar' = 4.99 'Cereal' = 5.97 'Eggs' = 2.65 other = .")
REGISTRATION = value_format(
    "Registration",
    """low - <'01Jan2018'd = 'Not Open'
    '01Jan2018'd - '31Dec2018'd = [mmddyy10.] '01Jan2019'd - high = 'Too Late'""",
)
YEAREXP = invalue_format("YearExp", "1946 = 250 1947 = 244 1948 = 240 1949 = 200 1950 = 188 1951 = 150 1952 = 100")
AGEGROUP_MLF = value_format(
    "AgeGroup",
    """0 - <20 = '0 to <20' 20 - <40 = '20 to <40' 40 - <60 = '40 to <60'
    60 - <80 = '60 to <80' 80 - high = '80 +' 0 - <50 = 'Less than 50' 50 - high = '> or = to 50'""",
    multilabel=True,
)


def exp_informat(text):
    """INVALUE Exp: [7.1] below 1946 and above 1952, [YearExp.] for 1946-1952 (nested informats)."""
    if text is None or not text.strip():
        return None
    num = float(text)
    if 1946 <= num <= 1952:
        return YEAREXP(text)
    return num if "." in text else num / 10


@program("22-1")
def program_22_1():
    """A format to recode a variable in PROC FREQ."""
    t, _ = freq(learn.load("survey"), "Age", fmt=AGEFMT)
    t = t.select("Age", "Frequency")
    out.table(t, "22-1", "Using a Format to Recode a Variable")
    return {"freq": t}


@program("22-2")
def program_22_2():
    """PUT with a format to create a character variable."""
    df = learn.load("survey").withColumn("AgeGroup", AGEFMT.col("Age"))
    out.print(df, "22-2", "Using a Format to Create a Character Variable", id="ID", var=["Age", "AgeGroup"])
    return {"survey": df}


@program("22-3")
def program_22_3():
    """INVALUE informat for letter grades."""
    return {
        "grades": datalines(
            get_spark(),
            "@1 ID $3. @4 Grade Convert2.",
            """
001A-
002B+
003F
004C+
005A
""",
            informats={"convert": CONVERT},
            truncover=True,
        )
    }


@program("22-4")
def program_22_4():
    """UPCASE and JUST informat options, OTHER = missing."""
    df = datalines(
        get_spark(),
        "@1 ID $3. @4 Grade convert2.",
        """
001A-
002b+
003F
004c+
005 A
006X
""",
        informats={"convert": CONVERT_UJ},
        truncover=True,
    )
    out.print(df, "22-4", "Listing of Grades", noobs=True)
    return {"grades": df}


@program("22-5")
def program_22_5():
    """Without an informat: test the value, then INPUT()."""
    df = datalines(get_spark(), "Dummy $ @@", "101 N 97.3 n N 104.5\n")
    df = df.withColumn("Temp", F.when(F.upper("Dummy") == "N", 98.6).otherwise(F.col("Dummy").cast("double")))
    return {"temperatures": df.drop("Dummy")}


@program("22-6")
def program_22_6():
    """Informat combining ranges, _SAME_, a character value and OTHER."""
    return {
        "temperatures": datalines(
            get_spark(), "Temp : Readtemp5. @@", "101 N 97.3 n N 67 104.5\n", informats={"readtemp": READTEMP}
        )
    }


@program("22-7")
def program_22_7():
    """OTHER = _SAME_ for numbers, letters converted."""
    return {
        "school": datalines(
            get_spark(), "Grade : ReadGrade3. @@", "97 99 A C 72 f b\n", informats={"readgrade": READGRADE}
        )
    }


@program("22-8")
def program_22_8():
    """Table look-up with a format and an informat."""
    df = datalines(get_spark(), "ItemNumber @@", "101 755 122 188 999 755\n")
    df = df.withColumn("Name", NAMELOOKUP.col("ItemNumber")).withColumn("Price", PRICELOOKUP.col("Name"))
    return {"grocery": df}


def _codes():
    df = datalines(
        get_spark(),
        "ICD10 : $5. Description & $21.",
        """
020 Plague
022 Anthrax
390 Rheumatic fever
410 Myocardial infarction
493 Asthma
540 Appendicitis
""",
    )
    learn.save(df, "codes", "ch22")
    return df


@program("22-9")
def program_22_9():
    """The CODES data set (ICD10)."""
    return {"codes": _codes()}


@program("22-10")
def program_22_10():
    """CNTLIN= control data set -> $ICDFMT."""
    control = (
        _codes()
        .withColumnRenamed("ICD10", "Start")
        .withColumnRenamed("Description", "Label")
        .withColumn("Fmtname", F.lit("$ICDFMT"))
        .withColumn("Type", F.lit("C"))
    )
    fmt = format_from_cntlin("$ICDFMT", [r.asDict() for r in control.collect()])
    fmtlib = get_spark().createDataFrame(fmt.cntlout())
    out.table(fmtlib, "22-10", "Demonstrating an Input Control Data Set")
    return {"control": control, "format": fmt, "fmtlib": fmtlib}


@program("22-11")
def program_22_11():
    """Using the CNTLIN-built format (unmatched codes print unformatted)."""
    fmt = program_22_10()["format"]
    df = datalines(get_spark(), "ICD10 : $5. @@", "020 410 500 493\n")
    out.print(df, "22-11", "Listing of Disease", noobs=True, formats={"ICD10": fmt})
    return {"disease": df, "formatted": df.select(fmt.col("ICD10").alias("ICD10"))}


def _control_other():
    rows = [
        r.asDict()
        for r in _codes()
        .withColumnRenamed("ICD10", "Start")
        .withColumnRenamed("Description", "Label")
        .withColumn("Fmtname", F.lit("$ICDFMT"))
        .withColumn("Type", F.lit("C"))
        .collect()
    ]
    rows.append({**rows[-1], "Start": None, "Hlo": "o", "Label": "Not Found"})
    return rows


@program("22-12")
def program_22_12():
    """Add an OTHER range (HLO='O') at END=."""
    rows = _control_other()
    fmt = format_from_cntlin("$ICDFMT", rows)
    return {"control": rows, "format": fmt}


@program("22-13")
def program_22_13():
    """CNTLOUT=, append ranges, and rebuild the format."""
    fmt = format_from_cntlin("$ICDFMT", _control_other())
    control_out = fmt.cntlout()
    new = [
        {"START": r["START"], "END": r["END"], "LABEL": r["LABEL"], "HLO": "O" if r["START"] == "**OTHER**" else None}
        for r in control_out
    ]
    new += [
        {"START": "427.5", "END": "427.5", "LABEL": "Cardiac Arrest", "HLO": None},
        {"START": "466", "END": "466", "LABEL": "Bronchitis", "HLO": None},
    ]
    # SAS sorts CNTLIN ranges; OTHER stays the fallback, so put it last.
    new.sort(key=lambda r: r["HLO"] == "O")
    return {"control_out": control_out, "new_control": new, "format": format_from_cntlin("$ICDFMT", new)}


@program("22-14")
def program_22_14():
    """Date ranges with a nested format ([mmddyy10.])."""
    return {"format": REGISTRATION}


@program("22-15")
def program_22_15():
    """Using the Registration format."""
    df = datalines(
        get_spark(),
        "@1 Name $10. @11 Date mmddyy10.",
        """
Smith     10/21/2018
Jones     11/13/2017
Harris    01/03/2018
Arnold    02/12/2019
""",
    )
    return {"conference": df, "formatted": df.select("Name", REGISTRATION.col("Date").alias("Date"))}


@program("22-16")
def program_22_16():
    """Nested informats (Exp uses 7.1 and YearExp.)."""
    return {
        "benzene": infile(
            get_spark(), r"C:\books\Learning\Benzene.txt", "ID Exposure : Exp4.", informats={"exp": exp_informat}
        )
    }


@program("22-17")
def program_22_17():
    """MULTILABEL format."""
    return {"format": AGEGROUP_MLF}


@program("22-18")
def program_22_18():
    """PROC MEANS with CLASS / MLF (each observation counted under every matching label)."""
    stats = means(
        learn.load("survey")
        .withColumn("AgeLabel", F.explode(AGEGROUP_MLF.labels_col("Age")))
        .drop("Age")
        .withColumnRenamed("AgeLabel", "Age"),
        ["Salary"],
        ["Age"],
    )
    out.table(stats, "22-18", ["Demonstrating a Multilabel Format", "PROC MEANS Example"])
    return {"means": stats}


@program("22-19")
def program_22_19():
    """PROC TABULATE with a multilabel format."""
    df = (
        learn.load("survey")
        .withColumn("AgeLabel", F.explode(AGEGROUP_MLF.labels_col("Age")))
        .drop("Age")
        .withColumnRenamed("AgeLabel", "Age")
    )
    long = tabulate(df, [["Age"]], [["Gender"]])
    out.table(tabulate_wide(long), "22-19", ["Demonstrating a Multilabel Format", "PROC TABULATE Example"])
    return {"cells": long}


@program("22-20")
def program_22_20():
    """PRELOADFMT + PRINTMISS: every label and gender appears, empty cells blank."""
    df = (
        learn.load("survey")
        .withColumn("AgeLabel", F.explode(AGEGROUP_MLF.labels_col("Age")))
        .drop("Age")
        .withColumnRenamed("AgeLabel", "Age")
    )
    long = tabulate(df, [["Age"]], [["Gender"]])
    wide = tabulate_wide(long).set_index("Row")
    genders = sorted(r[0] for r in df.select("Gender").distinct().dropna().collect())
    wide = wide.reindex(index=AGEGROUP_MLF.order(), columns=[f"{g} | N" for g in genders]).fillna("")
    out.table(wide.reset_index(), "22-20", ["Demonstrating a Multilabel Format", "PROC TABULATE Example"])
    return {"cells": long, "wide": wide}


EXPOSURE = """220   180   210   110   90
202   170   208   100   85
150   110   150    60   50
105    56    88    40   30
 60    30    40    20   10
 45    22    22    10    8"""


def _exposure():
    rows = [
        ("I", "U", f"Exp{1944 + i}fmt", s, s, v)
        for i, line in enumerate(EXPOSURE.splitlines())
        for s, v in zip("ABCDE", line.split())
    ]
    return get_spark().createDataFrame(
        rows, "Type string, Hlo string, Fmtname string, Start string, End string, Label string"
    )


@program("22-22")
def program_22_22():
    """Build six informats from a CNTLIN data set."""
    exposure = _exposure()
    informats = {}
    for name, rows in itertools.groupby(exposure.orderBy("Fmtname").collect(), key=lambda r: r.Fmtname):
        body = " ".join(f"'{r.Start}' = {r.Label}" for r in rows)
        informats[name] = invalue_format(name, body, upcase=True)
    fmtlib = exposure.select("Fmtname", "Start", "End", "Label")
    out.table(fmtlib, "22-22", "Creating the Exposure Format")
    return {"exposure": exposure, "informats": informats}


@program("22-23")
def program_22_23():
    """SELECT two informats from the catalog."""
    informats = program_22_22()["informats"]
    return {"selected": {k: informats[k] for k in ("Exp1944fmt", "Exp1945fmt")}}


@program("22-24")
def program_22_24():
    """INPUTN with an informat name chosen at run time (a join on Fmtname/Start)."""
    df = datalines(
        get_spark(),
        "Worker $ Year JobCode $",
        """
001 1944 B
002 1948 E
003 1947 C
005 1945 A
006 1948 d
""",
    )
    lookup = _exposure().select("Fmtname", "Start", F.col("Label").cast("double").alias("Exposure"))
    df = df.withColumn("Fmtname", F.concat(F.lit("Exp"), F.col("Year").cast("int"), F.lit("fmt")))
    df = (
        df.join(lookup, (df.Fmtname == lookup.Fmtname) & (F.upper(df.JobCode) == lookup.Start), "left")
        .select("Worker", "Year", "JobCode", "Exposure")
        .orderBy("Worker")
    )
    return {"read_exp": df}
