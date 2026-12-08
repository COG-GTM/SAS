"""Chapter 15: Creating Customized Reports (PROC REPORT).

Each report is built as a DataFrame (GROUP -> groupBy, ORDER -> orderBy, ACROSS -> pivot,
COMPUTE -> withColumn, BREAK/RBREAK -> union of summary rows) and written as HTML/CSV.
"""

from pyspark.sql import functions as F

from common import learn
from common.datastep import N, with_n
from common.registry import program
from common.report import Output
from datasets.learn_formats import GROUPFMT

out = Output("ch15")
SALES_FMT = {"Quantity": "comma8.", "TotalSales": "dollar9."}


@program("15-1")
def program_15_1():
    """PROC PRINT for comparison."""
    df = learn.load("medical")
    out.print(df, "15-1", "Listing of Data Set Medical from PROC PRINT", id="Patno")
    return {"report": df}


@program("15-2")
def program_15_2():
    """PROC REPORT defaults: character variables present, so every row is displayed."""
    df = learn.load("medical")
    out.table(df, "15-2", "Using the REPORT Procedure")
    return {"report": df}


@program("15-3")
def program_15_3():
    """COLUMN statement."""
    df = learn.load("medical").select("Patno", "DX", "HR", "Weight")
    out.table(df, "15-3", "Adding a COLUMN Statement")
    return {"report": df}


@program("15-4")
def program_15_4():
    """Only numeric (ANALYSIS SUM) columns: one summary row."""
    df = learn.load("medical").agg(F.sum("HR").alias("HR"), F.sum("Weight").alias("Weight"))
    out.table(df, "15-4", "Report with Only Numeric Variables")
    return {"report": df}


@program("15-5")
def program_15_5():
    """DISPLAY usage for numeric variables."""
    df = learn.load("medical").select("HR", "Weight")
    out.table(df, "15-5", "Display Usage for Numeric Variables", labels={"HR": "Heart Rate"})
    return {"report": df}


@program("15-6")
def program_15_6():
    """GROUP usage with ANALYSIS MEAN."""
    df = (
        learn.load("medical")
        .groupBy("Clinic")
        .agg(F.avg("HR").alias("HR"), F.avg("Weight").alias("Weight"))
        .orderBy("Clinic")
    )
    out.table(
        df,
        "15-6",
        "Demonstrating a GROUP Usage",
        formats={"HR": "5.", "Weight": "6."},
        labels={"HR": "Average Heart Rate", "Weight": "Average Weight"},
    )
    return {"report": df}


def _flow():
    df = learn.load("medical").select("Patno", "VisitDate", "DX", "HR", "Weight", "Comment")
    labels = {"Patno": "Patient Number", "VisitDate": "Visit Date", "DX": "DX Code", "HR": "Heart Rate"}
    return df, labels


@program("15-7")
def program_15_7():
    """FLOW option (long text wraps in the HTML cell)."""
    df, labels = _flow()
    out.table(df, "15-7", "Demonstrating the FLOW Option", formats={"VisitDate": "date9."}, labels=labels)
    return {"report": df}


@program("15-8")
def program_15_8():
    """Explicit DISPLAY usage for every column."""
    df, labels = _flow()
    out.table(df, "15-8", "Demonstrating the FLOW Option", formats={"VisitDate": "date9."}, labels=labels)
    return {"report": df}


BIKE_LABELS = {"Units": "Number of Units", "TotalSales": "Total Sales (in thousands)"}
BIKE_FMT = {"Units": "comma8.", "TotalSales": "dollar10."}


@program("15-9")
def program_15_9():
    """Two GROUP variables with SUM."""
    df = (
        learn.load("bicycles")
        .groupBy("Country", "Model")
        .agg(F.sum("Units").alias("Units"), F.sum("TotalSales").alias("TotalSales"))
        .orderBy("Country", "Model")
    )
    out.table(df, "15-9", "Multiple GROUP Usages", formats=BIKE_FMT, labels=BIKE_LABELS)
    return {"report": df}


@program("15-10")
def program_15_10():
    """A DISPLAY variable (Manuf) turns the GROUP variables into ORDER variables."""
    df = (
        with_n(learn.load("bicycles"))
        .orderBy("Model", "Country", N)
        .select("Model", "Country", "Manuf", "Units", "TotalSales")
    )
    out.table(df, "15-10", "Multiple GROUP Usages", formats=BIKE_FMT, labels=BIKE_LABELS)
    return {"report": df}


@program("15-11")
def program_15_11():
    """ORDER usage."""
    df = with_n(learn.load("sales")).orderBy("EmpID", N).select("EmpID", "Quantity", "TotalSales")
    out.table(
        df,
        "15-11",
        "Listing from SALES in EmpID Order",
        formats=SALES_FMT,
        labels={"EmpID": "Employee ID", "TotalSales": "Total Sales"},
    )
    return {"report": df}


@program("15-12")
def program_15_12():
    """ORDER by two variables, one DESCENDING."""
    df = (
        with_n(learn.load("sales"))
        .orderBy("EmpID", F.col("TotalSales").desc(), N)
        .select("EmpID", "Quantity", "TotalSales")
    )
    out.table(
        df,
        "15-12",
        "Applying the ORDER Usage for Two Variables",
        formats=SALES_FMT,
        labels={"EmpID": "Employee ID", "TotalSales": "Total Sales"},
    )
    return {"report": df}


