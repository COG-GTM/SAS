"""Unit tests for ``common``.

Expected values come from pandas / the Python standard library (an independent reference
implementation), not from running SAS - no SAS runtime was available.
"""

import datetime as dt
import re

import pandas as pd
import pytest
from pyspark.sql import functions as F

from common.dates import intck, intnx, mdy, weekday, yrdif
from common.datastep import N, by_flags, dif, lag, running_sum, sas_mean, with_n
from common.formats import put, value_format, invalue_format
from common.paths import DATA_DIR, data_file
from common.sas_input import datalines, infile


def rows(df):
    return [tuple(r) for r in df.collect()]


def test_data_file_is_case_insensitive():
    assert data_file(r"C:\books\learning\Bank.txt") == DATA_DIR / "bank.txt"
    assert data_file(r"c:\BOOKS\Learning\VEGGIES.TXT").name == "veggies.txt"


def test_list_input_matches_pandas(spark):
    got = infile(spark, r"C:\books\learning\scores.txt", "Gender $ English History Math Science").toPandas()
    ref = pd.read_csv(
        DATA_DIR / "scores.txt",
        sep=r"\s+",
        header=None,
        na_values=".",
        names=["Gender", "English", "History", "Math", "Science"],
    )
    pd.testing.assert_frame_equal(got, ref, check_dtype=False)


def test_column_input_with_pad_matches_read_fwf(spark):
    got = infile(
        spark, r"C:\books\learning\Short.txt", "Subject $ 1-3 Name $ 4-19 Quiz1 20-22 Quiz2 23-25 Quiz3 26-28", pad=True
    ).toPandas()
    ref = pd.read_fwf(
        DATA_DIR / "short.txt",
        colspecs=[(0, 3), (3, 19), (19, 22), (22, 25), (25, 28)],
        header=None,
        names=["Subject", "Name", "Quiz1", "Quiz2", "Quiz3"],
        dtype={"Subject": str},
    )
    assert len(got) == len(ref)
    assert got["Subject"].tolist() == ref["Subject"].tolist()
    pd.testing.assert_frame_equal(got[["Quiz1", "Quiz2", "Quiz3"]], ref[["Quiz1", "Quiz2", "Quiz3"]], check_dtype=False)


def test_dsd_csv_matches_pandas(spark):
    got = infile(
        spark,
        r"C:\books\learning\employee.csv",
        "ID : $3. Name : $20. Depart : $8. DateHire : mmddyy10. Salary : dollar8.",
        dsd=True,
        missover=True,
    ).toPandas()
    ref = pd.read_csv(
        DATA_DIR / "employee.csv", header=None, names=["ID", "Name", "Depart", "DateHire", "Salary"], dtype={"ID": str}
    )
    assert got["ID"].tolist() == ref["ID"].tolist()
    assert got["Name"].tolist() == ref["Name"].tolist()
    assert got["Salary"].tolist() == ref["Salary"].str.replace(r"[$,]", "", regex=True).astype(float).tolist()
    assert got["DateHire"].tolist() == pd.to_datetime(ref["DateHire"], format="%m/%d/%Y").dt.date.tolist()


def test_flowover_and_missover(spark):
    # FLOWOVER: a short record takes the rest of its values from the next line; the next
    # observation then starts on the following line.
    lines = [ln.split() for ln in (DATA_DIR / "missing.txt").read_text().splitlines()]
    flow, i = [], 0
    while i < len(lines):
        vals = list(lines[i])
        while len(vals) < 3 and i + 1 < len(lines):
            i += 1
            vals += lines[i]
        if len(vals) >= 3:
            flow.append(tuple(float(v) for v in vals[:3]))
        i += 1
    assert rows(infile(spark, r"C:\books\learning\Missing.txt", "x y z")) == flow
    lines = (DATA_DIR / "missing.txt").read_text().splitlines()
    miss = [tuple(float(t) for t in ln.split()) + (None,) * (3 - len(ln.split())) for ln in lines]
    assert rows(infile(spark, r"C:\books\learning\Missing.txt", "x y z", missover=True)) == miss


def test_double_trailing_at(spark):
    df = datalines(spark, "X Y @@", "1 2  3 4  5 7\n8 9\n")
    assert rows(df) == [(1.0, 2.0), (3.0, 4.0), (5.0, 7.0), (8.0, 9.0)]


def test_multiple_lines_per_observation(spark):
    df = infile(
        spark,
        r"C:\books\Learning\Health.txt",
        "#1 @1 Subj $3. @4 DOB mmddyy10. @14 Weight 3. #2 @4 HR 3. @7 SBP 3. @10 DBP 3.",
        pad=True,
    )
    lines = (DATA_DIR / "health.txt").read_text().splitlines()
    assert df.count() == len(lines) // 2
    first = df.first()
    assert first.Subj == lines[0][:3]
    assert first.DOB == dt.datetime.strptime(lines[0][3:13], "%m/%d/%Y").date()
    assert first.HR == float(lines[1][3:6])


