"""Chapter 19: Introducing the Output Delivery System.

ODS destinations become files under ``output/ch19``; ODS SELECT / OUTPUT become picking
items out of the dict of tables that ``procs.univariate`` / ``procs.ttest`` return.
"""

import pandas as pd

from common import learn
from common.procs import means, ttest, univariate
from common.registry import program
from common.report import Output, html_table

out = Output("ch19")
SCORES = ["Score1", "Score2", "Score3"]


def _test_scores():
    """LEARN.TEST_SCORES as rewritten by program 5-1 (it includes Name)."""
    if not learn.exists("test_scores", "ch05"):
        from chapters.ch05 import program_5_1

        program_5_1()
    return learn.load("test_scores", "ch05")


def _html(name: str, sections: list[tuple[str, pd.DataFrame]], style: str = "") -> str:
    body = "".join(f"<h2>{t}</h2>{html_table(p)}" for t, p in sections)
    path = out.path(name, "html")
    path.write_text(f"<html><head><meta charset='utf-8'><style>{style}</style></head><body>{body}</body></html>")
    return str(path)


@program("19-1")
def program_19_1():
    """ODS HTML file with a listing and PROC MEANS output."""
    listing = _test_scores().select("ID", *SCORES).toPandas()
    stats = means(_test_scores(), SCORES, stats=["n", "nmiss", "mean", "min", "max"], maxdec=2).toPandas()
    path = _html(
        "Sample",
        [("Listing of Test_Scores / Sample of HTML Output - all defaults", listing), ("Descriptive Statistics", stats)],
    )
    return {"html": path, "listing": listing, "means": stats}


@program("19-2")
def program_19_2():
    """BODY=, CONTENTS= and FRAME= files."""
    listing = _test_scores().select("ID", "Name", *SCORES).toPandas()
    stats = means(_test_scores(), SCORES, stats=["n", "mean", "min", "max"]).toPandas()
    body = _html(
        "Body_Sample", [("Using ODS to Create a Table of Contents", listing), ("Descriptive Statistics", stats)]
    )
    contents = out.path("Contents_Sample", "html")
    contents.write_text(
        "<html><body><ul><li><a href='Body_Sample.html' target='body'>The Print Procedure</a></li>"
        "<li><a href='Body_Sample.html' target='body'>The Means Procedure</a></li></ul></body></html>"
    )
    frame = out.path("Frame_Sample", "html")
    frame.write_text(
        "<html><frameset cols='25%,75%'><frame src='Contents_Sample.html'>"
        "<frame src='Body_Sample.html' name='body'></frameset></html>"
    )
    return {"body": body, "contents": str(contents), "frame": str(frame)}


@program("19-3")
def program_19_3():
    """STYLE=Journal (black-and-white CSS)."""
    listing = _test_scores().select("ID", "Name", *SCORES).toPandas()
    path = _html(
        "Journal_Example",
        [("Listing of Test_Scores", listing)],
        style="table{border-collapse:collapse}th,td{border:0;border-bottom:1px solid #000;padding:2px 8px}",
    )
    return {"html": path}


@program("19-4")
def program_19_4():
    """ODS SELECT ExtremeObs."""
    extremes = univariate(learn.load("blood"), "RBC", id="Subject")["ExtremeObs"]
    out.table(extremes, "19-4", "Extreme Values of RBC")
    return {"extremeobs": extremes}


@program("19-5")
def program_19_5():
    """ODS TRACE: names of the output objects."""
    tables = univariate(learn.load("blood"), "RBC", id="Subject")
    trace = [f"Output Added: Name: {name}" for name in tables]
    out.text(trace, "19-5", "Extreme Values of RBC")
    return {"trace": trace, "tables": tables}


def _t_test_data():
    blood = learn.load("blood")
    parts = []
    for v in ("RBC", "WBC", "Chol"):
        t = ttest(blood, "Gender", v)["TTests"]
        t.insert(0, "Variable", v)
        parts.append(t)
    return pd.concat(parts, ignore_index=True).rename(columns={"Probt": "ProbT"})


@program("19-6")
def program_19_6():
    """ODS OUTPUT TTests= to a data set."""
    df = _t_test_data()
    out.print(df, "19-6", "Listing of T_Test_Data")
    return {"t_test_data": df}


@program("19-7")
def program_19_7():
    """PROC REPORT on the ODS OUTPUT data set."""
    df = _t_test_data()
    rep = df.loc[df["Variances"] == "Equal", ["Variable", "tValue", "ProbT"]].reset_index(drop=True)
    out.table(
        rep,
        "19-7",
        "T-Test Results  Using Equal Variance Method",
        formats={"tValue": "7.2", "ProbT": "7.5"},
        labels={"tValue": "T-Value", "ProbT": "P-Value"},
    )
    return {"report": rep}
