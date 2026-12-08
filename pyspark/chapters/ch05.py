"""Chapter 5: Creating Formats and Labels.

5-1 and 5-7 rewrite LEARN tables in the book; here they write to a separate CH05
library so the shared LEARN tables keep their Create_Datasets.sas contents.
"""

from pyspark.sql import functions as F

from common import learn
from common.formats import value_format
from common.procs import contents, freq, means
from common.registry import program
from common.report import Output
from common.sas_input import datalines, infile
from common.session import get_spark

out = Output("ch05")

GENDER = value_format("$Gender", "'M' = 'Male' 'F' = 'Female' ' ' = 'Not entered' other = 'Miscoded'")
AGE = value_format("Age", "low-29 = 'Less than 30' 30-50 = '30 to 50' 51-high = '51+'")
LIKERT = value_format(
    "$Likert",
    """'1' = 'Str Disagree' '2' = 'Disagree' '3' = 'No Opinion'
                                    '4' = 'Agree' '5' = 'Str Agree'""",
)
THREE = value_format("$Three", "1,2 = 'Disagreement' 3 = 'No opinion' 4,5 = 'Agreement'")
# MYFMTS catalog (5-6)
MYFMTS = {
    "$Gender": GENDER,
    "Age": AGE,
    "$Likert": value_format(
        "$Likert",
        """'1' = 'Strongly disagree' '2' = 'Disagree' '3' = 'No opinion'
                                          '4' = 'Agree' '5' = 'Strongly agree'""",
    ),
}
QUES = [f"Ques{i}" for i in range(1, 6)]
SURVEY_LABELS = {
    "ID": "Subject ID",
    "Gender": "Gender",
    "Age": "Age as of 1/1/2006",
    "Salary": "Yearly Salary",
    "Ques1": "The governor is doing a good job?",
    "Ques2": "The property tax should be lowered",
    "Ques3": "Guns should be banned",
    "Ques4": "Expand the Green Acre program",
    "Ques5": "The school needs to be expanded",
}


@program("5-1")
def program_5_1():
    """Labels on a permanent data set; PROC MEANS on all numeric variables."""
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
    learn.save(df, "test_scores", "ch05")
    stats = means(df, ["Score1", "Score2", "Score3"])
    labels = {"Score1": "Math Score", "Score2": "Science Score", "Score3": "English Score"}
    stats = stats.withColumn(
        "Label", F.coalesce(*[F.when(F.col("Variable") == k, F.lit(v)) for k, v in labels.items()])
    )
    out.table(stats, "5-1", "Descriptive Statistics for Student Scores")
    return {"test_scores": df, "means": stats}


@program("5-2")
def program_5_2():
    """PROC FORMAT: $Gender, Age and $Likert formats."""
    survey = learn.load("survey")
    shown = survey.select("ID", GENDER.col("Gender").alias("Gender"), AGE.col("Age").alias("Age"))
    return {"formats": {"$Gender": GENDER, "Age": AGE, "$Likert": LIKERT}, "formatted": shown}


@program("5-3")
def program_5_3():
    """PROC PRINT with user-defined formats."""
    survey = learn.load("survey")
    fmts = {"Gender": GENDER, "Age": AGE, "Salary": "dollar11.2", **{q: LIKERT for q in QUES}}
    out.print(
        survey,
        "5-3",
        "Data Set SURVEY with Formatted Values",
        id="ID",
        var=["Gender", "Age", "Salary"] + QUES,
        formats=fmts,
    )
    formatted = survey.select(
        "ID", GENDER.col("Gender").alias("Gender"), AGE.col("Age").alias("Age"), *[LIKERT.col(q).alias(q) for q in QUES]
    )
    return {"formatted": formatted}


@program("5-4")
def program_5_4():
    """A format that groups values ($Three)."""
    return {"formats": {"$Three": THREE}}


@program("5-5")
def program_5_5():
    """PROC FREQ on formatted (grouped) values."""
    survey = learn.load("survey")
    tables = {}
    for q in QUES:
        tables[q], _ = freq(survey, q, fmt=THREE)
        out.table(tables[q], f"5-5_{q}", "Question Frequencies Using the Three Format")
    return tables


@program("5-6")
def program_5_6():
    """Permanent formats (the MYFMTS catalog is a Python dict of format objects)."""
    return {"myfmts": MYFMTS}


@program("5-7")
def program_5_7():
    """Re-create SURVEY with permanent formats and labels."""
    survey = infile(
        get_spark(), r"C:\books\learning\Survey.txt", "ID : $3. Gender : $1. Age Salary (Ques1-Ques5)(: $1.)", pad=True
    )
    learn.save(survey, "survey", "ch05")
    return {"survey": survey, "labels": SURVEY_LABELS}


@program("5-8")
def program_5_8():
    """PROC CONTENTS VARNUM, including labels."""
    info = contents(
        infile(
            get_spark(),
            r"C:\books\learning\Survey.txt",
            "ID : $3. Gender : $1. Age Salary (Ques1-Ques5)(: $1.)",
            pad=True,
        ),
        SURVEY_LABELS,
    )
    out.table(info, "5-8", "Data set Survey")
    return {"contents": info}


@program("5-9")
def program_5_9():
    """PROC FREQ using the permanent formats found through FMTSEARCH."""
    survey = infile(
        get_spark(), r"C:\books\learning\Survey.txt", "ID : $3. Gender : $1. Age Salary (Ques1-Ques5)(: $1.)", pad=True
    )
    tables = {}
    for q in QUES:
        tables[q], _ = freq(survey, q, fmt=MYFMTS["$Likert"])
        out.table(tables[q], f"5-9_{q}", "Using User-defined Formats")
    return tables


@program("5-10")
def program_5_10():
    """FMTLIB: list the format definitions."""
    rows = [r for name in ("Age", "$Likert", "$Gender") for r in MYFMTS[name].cntlout()]
    df = get_spark().createDataFrame(rows)
    df = df.select("FMTNAME", "START", "END", "LABEL", "TYPE")
    out.table(df, "5-10", "Format Definitions in the Myfmts Library")
    return {"fmtlib": df}


@program("5-11")
def program_5_11():
    """SELECT a subset of formats from the catalog."""
    return {"selected": {k: MYFMTS[k] for k in ("Age", "$Likert")}}
