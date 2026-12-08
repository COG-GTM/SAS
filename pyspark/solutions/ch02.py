"""Chapter 2 odd-numbered solutions."""

from pyspark.sql import functions as F

from common.procs import means
from common.registry import skip, solution
from common.report import Output
from common.sas_input import infile
from common.session import get_spark

out = Output("sol02")
skip(__name__, "2-3", "Answer is a comment only (an assignment statement)", kind="solution")


@solution("2-1")
def solution_2_1():
    """Read stocks.txt, compute Value, list it and summarize."""
    df = infile(get_spark(), r"c:\books\learning\stocks.txt", "Symbol $ Price Number")
    df = df.withColumn("Value", F.col("Number") * F.col("Price"))
    out.print(df, "2-1a", "Listing of Portfolio", noobs=True)
    stats = means(df, ["Price", "Number"], stats=["n", "mean", "sum"], maxdec=0)
    out.table(stats, "2-1b", "Means and Sums of Portfolio Variables")
    return {"portfolio": df, "means": stats}


@solution("2-5", note="INFILE takes precedence over the DATALINES in the SAS solution, as in SAS")
def solution_2_5():
    """Corrected program: $ after Gender."""
    df = infile(get_spark(), r"c:\books\learning\DataXYZ.txt", "Gender $ X Y Z")
    return {"xyz": df.withColumn("Sum", F.col("X") + F.col("Y") + F.col("Z"))}
