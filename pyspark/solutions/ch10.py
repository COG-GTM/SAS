"""Chapter 10 odd-numbered solutions."""

from pyspark.sql import functions as F

from common import learn
from common.datastep import N, merge, set_, with_n
from common.formats import put_col
from common.procs import means_output
from common.registry import solution
from common.report import Output

out = Output("sol10")


@solution("10-1")
def solution_10_1():
    """WHERE vs subsetting IF on a computed variable."""
    blood = learn.load("blood")
    combined = 0.001 * F.col("WBC") + F.col("RBC")
    a = blood.filter((F.col("Gender") == "Female") & (F.col("BloodType") == "AB")).withColumn("Combined", combined)
    b = blood.withColumn("Combined", combined).filter(
        (F.col("Gender") == "Female") & (F.col("BloodType") == "AB") & (F.col("Combined") >= 14)
    )
    out.print(a, "10-1a", "Listing of SUBSET_A", noobs=True)
    out.print(b, "10-1b", "Listing of SUBSET_B", noobs=True)
    return {"subset_a": a, "subset_b": b}


@solution("10-3")
def solution_10_3():
    """Two output data sets from one DATA step."""
    low = learn.load("blood").filter((F.col("Chol") < 100) & F.col("Chol").isNotNull())
    return {"lowmale": low.filter(F.col("Gender") == "Male"), "lowfemale": low.filter(F.col("Gender") == "Female")}


@solution("10-5")
def solution_10_5():
    """Concatenate INVENTORY and NEWPRODUCTS, then sort."""
    df = set_(learn.load("inventory"), learn.load("newproducts"))
    df = with_n(df).orderBy("Model", N).drop(N)
    out.print(df, "10-5", "Listing of updated")
    return {"updated": df}


@solution("10-7")
def solution_10_7():
    """Combine a summary value with every observation (IF _N_ = 1 THEN SET)."""
    mean = means_output(learn.load("gym"), ["Fee"], stats=[("mean", None)], autoname=True).select("Fee_Mean")
    df = with_n(learn.load("gym")).crossJoin(mean)
    df = df.withColumn("FeePercent", F.round(100 * F.col("Fee") / F.col("Fee_Mean"))).orderBy(N).drop(N, "Fee_Mean")
    out.print(df, "10-7", "Listing of PERCENT")
    return {"percent": df}


@solution("10-9")
def solution_10_9():
    """MERGE with IN= on PURCHASE."""
    df = merge(learn.load("inventory"), learn.load("purchase"), ["Model"], in_right="InPurchase")
    df = df.filter("InPurchase").drop("InPurchase").withColumn("TotalPrice", F.col("Quantity") * F.col("Price"))
    out.print(df, "10-9", "Listing of PUR_PRICE", noobs=True, formats={"TotalPrice": "dollar8.2"})
    return {"pur_price": df}


def merge_no_by(left, right):
    """MERGE without BY: one-to-one by position; later data sets overwrite common variables."""
    l, r = with_n(left), with_n(right)
    common = [c for c in r.columns if c in l.columns and c != N]
    j = l.join(r, N, "full")
    cols = [
        F.coalesce(r[c], l[c]).alias(c) if c in common else (l[c] if c in l.columns else r[c]).alias(c)
        for c in dict.fromkeys(left.columns + right.columns)
    ]
    return j.orderBy(N).select(*cols)


@solution("10-11")
def solution_10_11():
    """MERGE without BY under MERGENOBY=NOWARN / WARN / ERROR."""
    inventory, purchase = learn.load("inventory"), learn.load("purchase")
    try1 = merge_no_by(inventory, purchase)
    try2 = merge_no_by(inventory, purchase)
    error = "ERROR: No BY statement was specified for a MERGE statement."
    out.print(try1, "10-11", "Listing of TRY1")
    return {
        "try1": try1,
        "try2": try2,
        "warning": "WARNING: No BY statement was specified for a MERGE statement.",
        "try3_error": error,
    }


@solution("10-13")
def solution_10_13():
    """Merge on IDs of different types (numeric -> Z3. character, and character -> numeric)."""
    demo, survey2 = learn.load("demographic_id"), learn.load("survey2")
    s2 = survey2.withColumn("ID", put_col("ID", "z3."))
    combine_char = merge(demo, s2, ["ID"]).orderBy("ID")
    d2 = demo.withColumn("ID", F.col("ID").cast("double"))
    combine_num = merge(d2, survey2, ["ID"]).orderBy("ID")
    out.print(combine_char, "10-13", "Listing of COMBINE", noobs=True)
    return {"combine_char": combine_char, "combine_num": combine_num}
