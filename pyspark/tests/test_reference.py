"""PySpark results compared with an independent pandas / plain-Python reference.

No SAS runtime was available, so **expected values come from these reference
implementations, not from SAS output**.  Inputs are read straight from ``Data/`` or from the
DATALINES in the SAS source with pandas / ``str.split`` (not with ``common.sas_input``);
LEARN tables are read with ``pandas.read_parquet``.  At least one program per chapter is
checked for row count, columns and key values.
"""

import datetime as dt
import math
import re

import numpy as np
import pandas as pd
import pytest

from common import learn
from common.paths import DATA_DIR, REPO_DIR

SAS = (REPO_DIR / "Example code" / "Programs Used in the Second Edition.sas").read_text(encoding="latin-1")
SOL = (REPO_DIR / "Example code" / "Solutions_to_Odd_Numbered_problems.sas").read_text(encoding="latin-1")


def sas_block(number: str, text: str = SAS) -> str:
    parts = re.split(r"^\*(\d+-\d+)\s*;", text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))[number]


def sas_datalines(number: str, text: str = SAS) -> list[str]:
    block = sas_block(number, text)
    m = re.search(r"^(?:datalines|cards)\s*;\s*\n(.*?)^\s*;", block, re.M | re.S | re.I)
    return [ln for ln in m.group(1).splitlines() if ln.strip()]


def num(token: str):
    return np.nan if token == "." else float(token)


def spark_pd(df):
    return df if isinstance(df, pd.DataFrame) else df.toPandas()


def lpd(name: str) -> pd.DataFrame:
    return pd.read_parquet(learn.path(name))


def raw(file_name: str, names, **kw) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / file_name, sep=r"\s+", header=None, names=names, na_values=".", **kw)


def assert_close(got, expected, tol=1e-9):
    assert list(got) == pytest.approx(list(expected), abs=tol, nan_ok=True)


def freq_dict(df, var):
    return {r[var]: r["Frequency"] for _, r in spark_pd(df).iterrows()}


# ---------------------------------------------------------------- chapters 1-6: reading data
def test_ch01_veggies(run):
    r = run("1-1")
    ref = raw("veggies.txt", ["Name", "Code", "Days", "Number", "Price"])
    ref["CostPerSeed"] = ref["Price"] / ref["Number"]
    got = spark_pd(r["veg"])
    assert list(got.columns) == list(ref.columns) and len(got) == len(ref)
    assert_close(got["CostPerSeed"], ref["CostPerSeed"])
    assert freq_dict(r["freq"], "Name") == ref["Name"].value_counts().to_dict()
    means = spark_pd(r["means"]).set_index("Variable")
    for v in ("Price", "Days"):
        assert means.loc[v, "Mean"] == pytest.approx(ref[v].mean())
        assert means.loc[v, "StdDev"] == pytest.approx(ref[v].std())


def test_ch02_demographic_means(run):
    r = run("2-1")
    ref = raw("Mydata.txt", ["Gender", "Age", "Height", "Weight"])
    means = spark_pd(r["means"]).set_index("Variable")
    for v in ("Age", "Height", "Weight"):
        assert means.loc[v, "N"] == ref[v].count()
        assert means.loc[v, "Mean"] == pytest.approx(ref[v].mean())
        assert means.loc[v, "Min"] == ref[v].min() and means.loc[v, "Max"] == ref[v].max()


def test_ch03_list_input(run):
    got = spark_pd(run("3-1")["demographics"])
    ref = raw("Mydata.txt", ["Gender", "Age", "Height", "Weight"])
    pd.testing.assert_frame_equal(got, ref, check_dtype=False)


def test_ch04_permanent_dataset(run):
    got = spark_pd(run("4-1")["test_scores"])
    lines = [ln.split() for ln in sas_datalines("4-1")]
    assert list(got.columns) == ["ID", "Name", "Score1", "Score2", "Score3"]
    assert got["ID"].tolist() == [t[0] for t in lines]
    assert got["Name"].tolist() == [t[4] for t in lines]
    assert got[["Score1", "Score2", "Score3"]].values.tolist() == [[float(x) for x in t[1:4]] for t in lines]


def test_ch05_formatted_listing(run):
    got = spark_pd(run("5-3")["formatted"])
    survey = lpd("survey")
    assert len(got) == len(survey)
    assert got["Gender"].tolist() == survey["Gender"].map({"M": "Male", "F": "Female"}).tolist()


