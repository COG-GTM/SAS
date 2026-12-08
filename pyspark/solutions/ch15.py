"""Chapter 15 odd-numbered solutions (PROC REPORT)."""

from pyspark.sql import functions as F

from common import learn
from common.dates import yrdif
from common.datastep import sas_mean, varlist
from common.registry import solution
from common.report import Output

out = Output("sol15")


@solution("15-1")
def solution_15_1():
    """DISPLAY columns with labels and formats."""
    df = learn.load("blood").limit(5).select("Subject", "WBC", "RBC")
    out.table(
        df,
        "15-1",
        "First 5 Observations from Blood Data Set",
        formats={"WBC": "comma6.0", "RBC": "5.2"},
        labels={"Subject": "Subject Number", "WBC": "White Blood Cells", "RBC": "Red Blood Cells"},
    )
    return {"report": df}


@solution("15-3")
def solution_15_3():
    """COMPUTE block: age at admission."""
    df = (
        learn.load("hosp")
        .limit(5)
        .select("Subject", "AdmitDate", "DOB")
        .withColumn("Age", F.round(yrdif("DOB", "AdmitDate", "ACTUAL")))
    )
    out.table(
        df, "15-3", "Demonstrating a Compute Block", labels={"AdmitDate": "Admission Date", "Age": "Age at Admission"}
    )
    return {"report": df}


@solution("15-5")
def solution_15_5():
    """Computed character column."""
    age = F.col("Age")
    df = (
        learn.load("bloodpressure")
        .select("Gender", "Age")
        .withColumn("AgeGroup", F.when(age > 50, "> 50").when(age.isNotNull(), "<= 50"))
    )
    out.table(df, "15-5", "Patient Age Groups", labels={"AgeGroup": "Age Group"})
    return {"report": df}


@solution("15-7")
def solution_15_7():
    """GROUP columns with an ANALYSIS MEAN."""
    df = (
        learn.load("blood")
        .groupBy("Gender", "BloodType")
        .agg(F.mean("Chol").alias("Chol"))
        .orderBy("Gender", "BloodType")
    )
    out.table(
        df,
        "15-7",
        "Mean Cholesterol by Gender and Blood Type",
        formats={"Chol": "5.1"},
        labels={"BloodType": "Blood Type", "Chol": "Mean Cholesterol"},
    )
    return {"report": df}


@solution("15-9")
def solution_15_9():
    """NOPRINT columns feeding a computed mean (character -> numeric conversion)."""
    ques = varlist("Ques", 1, 5)
    df = (
        learn.load("survey")
        .withColumn("AveResponse", sas_mean(*[F.col(q).cast("double") for q in ques]))
        .select("ID", "Age", "Gender", "Salary", "AveResponse")
    )
    out.table(
        df,
        "15-9",
        "Report on the Survey Data Set",
        formats={"Salary": "dollar10.", "AveResponse": "3.1"},
        labels={"AveResponse": "Average Response"},
    )
    return {"report": df}
