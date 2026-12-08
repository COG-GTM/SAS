"""Chapter 2: Writing Your First SAS Program."""

from pyspark.sql import functions as F

from common.procs import freq, means
from common.registry import program
from common.report import Output
from common.sas_input import infile
from common.session import get_spark

out = Output("ch02")


@program("2-1")
def program_2_1():
    """Read Mydata.txt; gender frequencies and summary statistics."""
    demographic = infile(get_spark(), r"C:\books\learning\Mydata.txt", "Gender $ Age Height Weight")
    gender, _ = freq(demographic, "Gender")
    out.table(gender, "2-1_freq", "Gender Frequencies")
    stats = means(demographic, ["Age", "Height", "Weight"])
    out.table(stats, "2-1_means", "Summary Statistics")
    return {"demographic": demographic, "freq": gender, "means": stats}


@program("2-2")
def program_2_2():
    """Compute a body mass index (BMI)."""
    demographic = infile(get_spark(), r"C:\books\learning\Mydata.txt", "Gender $ Age Height Weight").withColumn(
        "BMI", (F.col("Weight") / 2.2) / F.pow(F.col("Height") * 0.0254, 2)
    )
    return {"demographic": demographic}
