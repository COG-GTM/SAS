"""Chapter 22 odd-numbered solutions (user-defined formats and informats)."""

from common import learn
from common.formats import format_from_cntlin, invalue_format, value_format
from common.procs import freq
from common.registry import solution
from common.report import Output
from common.sas_input import infile
from common.session import get_spark

out = Output("sol22")
HIGH_SBP = value_format("high_sbp", "low - <140 = 'Normal' 140 - high = 'High SBP'")
HIGH_DBP = value_format("high_dbp", "low - <90 = 'Normal' 90 - high = 'High DBP'")
CONVERT = invalue_format("$convert", "0 - 65 = 'F' 66 - 75 = 'C' 76 - 85 = 'B' 86 - high = 'A' other = ' '")
MUGGLE = value_format(
    "muggle",
    """'01jan1990'd - '31dec2004'd = 'Too Early'
    '01jan2005'd - '31dec2005'd = [mmddyy10.] '01jan2007'd - high = 'Too Late'""",
)


@solution("22-1")
def solution_22_1():
    """Formats as groups in PROC FREQ."""
    bp = learn.load("bloodpressure")
    tables = {v: freq(bp, v, fmt=f)[0].select(v, "Frequency") for v, f in (("SBP", HIGH_SBP), ("DBP", HIGH_DBP))}
    out.tables(list(tables.items()), "22-1", "Frequencies on SBP and DBP")
    return tables


@solution("22-3")
def solution_22_3():
    """PUT with the formats to create character variables."""
    df = (
        learn.load("bloodpressure")
        .withColumn("SBPGroup", HIGH_SBP.col("SBP"))
        .withColumn("DBPGroup", HIGH_DBP.col("DBP"))
    )
    out.print(df, "22-3", "Listing of BLOODPRESSURE", noobs=True)
    return {"bloodpressure": df}


@solution(
    "22-5", note="$convert. is applied to each blank-delimited value (the SAS default informat width is not reproduced)"
)
def solution_22_5():
    """Character informat from numeric ranges, @@."""
    df = infile(
        get_spark(),
        r"c:\books\learning\numgrades.txt",
        "ID $ LetterGrade : $convert. @@",
        informats={"$convert": CONVERT},
    )
    out.print(df, "22-5", "Listing of LETTERGRADES", noobs=True)
    return {"lettergrades": df}


@solution("22-7")
def solution_22_7():
    """CNTLIN= from LEARN.DXCODES."""
    control = learn.load("dxcodes").withColumnRenamed("Dx", "Start").withColumnRenamed("Description", "Label")
    fmt = format_from_cntlin("$dxcodes", [r.asDict() for r in control.collect()])
    return {"control": control, "format": fmt, "fmtlib": fmt.cntlout()}


@solution("22-9")
def solution_22_9():
    """Date ranges with a nested format (dates in 2006 match no range and print unformatted)."""
    gym = learn.load("gym")
    out.print(gym, "22-9", "Listing of GYM", noobs=True, formats={"Date": MUGGLE})
    return {"gym": gym, "formatted": gym.select("Subj", MUGGLE.col("Date").alias("Date"), "Fee")}
