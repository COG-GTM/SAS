"""Chapter 14: Displaying Your Data (PROC PRINT).

PROC SORT on LEARN.SALES (14-8, 14-9) sorts the shared table in place in SAS; here the
sorted result is returned without rewriting the LEARN Parquet table.
"""

from pyspark.sql import functions as F

from common import learn
from common.registry import program
from common.report import Output

out = Output("ch14")
FMT = {"TotalSales": "dollar10.2", "Quantity": "comma7."}
LABELS = {"EmpID": "Employee ID", "TotalSales": "Total Sales", "Quantity": "Number Sold"}


@program("14-1")
def program_14_1():
    """PROC PRINT with no options."""
    df = learn.load("sales")
    out.print(df, "14-1", "Listing of Sales")
    return {"sales": df}


@program("14-2")
def program_14_2():
    """VAR statement."""
    df = learn.load("sales").select("EmpID", "Customer", "TotalSales")
    out.print(df, "14-2", "Listing of Sales")
    return {"sales": df}


@program("14-3")
def program_14_3():
    """ID statement."""
    df = learn.load("sales")
    out.print(df, "14-3", "Listing of Sales", id="EmpID", var=["Customer", "TotalSales"])
    return {"sales": df.select("EmpID", "Customer", "TotalSales")}


@program("14-4")
def program_14_4():
    """FORMAT statement in PROC PRINT."""
    df = learn.load("sales")
    out.print(df, "14-4", "Listing of Sales", id="EmpID", var=["Customer", "Quantity", "TotalSales"], formats=FMT)
    return {"sales": df.select("EmpID", "Customer", "Quantity", "TotalSales")}


@program("14-5")
def program_14_5():
    """WHERE Quantity > 400."""
    df = learn.load("sales").filter(F.col("Quantity") > 400)
    out.print(
        df,
        "14-5",
        "Listing of Sales with Quantities Greater than 400",
        id="EmpID",
        var=["Customer", "Quantity", "TotalSales"],
        formats=FMT,
    )
    return {"sales": df.select("EmpID", "Customer", "Quantity", "TotalSales")}


@program("14-6")
def program_14_6():
    """WHERE ... IN (...)."""
    df = learn.load("sales").filter(F.col("EmpID").isin("1843", "0177"))
    out.print(
        df,
        "14-6",
        "Listing of Sales from Employees 1843 and 0177",
        id="EmpID",
        var=["Customer", "Quantity", "TotalSales"],
        formats=FMT,
    )
    return {"sales": df.select("EmpID", "Customer", "Quantity", "TotalSales")}


@program("14-7")
def program_14_7():
    """Multiple TITLE lines and a FOOTNOTE."""
    df = learn.load("sales")
    titles = [
        "The XYZ Company",
        "",
        "Sales Figures for Fiscal 2017",
        "Prepared by Roger Rabbit",
        "-----------------------------",
    ]
    out.print(
        df,
        "14-7",
        titles,
        id="EmpID",
        var=["Customer", "Quantity", "TotalSales"],
        formats=FMT,
        note="All sales Figures are Confidential",
    )
    return {"sales": df, "titles": titles}


@program("14-8")
def program_14_8():
    """PROC SORT by TotalSales, then print."""
    df = learn.load("sales").orderBy("TotalSales")
    out.print(
        df,
        "14-8",
        "Listing of Sales  Sorted by Total Sales",
        id="EmpID",
        var=["Customer", "Quantity", "TotalSales"],
        formats=FMT,
    )
    return {"sales": df}


@program("14-9")
def program_14_9():
    """BY DESCENDING."""
    return {"sales": learn.load("sales").orderBy(F.col("TotalSales").desc())}


@program("14-10")
def program_14_10():
    """OUT= data set so the original is not replaced."""
    return {"sales": learn.load("sales").orderBy(F.col("TotalSales").desc())}


@program("14-11")
def program_14_11():
    """Sort by more than one variable."""
    df = learn.load("sales").orderBy("EmpID", F.col("TotalSales").desc())
    out.print(df, "14-11", "Sorting by More than One Variable", id="EmpID", var=["TotalSales", "Quantity"], formats=FMT)
    return {"sales": df}


@program("14-12")
def program_14_12():
    """Labels as column headings."""
    df = learn.load("sales").orderBy("EmpID", F.col("TotalSales").desc())
    out.print(
        df,
        "14-12",
        "Using Labels as Column Headings",
        id="EmpID",
        var=["TotalSales", "Quantity"],
        formats=FMT,
        labels=LABELS,
    )
    return {"sales": df}


def _by_region():
    from common.datastep import N, with_n

    return with_n(learn.load("sales")).orderBy("Region", N).drop(N)


@program("14-13")
def program_14_13():
    """BY statement in PROC PRINT."""
    df = _by_region()
    out.print(
        df,
        "14-13",
        "Demonstrating the BY Statement in PROC PRINT",
        by="Region",
        id="EmpID",
        var=["TotalSales", "Quantity"],
        formats=FMT,
        labels=LABELS,
    )
    return {"sales": df}


@program("14-14")
def program_14_14():
    """SUM statement: subtotals per BY group and a grand total."""
    df = _by_region()
    out.print(
        df,
        "14-14",
        "Adding Totals and Subtotals to Your Listing",
        by="Region",
        id="EmpID",
        var=["TotalSales", "Quantity"],
        sum=["Quantity", "TotalSales"],
        formats=FMT,
        labels=LABELS,
    )
    totals = df.groupBy("Region").agg(F.sum("Quantity").alias("Quantity"), F.sum("TotalSales").alias("TotalSales"))
    grand = df.agg(F.sum("Quantity").alias("Quantity"), F.sum("TotalSales").alias("TotalSales"))
    return {"sales": df, "subtotals": totals.orderBy("Region"), "total": grand}


@program("14-15")
def program_14_15():
    """Same variable in ID and BY."""
    from common.datastep import N, with_n

    df = with_n(learn.load("sales")).orderBy("EmpID", N).drop(N)
    out.print(
        df,
        "14-15",
        "Using the Same Variable in an ID and BY Statement",
        by="EmpID",
        var=["Customer", "TotalSales", "Quantity"],
        formats=FMT,
        labels=LABELS,
    )
    return {"sales": df}


@program("14-16")
def program_14_16():
    """N= option: print the number of observations."""
    df = learn.load("sales").orderBy("EmpID", F.col("TotalSales").desc())
    n = df.count()
    out.print(
        df,
        "14-16",
        "Demonstrating the N= option of PROC PRINT",
        id="EmpID",
        var=["TotalSales", "Quantity"],
        formats=FMT,
        labels=LABELS,
        note=f"Total number of Observations: {n}",
    )
    return {"sales": df, "n": n}


@program("14-17")
def program_14_17():
    """OBS= data set option."""
    df = learn.load("sales").limit(5)
    out.print(df, "14-17", "First Five Observations from Sales")
    return {"sales": df}
