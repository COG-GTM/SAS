"""Chapter 21 odd-numbered solutions (advanced INPUT)."""

from pyspark.sql import functions as F

from common import learn
from common.datastep import N, running_sum, with_n
from common.formats import put
from common.paths import data_file
from common.registry import solution
from common.report import Output
from common.sas_input import infile, read_lines, read_records, records_to_df
from common.session import get_spark

out = Output("sol21")


@solution("21-1")
def solution_21_1():
    """MISSOVER on short records."""
    df = infile(get_spark(), r"c:\books\learning\test_scores.txt", "Score1-Score3", missover=True)
    out.print(df, "21-1", "Listing of PROB21_1", noobs=True)
    return {"prob21_1": df}


@solution("21-3")
def solution_21_3():
    """PAD with column input."""
    df = infile(get_spark(), r"c:\books\learning\scores_column.txt", "Score1 1-2 Score2 3-4 Score3 5-6", pad=True)
    out.print(df, "21-3", "Listing of PROB21_3", noobs=True)
    return {"prob21_3": df}


@solution("21-5")
def solution_21_5():
    """END= on a SET statement for a summary line."""
    df = with_n(learn.load("bicycles"))
    df = df.withColumn("TotalUnits", running_sum("Units")).withColumn("Sum_of_Sales", running_sum("TotalSales"))
    last = df.orderBy(F.col(N).desc()).first()
    lines = [
        "---------------------------------------",
        f"Total Units Sold is {put(last['TotalUnits'], 'comma10.').strip()}",
        f"Sales Total is {put(last['Sum_of_Sales'], 'dollar10.').strip()}",
    ]
    out.text(lines, "21-5", "Summary Report from BICYCLES Data Set")
    return {"prob21_5": df.drop(N), "lines": lines}


def _read_files(paths, spec, firstobs=1):
    lines = [ln for p in paths for ln in read_lines(data_file(p))[firstobs - 1 :]]
    rows, fields = read_records(lines, spec)
    return records_to_df(get_spark(), rows, fields)


@solution("21-7")
def solution_21_7():
    """Switch INFILE at END= of the first file (both skip their header line)."""
    df = _read_files([r"c:\books\learning\file_A.txt", r"c:\books\learning\file_B.txt"], "x y z", firstobs=2)
    out.print(df, "21-7", "Listing of PROB21_7")
    return {"prob21_7": df}


@solution("21-9")
def solution_21_9():
    """FILENAME with a list of files (concatenated)."""
    df = _read_files([r"c:\books\learning\xyz1.txt", r"c:\books\learning\xyz2.txt"], "x y z")
    out.print(df, "21-9", "Listing of PROB21_9")
    return {"prob21_9": df}


@solution("21-11")
def solution_21_11():
    """Grouped formatted lists with relative pointers."""
    df = infile(
        get_spark(),
        r"c:\books\learning\three_per_line.txt",
        "@1 (HR1-HR3)(3. +6) @4 (SBP1-SBP3)(3. +6) @7 (DBP1-DBP3)(3. +6)",
    )
    out.print(df, "21-11", "Listing of PROB21_11")
    return {"prob21_11": df}
