"""Chapter 23 odd-numbered solutions (restructuring)."""

from pyspark.sql import functions as F

from common import learn
from common.procs import transpose
from common.registry import solution
from common.report import Output

out = Output("sol23")


@solution("23-1")
def solution_23_1():
    """Wide to long with two parallel arrays."""
    pairs = F.arrays_zip(
        F.array(*[F.col(f"X{i}") for i in range(1, 6)]).alias("X"),
        F.array(*[F.col(f"Y{i}") for i in range(1, 6)]).alias("Y"),
    )
    df = (
        learn.load("wide")
        .select("Subj", F.posexplode(pairs).alias("pos", "p"))
        .select(
            "Subj", (F.col("pos") + 1).cast("double").alias("Time"), F.col("p.X").alias("X"), F.col("p.Y").alias("Y")
        )
    )
    out.print(df, "23-1", "Listing of LONG")
    return {"long": df}


@solution("23-3")
def solution_23_3():
    """PROC TRANSPOSE of X1-X5."""
    df = (
        transpose(learn.load("wide"), [f"X{i}" for i in range(1, 6)], by=["Subj"])
        .withColumnRenamed("COL1", "X")
        .drop("_NAME_")
    )
    out.print(df, "23-3", "Listing of LONG")
    return {"long": df}
