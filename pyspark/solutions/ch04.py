"""Chapter 4 odd-numbered solutions (permanent tables go to a SOL04 library)."""

from common import learn
from common.procs import contents, means
from common.registry import solution
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("sol04")


@solution("4-1")
def solution_4_1():
    """Permanent data set with labels and PROC CONTENTS VARNUM."""
    df = datalines(
        get_spark(),
        "ID : $3. Gender : $1. DOB : mmddyy10. Height Weight",
        """
001 M 10/21/1946 68 150
002 F 5/26/1950 63 122
003 M 5/11/1981 72 175
004 M 7/4/1983 70 128
005 F 12/25/2005 30 40
""",
    )
    learn.save(df, "perm", "sol04")
    info = contents(
        learn.load("perm", "sol04"),
        labels={"DOB": "Date of Birth", "Height": "Height in inches", "Weight": "Weight in pounds"},
    )
    out.table(info, "4-1", "Contents of data set PERM")
    return {"perm": df, "contents": info}


@solution("4-3")
def solution_4_3():
    """Write a permanent table, then read it back in a 'new session'."""
    df = datalines(
        get_spark(),
        "Age Gender $ (Ques1-Ques5)($1.)",
        """
23 M 15243
30 F 11123
42 M 23555
48 F 55541
55 F 42232
62 F 33333
68 M 44122
""",
    )
    learn.save(df, "survey2018", "sol04")
    stats = means(learn.load("survey2018", "sol04"), ["Age"])
    out.table(stats, "4-3", "Computing Average Age")
    return {"survey2018": df, "means": stats}
