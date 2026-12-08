"""Chapter 23: Restructuring SAS Data Sets."""

from pyspark.sql import functions as F

from common import learn
from common.datastep import N, with_n
from common.procs import transpose
from common.registry import program
from datasets.create_datasets import manyper

DX = ["Dx1", "Dx2", "Dx3"]


@program("23-1", note="Writes to the MANYPER library folder, not over LEARN.MANYPER")
def program_23_1():
    """One observation per subject -> several (array + OUTPUT in a DO loop = explode)."""
    df = manyper(learn.load("oneper"))
    learn.save(df, "manyper", "ch23")
    return {"manyper": df}


@program("23-2")
def program_23_2():
    """Several observations per subject -> one (RETAIN + FIRST./LAST. = pivot)."""
    df = (
        learn.load("manyper")
        .groupBy("Subj")
        .pivot("Visit", [1.0, 2.0, 3.0])
        .agg(F.first("Diagnosis"))
        .toDF("Subj", *DX)
        .orderBy("Subj")
    )
    return {"oneper": df}


@program("23-3")
def program_23_3():
    """PROC TRANSPOSE BY Subj (wide to long)."""
    return {"manyper": transpose(learn.load("oneper"), DX, by=["Subj"])}


@program("23-4")
def program_23_4():
    """TRANSPOSE with RENAME=, DROP= and WHERE= on the output."""
    df = (
        transpose(learn.load("oneper"), DX, by=["Subj"])
        .withColumnRenamed("COL1", "Diagnosis")
        .drop("_NAME_")
        .filter(F.col("Diagnosis").isNotNull())
    )
    return {"t_manyper": df}


@program("23-5")
def program_23_5():
    """TRANSPOSE with ID and PREFIX= (long to wide)."""
    df = with_n(learn.load("manyper")).withColumn("_id", F.concat(F.lit("Dx"), F.col("Visit").cast("int")))
    wide = transpose(df.drop(N), ["Diagnosis"], by=["Subj"], id="_id").drop("_NAME_")
    return {"oneper": wide.orderBy("Subj")}
