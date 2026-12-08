"""Chapter 19 odd-numbered solutions (ODS)."""

from chapters.ch19 import _html
from common import learn
from common.procs import means, univariate
from common.registry import solution
from common.report import Output

out = Output("sol19")


def _sections():
    college = learn.load("college")
    return [
        ("Sending Output to an HTML File", college.limit(8).toPandas()),
        ("The MEANS Procedure", means(college, ["GPA", "ClassRank"], stats=["n", "mean"], maxdec=2).toPandas()),
    ]


@solution("19-1")
def solution_19_1():
    """ODS HTML FILE=prob19_1.html."""
    return {"html": _html("prob19_1", _sections())}


@solution("19-3")
def solution_19_3():
    """STYLE=Journal."""
    return {
        "html": _html(
            "prob19_3", _sections(), style="table{border-collapse:collapse}th,td{border:0;border-bottom:1px solid #000}"
        )
    }


@solution("19-5")
def solution_19_5():
    """ODS TRACE, then ODS SELECT Quantiles for Age and Salary."""
    survey = learn.load("survey")
    trace, quantiles = [], {}
    for v in ("Age", "Salary"):
        tables = univariate(survey, v)
        trace += [f"Output Added: Name: {name} ({v})" for name in tables]
        quantiles[v] = tables["Quantiles"]
    out.text(trace, "19-5_trace", None)
    out.tables(list(quantiles.items()), "19-5", "Quantiles")
    return {"trace": trace, "quantiles": quantiles}
