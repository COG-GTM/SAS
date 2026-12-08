"""Chapter 5 odd-numbered solutions."""

from common.formats import value_format
from common.procs import freq
from common.registry import solution
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark

out = Output("sol05")
AGEGRP = value_format(
    "agegrp", "0 - 30 = '0 to 30' 31 - 50 = '31 to 50' 51 - 70 = '50 to 70' 71 - high = '71 and older'"
)
PARTY = value_format("$party", "'D' = 'Democrat' 'R' = 'Republican'")
LIKERT = value_format(
    "$likert",
    """'1' = 'Strongly Disagree' '2' = 'Disagree' '3' = 'No Opinion'
                                    '4' = 'Agree' '5' = 'Strongly Agree'""",
)
COLOR = value_format("$color", "'R','B','G' = 'Group 1' 'Y','O' = 'Group 2' ' ' = 'Not Given' Other = 'Group 3'")
QUES = ["Ques1", "Ques2", "Ques3", "Ques4"]


@solution("5-1")
def solution_5_1():
    """Formats and labels on VOTER; frequencies on the questions."""
    df = datalines(
        get_spark(),
        "Age Party : $1. (Ques1-Ques4)($1. + 1)",
        """
23 D 1 1 2 2
45 R 5 5 4 1
67 D 2 4 3 3
39 R 4 4 4 4
19 D 2 1 2 1
75 D 3 3 2 3
57 R 4 3 4 4
""",
    )
    fmts = {"Age": AGEGRP, "Party": PARTY, **{q: LIKERT for q in QUES}}
    out.print(df, "5-1", "Listing of Voter", formats=fmts)
    tables = {q: freq(df, q, fmt=LIKERT)[0] for q in QUES}
    out.tables(list(tables.items()), "5-1_freq", "Frequencies on the Four Questions")
    return {"voter": df, **tables}


@solution("5-3")
def solution_5_3():
    """Grouping format with a missing-value label, MISSING option."""
    df = datalines(get_spark(), "Color : $1. @@", "R R B G Y Y . . B G R B G Y P O O V V B\n")
    t, _ = freq(df, "Color", fmt=COLOR, missing=True)
    t = t.drop("CumFrequency", "CumPercent")
    out.table(t, "5-3", "Color Frequencies (Grouped)")
    return {"colors": df, "freq": t}


@solution("5-5")
def solution_5_5():
    """Permanent formats (FMTLIB listing)."""
    fmts = {
        "yesno": value_format("yesno", "1='Yes' 2='No'"),
        "$yesno": value_format("$yesno", "'Y'='Yes' 'N'='No'"),
        "$gender": value_format("$gender", "'M'='Male' 'F'='Female'"),
        "age20yr": value_format("age20yr", "low-20 = '1' 21-40 = '2' 41-60 = '3' 61-80 = '4' 81-high = '5'"),
    }
    rows = [r for f in fmts.values() for r in f.cntlout()]
    out.table(get_spark().createDataFrame(rows), "5-5", "FMTLIB")
    return {"formats": fmts}