def test_ch06_excel_import(run):
    r = run("6-3")
    ref = pd.read_excel(DATA_DIR / "Wages.xls", sheet_name="Permanent")
    got = spark_pd(r["permanent"])
    assert len(got) == len(ref)
    means = spark_pd(r["means"]).set_index("Variable")
    assert means.loc["Wage", "Mean"] == pytest.approx(ref["Wage"].mean())
    assert means.loc["Hours_Worked", "Mean"] == pytest.approx(
        ref[[c for c in ref.columns if "Hours" in str(c)][0]].mean()
    )


# ---------------------------------------------------------------- chapters 7-13: DATA step logic
def test_ch07_conditional_agegroup(run):
    got = spark_pd(run("7-1")["conditional"])
    ages = [num(ln.split()[0]) for ln in sas_datalines("7-1")]
    # In SAS a missing value compares lower than any number, so "if Age lt 20" is true for it.
    expected = [1 if math.isnan(a) or a < 20 else 2 if a < 40 else 3 if a < 60 else 4 for a in ages]
    assert len(got) == 10
    assert_close(got["AgeGroup"], expected)


def test_ch08_retain_total(run):
    got = spark_pd(run("8-5")["revenue"])
    rev = [
        np.nan if t.split()[1] == "." else float(t.split()[1].strip("$").replace(",", "")) for t in sas_datalines("8-5")
    ]
    assert_close(got["Revenue"], rev)
    assert_close(got["Total"], pd.Series(rev).fillna(0).cumsum())


def test_ch09_date_informats(run):
    got = spark_pd(run("9-1")["four_dates"])
    lines = (DATA_DIR / "dates.txt").read_text().splitlines()
    assert len(got) == len([ln for ln in lines if ln.strip()])
    assert got["DOB"].tolist() == [dt.datetime.strptime(ln[4:14], "%m/%d/%Y").date() for ln in lines if ln.strip()]
    assert got["LastDate"].tolist() == [dt.datetime.strptime(ln[33:42], "%d%b%Y").date() for ln in lines if ln.strip()]


def test_ch09_mdy_substitute(run):
    got = spark_pd(run("9-8")["substitute"])
    src = lpd("month_day_year")
    expected = [
        dt.date(int(y), int(m), 15 if pd.isna(d) else int(d)) for m, d, y in zip(src["Month"], src["Day"], src["Year"])
    ]
    assert got["Date"].tolist() == expected


def test_ch10_merge_in_flags(run):
    from datasets.create_datasets import work

    r = run("10-11")
    emp, hours = set(spark_pd(work("employee"))["ID"]), set(spark_pd(work("hours"))["ID"])
    both = spark_pd(r["in_both"])
    missing = spark_pd(r["missing_name"])
    assert list(missing.columns) == ["ID", "JobClass", "Hours"]
    assert "Name" in both.columns
    assert both["ID"].tolist() == sorted(emp & hours) and len(both)
    assert missing["ID"].tolist() == sorted(hours - emp) and len(missing)


def test_ch11_numeric_functions(run):
    got = spark_pd(run("11-1")["truncate"])
    rows = [[float(x) for x in ln.split()] for ln in sas_datalines("11-1")]
    assert_close(got["Age"], [math.trunc(a) for a, _, _ in rows])
    assert_close(got["WtKg"], [round(w / 2.2, 1) for _, w, _ in rows], 1e-9)
    assert_close(got["Weight"], [math.floor(w + 0.5) for _, w, _ in rows])
    assert_close(got["Next_Dollar"], [math.ceil(c) for _, _, c in rows])


def test_ch11_largest(run):
    got = spark_pd(run("11-5")["three_large"])
    qs = [f"Q{i}" for i in range(1, 11)]
    expected = got[qs].apply(lambda r: r.dropna().nlargest(3).sum(), axis=1)
    assert_close(got["SumThree"], expected)


def test_ch12_compress_and_lengthn(run):
    phone = spark_pd(run("12-6")["phone"])
    assert phone["PhoneNumber"].tolist() == [re.sub(r"[ ()\-.]", "", p) for p in phone["Phone"]]
    long_names = spark_pd(run("12-1")["long_names"])
    sales = lpd("sales")
    assert long_names["Name"].tolist() == [n for n in sales["Name"] if len(n.rstrip()) > 12]


