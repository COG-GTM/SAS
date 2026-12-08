"""Chapter 14 odd-numbered solutions."""

from pyspark.sql import functions as F

from common import learn
from common.dates import yrdif
from common.registry import solution
from common.report import Output

out = Output("sol14")


@solution("14-1")
def solution_14_1():
    """OBS=, ID, VAR and LABEL."""
    df = learn.load("blood").limit(10)
    out.print(
        df,
        "14-1",
        "First 10 Observations in BLOOD",
        id="Subject",
        var=["WBC", "RBC", "Chol"],
        labels={"WBC": "White Blood Cells", "RBC": "Red Blood Cells", "Chol": "Cholesterol"},
    )
    return {"blood": df}


@solution("14-3")
def solution_14_3():
    """WHERE on date parts and age; N= count."""
    df = learn.load("hosp").filter(
        (F.year("AdmitDate") == 2004) & (F.month("AdmitDate") == 9) & (yrdif("DOB", "AdmitDate", "ACTUAL") >= 83)
    )
    n = df.count()
    out.print(
        df,
        "14-3",
        [
            "Selected Patients from HOSP Data Set",
            "Admitted in September of 2004",
            "Older than 83 years of age",
            "-" * 38,
        ],
        id="Subject",
        var=["DOB", "AdmitDate", "DischrDate"],
        note=f"Number of Patients = {n}",
        labels={"AdmitDate": "Admission Date", "DischrDate": "Discharge Date", "DOB": "Date of Birth"},
    )
    return {"hosp": df, "n": n}