@pytest.mark.parametrize(
    "value, fmt, expected",
    [
        (1234.5, "dollar10.2", " $1,234.50"),
        (42, "z5.", "00042"),
        (123456789, "ssn11.", "123-45-6789"),
        (dt.date(2006, 10, 21), "date9.", "21OCT2006"),
        (dt.date(2006, 10, 21), "mmddyy10.", "10/21/2006"),
        (dt.date(2006, 10, 21), "worddate.", "  October 21, 2006"),
    ],
)
def test_sas_formats(value, fmt, expected):
    assert put(value, fmt).strip() == expected.strip()


def test_value_and_invalue_formats():
    age = value_format("age", "low-<30 = 'Young' 30-<60 = 'Middle' 60-high = 'Old' . = 'Missing'")
    assert [age(v) for v in (10, 30, 59.9, 60, None)] == ["Young", "Middle", "Middle", "Old", "Missing"]
    grade = invalue_format("g", "'A' = 95 'B' = 85 other = _same_", upcase=True)
    assert [grade(v) for v in ("a", "B", "72")] == [95.0, 85.0, 72.0]


def test_date_functions(spark):
    pairs = [(dt.date(2005, 1, 31), dt.date(2006, 3, 1)), (dt.date(2006, 12, 31), dt.date(2007, 1, 1))]
    df = spark.createDataFrame(pairs, "a date, b date")
    df = df.select(
        intck("month", "a", "b").alias("m"),
        intck("year", "a", "b").alias("y"),
        intck("qtr", "a", "b").alias("q"),
        intnx("month", "a", 1, "sameday").alias("same"),
        intnx("month", "a", 1).alias("begin"),
        weekday("a").alias("wd"),
        mdy(F.lit(2), F.lit(29), F.lit(2004)).alias("leap"),
    )
    got = df.collect()
    for (a, b), r in zip(pairs, got):
        assert r.m == (b.year - a.year) * 12 + b.month - a.month
        assert r.y == b.year - a.year
        assert r.q == (b.year - a.year) * 4 + (b.month - 1) // 3 - (a.month - 1) // 3
        assert r.wd == a.isoweekday() % 7 + 1
        nxt = (pd.Timestamp(a) + pd.offsets.DateOffset(months=1)).date()
        assert r.same == nxt
        assert r.begin == nxt.replace(day=1)
        assert r.leap == dt.date(2004, 2, 29)


def test_yrdif_age(spark):
    df = spark.createDataFrame([(dt.date(1950, 10, 21), dt.date(2006, 11, 11))], "a date, b date")
    assert df.select(F.floor(yrdif("a", "b", "AGE"))).first()[0] == 56


def test_lag_dif_first_last_match_pandas(spark):
    pdf = pd.DataFrame({"ID": ["a", "a", "b", "b", "b", "c"], "x": [1.0, 3.0, 2.0, None, 8.0, 5.0]})
    df = with_n(spark.createDataFrame(pdf))
    df = (
        by_flags(df, ["ID"])
        .withColumn("lag", lag("x"))
        .withColumn("dif", dif("x"))
        .withColumn("cum", running_sum("x"))
        .withColumn("mean", sas_mean("x", "lag"))
    )
    got = df.orderBy(N).toPandas()
    assert got["lag"].tolist()[1:] == pytest.approx(pdf["x"].shift().tolist()[1:], nan_ok=True)
    assert got["dif"].tolist() == pytest.approx(pdf["x"].diff().tolist(), nan_ok=True)
    assert got["cum"].tolist() == pdf["x"].fillna(0).cumsum().tolist()
    assert got["FIRST_ID"].tolist() == (pdf["ID"] != pdf["ID"].shift()).tolist()
    assert got["LAST_ID"].tolist() == (pdf["ID"] != pdf["ID"].shift(-1)).tolist()
    assert got["mean"].tolist() == pytest.approx(
        pdf[["x"]].assign(l=pdf["x"].shift()).mean(axis=1).tolist(), nan_ok=True
    )


def test_regex_helpers_match_python_re(spark):
    values = ["123-45-6789", "123456789", "123-ab-9876"]
    df = spark.createDataFrame([(v,) for v in values], "s string")
    got = [r[0] for r in df.select(F.col("s").rlike(r"\d\d\d-\d\d-\d\d\d\d")).collect()]
    assert got == [bool(re.search(r"\d\d\d-\d\d-\d\d\d\d", v)) for v in values]