def test_ch13_arrays(run):
    new = spark_pd(run("13-1")["new"])
    spss = lpd("spss").replace(999, np.nan)
    for c in ("Height", "Weight", "Age"):
        assert_close(new[c], spss[c])
    temp = spark_pd(run("13-5")["temp"])
    f = [float(x) for ln in sas_datalines("13-5") for x in ln.split()]
    assert len(f) == 24 and len(temp) == 1
    assert_close([temp[f"Celsius{i}"][0] for i in range(1, 25)], [(x - 32) / 1.8 for x in f])


# ---------------------------------------------------------------- chapters 14-20: procedures
def test_ch14_print_sales(run):
    got = spark_pd(run("14-1")["sales"])
    ref = lpd("sales")
    assert len(got) == len(ref) and list(got.columns) == list(ref.columns)
    assert got["TotalSales"].sum() == pytest.approx(ref["TotalSales"].sum())


def test_ch15_report_display(run):
    got = spark_pd(run("15-5")["report"])
    ref = lpd("medical")
    assert list(got.columns) == ["HR", "Weight"]
    assert_close(got["HR"], ref["HR"])


def test_ch16_means_all_numeric(run):
    got = spark_pd(run("16-1")["means"]).set_index("Variable")
    blood = lpd("blood")
    numeric = [c for c in blood.columns if pd.api.types.is_numeric_dtype(blood[c])]
    assert list(got.index) == numeric
    for c in numeric:
        assert got.loc[c, "N"] == blood[c].count()
        assert got.loc[c, "Mean"] == pytest.approx(blood[c].mean(), rel=1e-6)
        assert got.loc[c, "StdDev"] == pytest.approx(blood[c].std(), rel=1e-6)


def test_ch16_means_class_with_format(run):
    got = spark_pd(run("16-5")["means"])
    blood = lpd("blood").dropna(subset=["Chol"])
    blood["G"] = np.where(blood["Chol"] < 200, "Low", "High")
    for _, row in got.iterrows():
        sub = blood[blood["G"] == row["Chol"]][row["Variable"]]
        assert row["N"] == sub.count()
        assert row["NMiss"] == sub.isna().sum()
        assert row["Mean"] == pytest.approx(sub.mean(), abs=0.05)
        assert row["Median"] == pytest.approx(sub.median(), abs=0.05)


def test_ch17_one_way_freq(run):
    r = run("17-1")
    survey = lpd("survey")
    likert = {"1": "Strongly disagree", "2": "Disagree", "3": "No opinion", "4": "Agree", "5": "Strongly agree"}
    labels = {"Gender": {"M": "Male", "F": "Female"}, "Ques1": likert, "Ques5": likert}
    for v in ("Gender", "Ques1", "Ques5"):
        got = spark_pd(r[v])
        counts = survey[v].map(labels[v]).value_counts()
        assert freq_dict(r[v], v) == counts.to_dict()
        assert got["Percent"].sum() == pytest.approx(100)
        assert got["CumFrequency"].iloc[-1] == counts.sum()


def test_ch18_tabulate_counts(run):
    cells = spark_pd(run("18-5")["cells"])
    blood = lpd("blood")
    assert len(cells) == (blood["Gender"].nunique() + 1) * (blood["BloodType"].nunique() + 1)
    xtab = pd.crosstab(blood["Gender"], blood["BloodType"], margins=True)
    assert sorted(cells["Value"].tolist()) == sorted(float(v) for v in xtab.values.ravel())


def test_ch19_extreme_obs(run):
    got = spark_pd(run("19-4")["extremeobs"])
    rbc = lpd("blood")["RBC"].dropna()
    assert_close(got["Lowest"], rbc.nsmallest(5).sort_values())
    assert sorted(got["Highest"]) == pytest.approx(sorted(rbc.nlargest(5)))


def test_ch20_bar_chart_data(run):
    r = run("20-1")
    assert r["png"].exists() and r["png"].stat().st_size > 0
    got = spark_pd(r["data"]).set_index("BloodType")["value"].to_dict()
    assert got == lpd("blood")["BloodType"].value_counts().to_dict()


# ---------------------------------------------------------------- chapters 21-27: advanced
def test_ch21_end_of_file_total(run):
    r = run("21-5")
    lines = [ln for ln in (DATA_DIR / "month.txt").read_text().splitlines() if ln.strip()]
    assert r["year_total"] == pytest.approx(sum(float(ln[4:8]) for ln in lines))


