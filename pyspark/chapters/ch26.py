"""Chapter 26: Introducing the Structured Query Language (PROC SQL -> spark.sql)."""

from common import learn
from common.registry import PARTIAL, program, skip
from common.report import Output
from common.session import get_spark

out = Output("ch26")
skip(__name__, "26-10", "Commented-out demonstration program (UNION ALL CORRESPONDING sketch, no QUIT/semicolon)")


def sql(query: str):
    spark = get_spark()
    for name in ("health", "demographic", "insurance"):
        learn.load(name).createOrReplaceTempView(name)
    return spark.sql(query)


@program("26-1")
def program_26_1():
    """SELECT columns with WHERE."""
    df = sql("select Subj, Height, Weight from health where Height > 65")
    out.print(df, "26-1", "Subjects from Health with Height > 65", noobs=True)
    return {"result": df}


@program("26-2")
def program_26_2():
    """SELECT *."""
    return {"result": sql("select * from health where Height > 65")}


@program("26-3")
def program_26_3():
    """CREATE TABLE AS."""
    df = sql("select * from health where Height > 65")
    learn.save(df, "height65", "work")
    return {"height65": df}


@program("26-4")
def program_26_4():
    """Cartesian product."""
    df = sql("""select health.Subj, demographic.Subj, Height, Weight, Name, Gender
                from health, demographic""")
    out.print(df, "26-4", "Demonstrating a Cartesian Product", noobs=True)
    return {"result": df}


@program("26-5")
def program_26_5():
    """Renaming the two Subj columns."""
    df = sql("""select health.Subj as Health_Subj, demographic.Subj as Demog_Subj, Height, Weight, Name, Gender
                from health, demographic""")
    return {"result": df}


@program("26-6")
def program_26_6():
    """Join in the WHERE clause."""
    df = sql("""select H.Subj as Subj_Health, D.Subj as Subj_Demog, Height, Weight, Name, Gender
                from health as H, demographic as D where H.Subj = D.Subj""")
    out.print(df, "26-6", "Matching Subj Numbers from Both Tables", noobs=True)
    return {"result": df}


@program("26-7")
def program_26_7():
    """Inner join with a DATA step MERGE and IN= variables."""
    from common.datastep import merge

    df = merge(
        learn.load("health"), learn.load("demographic"), ["Subj"], in_left="in_Health", in_right="in_Demographic"
    )
    df = df.filter("in_Health and in_Demographic").drop("in_Health", "in_Demographic")
    out.print(df, "26-7", "Performing an Inner Join Using a DATA Step", id="Subj")
    return {"inner": df}


@program("26-8")
def program_26_8():
    """INNER JOIN ... ON."""
    df = sql("""select H.Subj as Subj_Health, D.Subj as Subj_Demog, Height, Weight, Name, Gender
                from health as H inner join demographic as D on H.Subj = D.Subj""")
    return {"result": df}


@program("26-9")
def program_26_9():
    """LEFT, RIGHT and FULL joins."""
    res = {}
    for kind in ("left", "right", "full"):
        df = sql(f"""select H.Subj as Subj_Health, D.Subj as Subj_Demog, Height, Gender
                     from health as H {kind} join demographic as D on H.Subj = D.Subj
                     order by coalesce(H.Subj, D.Subj)""")
        out.print(df, f"26-9_{kind}", f"{kind.title()} Join", noobs=True)
        res[kind] = df
    return res


@program("26-11")
def program_26_11():
    """Summary function with CALCULATED (SAS remerges the mean onto each row)."""
    df = sql("""select Subj, Height, Weight, Ave_Height, 100 * Height / Ave_Height as Percent_Height
                from (select Subj, Height, Weight, mean(Height) over () as Ave_Height from health)""")
    return {"result": df}


@program("26-12")
def program_26_12():
    """ORDER BY."""
    df = sql("select Subj, Height, Weight from health order by Height")
    out.print(df, "26-12", "Listing in Height Order", noobs=True)
    return {"result": df}


@program("26-13", PARTIAL, "SPEDIS replaced by levenshtein()*100/length (as in 12-15); matches may differ from SAS")
def program_26_13():
    """Fuzzy join."""
    df = sql("""select Subj, demographic.Name as Demographic_Name, insurance.Name as Insurance_Name
                from demographic, insurance
                where round(levenshtein(demographic.Name, insurance.Name) * 100 / length(demographic.Name)) <= 25""")
    out.print(df, "26-13", "Example of a Fuzzy Match", noobs=True)
    return {"result": df}
