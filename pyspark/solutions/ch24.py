"""Chapter 24 odd-numbered solutions (BY-group processing)."""

from pyspark.sql import Window
from pyspark.sql import functions as F

from common import learn
from common.datastep import N, by_flags, dif, drop_flags, running_count, with_n
from common.registry import solution
from common.report import Output

out = Output("sol24")
MULTI_DAY = "NOT (FIRST_Symbol AND LAST_Symbol)"


@solution("24-1")
def solution_24_1():
    """Last observation per Symbol."""
    prices = by_flags(with_n(learn.load("dailyprices").orderBy("Symbol", "Date")), ["Symbol"])
    df = drop_flags(prices.filter("LAST_Symbol").orderBy(N))
    out.print(df, "24-1", "Listing of LASTPRICE", noobs=True)
    return {"lastprice": df}


@solution("24-3")
def solution_24_3():
    """Count days per Symbol."""
    prices = by_flags(with_n(learn.load("dailyprices").orderBy("Symbol", "Date")), ["Symbol"])
    df = (
        prices.withColumn("N_Days", running_count(by="Symbol"))
        .filter("LAST_Symbol")
        .orderBy(N)
        .select("Symbol", "N_Days")
    )
    out.print(df, "24-3", "Listing of COUNTIT", noobs=True)
    return {"countit": df}


@solution("24-5")
def solution_24_5():
    """Last minus first price with RETAIN (symbols with one day are deleted)."""
    prices = by_flags(with_n(learn.load("dailyprices").orderBy("Symbol", "Date")), ["Symbol"]).filter(MULTI_DAY)
    df = prices.withColumn("FirstPrice", F.first("Price").over(Window.partitionBy("Symbol").orderBy(N)))
    df = (
        df.filter("LAST_Symbol")
        .withColumn("Diff", F.col("Price") - F.col("FirstPrice"))
        .orderBy(N)
        .select("Symbol", "Price", "Diff")
    )
    out.print(df, "24-5", "Listing of FIRST_LAST", noobs=True)
    return {"first_last": df}


@solution("24-7")
def solution_24_7():
    """Day-to-day differences with DIF (executed on every kept observation)."""
    prices = by_flags(with_n(learn.load("dailyprices").orderBy("Symbol", "Date")), ["Symbol"]).filter(MULTI_DAY)
    df = (
        prices.withColumn("Diff", dif("Price"))
        .filter(~F.col("FIRST_Symbol"))
        .orderBy(N)
        .select("Symbol", "Price", "Diff")
    )
    out.print(df, "24-7", "Listing of FIRST_LAST", noobs=True)
    return {"first_last": df}