def test_ch22_user_format_groups(run):
    got = freq_dict(run("22-1")["freq"], "Age")
    ages = lpd("survey")["Age"].dropna()
    groups = pd.cut(ages, [0, 20, 40, 60, np.inf], right=False, labels=["< 20", "20 to 39", "40 to 59", "60+"])
    assert got == {k: v for k, v in groups.value_counts().items() if v}


def test_ch23_wide_to_long(run):
    got = spark_pd(run("23-1")["manyper"])
    ref = (
        lpd("oneper")
        .melt(id_vars="Subj", value_vars=["Dx1", "Dx2", "Dx3"], var_name="Visit", value_name="Diagnosis")
        .dropna()
    )
    ref["Visit"] = ref["Visit"].str[2].astype(float)
    ref = ref.sort_values(["Subj", "Visit"]).reset_index(drop=True)[["Subj", "Visit", "Diagnosis"]]
    pd.testing.assert_frame_equal(got[["Subj", "Visit", "Diagnosis"]], ref, check_dtype=False)


def test_ch24_first_last(run):
    clinic = lpd("clinic").sort_values(["ID", "VisitDate"], kind="stable")
    last = spark_pd(run("24-1")["last"])
    ref = clinic.groupby("ID", sort=True).tail(1).reset_index(drop=True)
    assert last["ID"].tolist() == ref["ID"].tolist()
    assert last["VisitDate"].tolist() == ref["VisitDate"].tolist()
    counts = spark_pd(run("24-3")["counts"]).set_index("ID")
    vc = lpd("clinic")["ID"].value_counts()
    assert counts["COUNT"].to_dict() == vc.to_dict()
    assert_close(counts["Percent"], (100 * vc / vc.sum())[counts.index])


def test_ch25_macro_generate(run):
    got = spark_pd(run("25-4")["generate"])
    assert got["Subj"].tolist() == list(range(1, len(got) + 1))


def test_ch26_sql(run):
    health = lpd("health")
    got = spark_pd(run("26-1")["result"])
    ref = health[health["Height"] > 65][["Subj", "Height", "Weight"]].reset_index(drop=True)
    pd.testing.assert_frame_equal(got, ref, check_dtype=False)
    cart = spark_pd(run("26-5")["result"])
    assert len(cart) == len(health) * len(lpd("demographic"))


def test_ch27_prxmatch(run):
    r = run("27-1")
    values = [ln[:11].strip() for ln in sas_datalines("27-1")]  # INPUT SS $11. reads 11 columns
    bad = [v for v in values if not re.search(r"\d\d\d-\d\d-\d\d\d\d", v)]
    assert spark_pd(r["invalid"])["SS"].tolist() == bad


# ---------------------------------------------------------------- odd-numbered solutions
def test_solution_2_5(run):
    got = spark_pd(run("2-5", "solution")["xyz"])
    assert_close(got["Sum"], got["X"] + got["Y"] + got["Z"])


def test_solution_21_7_switches_files(run):
    got = spark_pd(run("21-7", "solution")["prob21_7"])
    expected = [
        [float(x) for x in ln.split()]
        for f in ("file_a.txt", "file_b.txt")
        for ln in (DATA_DIR / f).read_text().splitlines()[1:]
        if ln.strip()
    ]
    assert got.values.tolist() == expected


def test_solution_23_1_parallel_arrays(run):
    got = spark_pd(run("23-1", "solution")["long"])
    wide = lpd("wide")
    assert len(got) == 5 * len(wide)
    first = wide.iloc[0]
    assert got.iloc[:5]["X"].tolist() == [first[f"X{i}"] for i in range(1, 6)]


def test_solution_24_3_counts(run):
    got = spark_pd(run("24-3", "solution")["countit"]).set_index("Symbol")["N_Days"].to_dict()
    assert got == lpd("dailyprices")["Symbol"].value_counts().to_dict()


def test_solution_27_3_phone_pattern(run):
    r = run("27-3", "solution")
    values = spark_pd(r["data"])["Phone"].tolist()
    bad = [v for v in values if not re.search(r"\d\d\d\.\d\d\d\.\d\d\d\d", v)]
    assert spark_pd(r["invalid"])["Phone"].tolist() == bad
