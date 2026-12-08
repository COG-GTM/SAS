"""Chapter 27: Introducing Perl Regular Expressions (PRXMATCH -> rlike)."""

from pyspark.sql import functions as F

from common.registry import program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("ch27")
SS_RE = r"\d\d\d-\d\d-\d\d\d\d"
SS_DATA = """
123-45-6789
123456789
123-ab-9876
999-888-7777
"""
PHONES = """
(908)432-1234
800.343.1234
8882324444
(888)456-1324
"""


def _invalid(spec, data, var, pattern, message, name, title):
    df = datalines(get_spark(), spec, data)
    bad = df.filter(~F.col(var).rlike(pattern))
    lines = [f"{message} {r[var]}" for r in bad.collect()]
    out.text(lines, name, title)
    return {"data": df, "invalid": bad, "lines": lines}


@program("27-1")
def program_27_1():
    """PRXMATCH to validate SSNs."""
    return _invalid(
        "SS $11.",
        SS_DATA,
        "SS",
        SS_RE,
        "Error for SS Number",
        "27-1",
        "Checking Social Security Numbers Using a Regular Expression",
    )


@program("27-2")
def program_27_2():
    """ZIP codes."""
    return _invalid(
        "Zip $10.",
        "\n12345\n78010-5049\n12Z44\nABCDE\n08822\n",
        "Zip",
        r"\d{5}(-\d{4})?",
        "Invalid ZIP Code",
        "27-2",
        "Testing the Regular Expression for US ZIP Codes",
    )


@program("27-3")
def program_27_3():
    """Phone numbers in standard form."""
    return _invalid(
        "Phone $13.",
        PHONES,
        "Phone",
        r"\(\d\d\d\)\d\d\d-\d\d\d\d",
        "Invalid Phone Number",
        "27-3",
        "Checking that Phone Numbers are in Standard Form",
    )


@program("27-4")
def program_27_4():
    """Standardize phone numbers (COMPRESS 'kd' + CATS + SUBSTR)."""
    df = datalines(get_spark(), "Phone $13.", PHONES)
    digits = F.regexp_replace("Phone", r"\D", "")
    df = df.select(
        F.concat(
            F.lit("("),
            F.substring(digits, 1, 3),
            F.lit(")"),
            F.substring(digits, 4, 3),
            F.lit("-"),
            F.substring(digits, 7, 4),
        ).alias("Standard"),
        "Phone",
    )
    return {"standard": df}


@program("27-5")
def program_27_5():
    """PRXPARSE + PRXMATCH (the compiled pattern is a Python string)."""
    return _invalid(
        "SS $11.",
        SS_DATA,
        "SS",
        SS_RE,
        "Error for SS Number",
        "27-5",
        [
            "Checking Social Security Numbers Using a Regular Expression",
            "Using a Combination of PRXPARSE and PRXMATCH Functions",
        ],
    )


@program("27-6")
def program_27_6():
    """PRXPARSE once (_N_ = 1, RETAIN)."""
    return _invalid(
        "SS $11.",
        SS_DATA,
        "SS",
        SS_RE,
        "Error for SS Number",
        "27-6",
        [
            "Checking Social Security Numbers Using a Regular Expression",
            "Using a Combination of PRXPARSE and PRXMATCH Functions",
        ],
    )
