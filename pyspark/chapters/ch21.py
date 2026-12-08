"""Chapter 21: Using Advanced INPUT Techniques."""

from pyspark.sql import functions as F

from common.datastep import N, running_sum, with_n
from common.formats import put
from common.registry import program, skip
from common.report import Output
from common.sas_input import datalines, infile, read_lines, read_records, records_to_df
from common.paths import data_file
from common.session import get_spark

out = Output("ch21")
SHORT = "Subject $ 1-3 Name $ 4-19 Quiz1 20-22 Quiz2 23-25 Quiz3 26-28"
MONTH = "@1 Month $3. @5 MonthTotal 4."
HEALTH_SPEC = "#1 @1 Subj $3. @4 DOB mmddyy10. @14 Weight 3. #2 @4 HR 3. @7 SBP 3. @10 DBP 3."

for _n, _why in (
    ("21-8", "Commented-out demonstration program (pseudo-code with '. . .')"),
    ("21-9", "Commented-out demonstration program (pseudo-code with '. . .')"),
    ("21-10", "Commented-out demonstration program (FILEVAR= with pseudo-code)"),
    ("21-11", "Commented-out demonstration program (FILEVAR= with pseudo-code)"),
    ("21-14", "Commented-out demonstration of the wrong way (re-reads the record); 21-15 is the fix"),
):
    skip(__name__, _n, _why)


@program("21-1")
def program_21_1():
    """Default FLOWOVER: short lines take values from the next line."""
    return {"missing": infile(get_spark(), r"C:\books\Learning\Missing.txt", "x y z")}


@program("21-2")
def program_21_2():
    """MISSOVER."""
    return {"missing": infile(get_spark(), r"C:\books\Learning\Missing.txt", "x y z", missover=True)}


@program("21-3")
def program_21_3():
    """Column input on short records without PAD."""
    return {"short": infile(get_spark(), r"C:\books\Learning\Short.txt", SHORT)}


@program("21-4")
def program_21_4():
    """PAD option."""
    return {"short": infile(get_spark(), r"C:\books\Learning\Short.txt", SHORT, pad=True)}


@program("21-5")
def program_21_5():
    """END= to act on the last record."""
    df = with_n(infile(get_spark(), r"C:\books\Learning\Month.txt", MONTH))
    total = df.withColumn("YearTotal", running_sum("MonthTotal")).orderBy(F.col(N).desc()).first()["YearTotal"]
    lines = [f"Total for the year is {put(total, 'dollar8.').strip()}"]
    out.text(lines, "21-5", "Demonstrating the INFILE Option END=")
    return {"year_total": total, "lines": lines}


@program("21-6")
def program_21_6():
    """OBS=3."""
    return {"readthree": infile(get_spark(), r"C:\books\Learning\Month.txt", MONTH, obs=3)}


@program("21-7")
def program_21_7():
    """FIRSTOBS=5 OBS=7."""
    return {"read_5_to_7": infile(get_spark(), r"C:\books\Learning\Month.txt", MONTH, firstobs=5, obs=7)}


@program("21-12")
def program_21_12():
    """Several lines per observation with #n."""
    return {"health": infile(get_spark(), r"C:\books\Learning\Health.txt", HEALTH_SPEC, pad=True)}


@program("21-13")
def program_21_13():
    """Several lines per observation with /."""
    spec = "@1 Subj $3. @4 DOB mmddyy10. @14 Weight 3. / @4 HR 3. @7 SBP 3. @10 DBP 3."
    return {"health": infile(get_spark(), r"C:\books\Learning\Health.txt", spec, pad=True)}


SPEC_2005 = "@1 Number $3. @4 Q1 $1. @5 Q2 $1. @6 Q3 $1. @7 Q4 $1."
SPEC_2006 = "@1 Number $3. @4 Q1 $1. @5 Q2 $1. @6 Q2B $1. @7 Q3 $1. @8 Q4 $1."


@program("21-15")
def program_21_15():
    """Trailing @: read Year, then choose the INPUT statement for the rest of the line."""
    cols = ["Year", "Number", "Q1", "Q2", "Q3", "Q4", "Q2B"]
    rows = []
    for line in read_lines(data_file(r"C:\books\Learning\Survey56.txt")):
        (head,), _ = read_records([line], "@9 Year $4.", pad=True)
        spec = {"2005": SPEC_2005, "2006": SPEC_2006}.get(head["Year"])
        rest = read_records([line], spec, pad=True)[0][0] if spec else {}
        rows.append({c: {**head, **rest}.get(c) for c in cols})
    df = get_spark().createDataFrame(rows, ", ".join(f"{c} string" for c in cols))
    return {"survey": df}


@program("21-16")
def program_21_16():
    """Trailing @ to subset before reading the rest of the record."""
    path = data_file(r"C:\books\Learning\Bank.txt")
    lines = [ln for ln in read_lines(path) if ln.ljust(14)[13:14] == "F"]
    rows, fields = read_records(lines, "@14 Gender $1. @1 Subj $3. @4 DOB mmddyy10. @15 Balance 7.", pad=True)
    return {"females": records_to_df(get_spark(), rows, fields)}


@program("21-17")
def program_21_17():
    """One pair per line."""
    return {
        "pairs": datalines(
            get_spark(),
            "X Y",
            """
1 2
3 4
5 7
8 9
11 14
13 18
21 27
30 40
""",
        )
    }


@program("21-18")
def program_21_18():
    """Several observations per line with @@."""
    return {
        "pairs": datalines(
            get_spark(),
            "X Y @@",
            """
1 2  3 4  5 7  8 9  11 14  13 18  21 27
30 40
""",
        )
    }