@program("15-13")
def program_15_13():
    """PANELS= (multi-column listing); Group shown with the GROUPFMT format."""
    df = learn.load("assign").select("Subject", GROUPFMT.col("Group").alias("Group"))
    pdf = df.toPandas()
    rows = 12
    panels = [
        pdf.iloc[i : i + rows].reset_index(drop=True).add_suffix(f"_{i // rows + 1}") for i in range(0, len(pdf), rows)
    ]
    import pandas as pd

    out.table(pd.concat(panels, axis=1), "15-13", "Random Assignment - Three Groups")
    return {"report": df}


@program("15-14")
def program_15_14():
    """RBREAK AFTER / SUMMARIZE: grand-total row."""
    detail = with_n(learn.load("sales")).orderBy("Region", N).select("Region", "Quantity", "TotalSales")
    total = detail.agg(
        F.lit(None).cast("string").alias("Region"),
        F.sum("Quantity").alias("Quantity"),
        F.sum("TotalSales").alias("TotalSales"),
    )
    df = detail.unionByName(total)
    out.table(df, "15-14", "Producing Report Breaks", formats=SALES_FMT, labels={"TotalSales": "Total Sales"})
    return {"report": df, "total": total}


@program("15-15")
def program_15_15():
    """BREAK AFTER Region / SUMMARIZE: subtotal rows."""
    detail = with_n(learn.load("sales")).select("Region", "Quantity", "TotalSales", N).withColumn("_brk", F.lit(0))
    subtotal = (
        detail.groupBy("Region")
        .agg(F.sum("Quantity").alias("Quantity"), F.sum("TotalSales").alias("TotalSales"), F.max(N).alias(N))
        .withColumn("_brk", F.lit(1))
    )
    df = detail.unionByName(subtotal).orderBy("Region", "_brk", N).drop(N, "_brk")
    out.table(df, "15-15", "Producing Report Breaks", formats=SALES_FMT, labels={"TotalSales": "Total Sales"})
    return {"report": df, "subtotals": subtotal.drop(N, "_brk").orderBy("Region")}


@program("15-16")
def program_15_16():
    """NOPRINT GROUP variable used only for ordering."""
    temp = learn.load("sales").withColumn("LastName", F.substring(F.element_at(F.split("Name", " +"), -1), 1, 10))
    df = (
        temp.groupBy("LastName", "Name", "EmpID")
        .agg(F.sum("TotalSales").alias("TotalSales"))
        .orderBy("LastName", "Name", "EmpID")
        .select("Name", "EmpID", "TotalSales")
    )
    out.table(
        df,
        "15-16",
        "Listing Ordered by Last Name",
        formats={"TotalSales": "dollar9."},
        labels={"EmpID": "Employee ID", "TotalSales": "Total Sales"},
    )
    return {"report": df}


@program("15-17")
def program_15_17():
    """COMPUTE block for a numeric column."""
    df = learn.load("medical").select("Patno", (F.col("Weight") / 2.2).alias("WtKg"))
    out.table(
        df,
        "15-17",
        "Computing a New Variable",
        formats={"WtKg": "6.1"},
        labels={"Patno": "Patient Number", "WtKg": "Weight in Kg"},
    )
    return {"report": df}


@program("15-18")
def program_15_18():
    """COMPUTE block for a character column."""
    hr = F.col("HR")
    df = learn.load("medical").select(
        "Patno",
        "HR",
        "Weight",
        F.when(hr > 75, "Fast").when(hr > 55, "Normal").when(hr.isNotNull(), "Slow").alias("Rate"),
    )
    out.table(
        df,
        "15-18",
        "Creating a Character Variable in a COMPUTE Block",
        labels={"Patno": "Patient Number", "HR": "Heart Rate"},
    )
    return {"report": df}


@program("15-19")
def program_15_19():
    """ACROSS usage (pivot)."""
    bikes = learn.load("bicycles")
    models = sorted(r[0] for r in bikes.select("Model").distinct().collect())
    df = bikes.groupBy("Country").pivot("Model", models).agg(F.sum("Units")).orderBy("Country")
    out.table(df, "15-19", "Demonstrating an ACROSS Usage", formats={m: "comma8." for m in models})
    return {"report": df}


@program("15-20")
def program_15_20():
    """ACROSS with two analysis variables (mean WBC and RBC by AgeGroup)."""
    blood = learn.load("blood").dropna(subset=["Gender", "BloodType", "AgeGroup"])
    ages = sorted(r[0] for r in blood.select("AgeGroup").distinct().collect())
    df = (
        blood.groupBy("Gender", "BloodType")
        .pivot("AgeGroup", ages)
        .agg(F.avg("WBC").alias("WBC"), F.avg("RBC").alias("RBC"))
        .orderBy("Gender", "BloodType")
    )
    fmts = {**{f"{a}_WBC": "comma8." for a in ages}, **{f"{a}_RBC": "8.2" for a in ages}}
    out.table(df, "15-20", "Average Blood Counts by Age Group", formats=fmts, labels={"BloodType": "Blood Group"})
    return {"report": df}
