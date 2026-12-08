"""Chapter 26 odd-numbered solutions (PROC SQL)."""

from common import learn
from common.registry import solution
from common.report import Output
from common.session import get_spark

out = Output("sol26")


def sql(query: str, tables=("inventory", "sales", "left", "right", "first", "second", "blood")):
    for name in tables:
        learn.load(name).createOrReplaceTempView(f"learn_{name}")
    return get_spark().sql(query)


@solution("26-1")
def solution_26_1():
    df = sql("select * from learn_inventory where Price > 20")
    out.print(df, "26-1", "Observations from INVENTORY where Price > 20", noobs=True)
    return {"result": df}


@solution("26-3")
def solution_26_3():
    df = sql("select Name, TotalSales from learn_sales where Region = 'North'")
    out.print(df, "26-3", "Listing of N_SALES", noobs=True)
    return {"n_sales": df}


@solution("26-5")
def solution_26_5():
    """Inner, full and left joins of LEFT and RIGHT."""
    res = {}
    for kind in ("inner", "full", "left"):
        df = sql(f"""select l.Subj as LeftSubj, Height, Weight, r.Subj as RightSubj, Salary
                     from learn_left as l {kind} join learn_right as r on l.Subj = r.Subj
                     order by coalesce(l.Subj, r.Subj)""")
        out.print(df, f"26-5_{kind}", "Listing of BOTH" if kind != "left" else "Listing of LEFT", noobs=True)
        res[kind] = df
    return res


@solution("26-7")
def solution_26_7():
    """UNION ALL CORRESPONDING (columns matched by name)."""
    first, second = learn.load("first"), learn.load("second")
    common = [c for c in first.columns if c in second.columns]
    df = first.select(*common).unionByName(second.select(*common))
    out.print(df, "26-7", "Listing of THIRD")
    return {"third": df}


@solution("26-9")
def solution_26_9():
    """Summary functions remerged with CALCULATED."""
    learn.load("blood").limit(10).createOrReplaceTempView("blood10")
    df = get_spark().sql("""select Subject, RBC, WBC, MeanRBC, MeanWBC,
                                   100 * RBC / MeanRBC as Percent_RBC, 100 * WBC / MeanWBC as Percent_WBC
                            from (select Subject, RBC, WBC, mean(RBC) over () as MeanRBC,
                                         mean(WBC) over () as MeanWBC from blood10)""")
    out.print(df, "26-9", "Listing of PERCENTAGES")
    return {"percentages": df}
