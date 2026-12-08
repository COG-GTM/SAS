"""Chapter 4: Creating Permanent SAS Data Sets.

The book writes ``Mozart.Test_Scores`` into the same folder as LEARN, replacing the
LEARN.TEST_SCORES table that Create_Datasets.sas builds.  Here the MOZART library is a
separate Parquet folder so the shared LEARN table is left intact.
"""

from pyspark.sql import functions as F

from common import learn
from common.datastep import sas_mean
from common.procs import contents
from common.registry import program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("ch04")


def _mozart_test_scores():
    if not learn.exists("test_scores", "mozart"):
        program_4_1()
    return learn.load("test_scores", "mozart")


@program("4-1")
def program_4_1():
    """Create the permanent data set Mozart.Test_Scores."""
    df = datalines(
        get_spark(),
        "ID $ Score1-Score3 Name $",
        """
1 90 95 98 Jan
2 78 77 99 Preston
3 88 91 92 Russell
""",
        lengths={"ID": 3, "Name": 15},
    )
    learn.save(df, "test_scores", "mozart")
    return {"test_scores": df}


@program("4-2")
def program_4_2():
    """PROC CONTENTS (variables listed alphabetically)."""
    info = contents(_mozart_test_scores())
    info = info.orderBy(F.lower("Variable"))
    out.table(info, "4-2", "The Descriptor Portion of Data Set TEST_SCORES")
    return {"contents": info}


@program("4-3")
def program_4_3():
    """PROC CONTENTS VARNUM (variables in creation order)."""
    info = contents(_mozart_test_scores())
    out.table(info, "4-3", "The Descriptor Portion of Data Set Test_Scores")
    return {"contents": info}


@program("4-4")
def program_4_4():
    """A different libref (Proj99) pointing at the same folder."""
    info = contents(_mozart_test_scores())
    out.table(info, "4-4", "Descriptor Portion of Data Set Test_Scores")
    return {"contents": info}


@program("4-5")
def program_4_5():
    """List all data sets in a library (_ALL_ NODS)."""
    _mozart_test_scores()
    names = get_spark().createDataFrame([(n,) for n in learn.members("mozart")], "Name string")
    out.table(names, "4-5", "Listing All the SAS Data Sets in a Library")
    return {"members": names}


@program("4-6")
def program_4_6():
    """Listing of Mozart.Test_Scores."""
    df = _mozart_test_scores()
    out.print(df, "4-6", "Listing of Test_Scores")
    return {"test_scores": df}


@program("4-7")
def program_4_7():
    """SET a permanent data set and compute the mean of three scores."""
    new = learn.load("test_scores").withColumn("AveScore", sas_mean("Score1", "Score2", "Score3"))
    out.print(new, "4-7", "Listing of Data Set New", var=["ID", "Score1", "Score2", "Score3", "AveScore"])
    return {"new": new}


@program("4-8")
def program_4_8():
    """DATA _NULL_ with PUT to the log."""
    df = learn.load("test_scores").filter((F.col("Score1") >= 95) | (F.col("Score2") >= 95) | (F.col("Score3") >= 95))
    lines = [f"ID={r.ID} Score1={r.Score1:g} Score2={r.Score2:g} Score3={r.Score3:g}" for r in df.collect()]
    out.text(lines, "4-8", "Scores Greater Than or Equal to 95")
    return {"log": lines}
