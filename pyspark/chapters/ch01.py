"""Chapter 1: What Is SAS?"""

from pyspark.sql import functions as F

from common.procs import freq, means
from common.registry import program
from common.report import Output
from common.sas_input import infile
from common.session import get_spark

out = Output("ch01")


def _veg():
    df = infile(get_spark(), r"C:\books\learning\Veggies.txt", "Name $ Code $ Days Number Price")
    return df.withColumn("CostPerSeed", F.col("Price") / F.col("Number"))


@program("1-1")
def program_1_1():
    """Read Veggies.txt and produce a listing, a frequency table and summary statistics."""
    veg = _veg()
    out.print(veg, "1-1_listing", "List of the Raw Data")
    names, _ = freq(veg, "Name")
    out.table(names, "1-1_freq", "Frequency Distribution of Vegetable Names")
    stats = means(veg, ["Price", "Days"])
    out.table(stats, "1-1_means", "Average Cost of Seeds")
    return {"veg": veg, "freq": names, "means": stats}


@program("1-2")
def program_1_2():
    """The same DATA step written free-form, plus x = 2**3 + 4 * -5."""
    veg = _veg().withColumn("x", F.lit(2.0**3 + 4 * -5))
    veg = veg.select("Name", "Code", "Days", "Number", "Price", "x", "CostPerSeed")
    return {"veg": veg}
