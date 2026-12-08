"""``datasets/create_datasets.py`` checked against pandas reads of the raw files.

Expected values come from an independent pandas reference, not from SAS.
"""

import re

import pandas as pd
import pytest

from common import learn
from common.paths import DATA_DIR, REPO_DIR

SAS_SOURCE = (REPO_DIR / "Example code" / "Create_Datasets.sas").read_text(encoding="latin-1")


def datalines_count(table: str) -> int:
    """Number of DATALINES records in ``data learn.<table>;`` of Create_Datasets.sas."""
    m = re.search(rf"^data learn\.{table}\s*;(.*?)^(?:datalines|cards)\s*;\n(.*?)^;", SAS_SOURCE, re.I | re.M | re.S)
    return len([ln for ln in m.group(2).splitlines() if ln.strip()])


ALL_TABLES = 62


def test_every_learn_table_is_written(learn_tables):
    assert len(learn_tables) == ALL_TABLES
    for name in learn_tables:
        assert learn.load(name).count() > 0, name


def test_blood_matches_pandas(learn_tables):
    ref = pd.read_csv(
        DATA_DIR / "blood.txt",
        sep=r"\s+",
        header=None,
        na_values=".",
        names=["Subject", "Gender", "BloodType", "AgeGroup", "WBC", "RBC", "Chol"],
    )
    got = learn.load("blood").toPandas()
    assert len(got) == len(ref) == 1000
    for c in ("WBC", "RBC", "Chol"):
        assert got[c].sum() == pytest.approx(ref[c].sum())
        assert got[c].isna().sum() == ref[c].isna().sum()
    assert got["Gender"].value_counts().to_dict() == ref["Gender"].value_counts().to_dict()
    assert (
        got.groupby("BloodType")["Chol"].mean().round(6).to_dict()
        == ref.groupby("BloodType")["Chol"].mean().round(6).to_dict()
    )


def test_survey_matches_raw_file(learn_tables):
    lines = (DATA_DIR / "survey.txt").read_text().split("\n")
    lines = [ln for ln in lines if ln.strip()]
    got = learn.load("survey").toPandas()
    assert len(got) == len(lines)
    assert got["ID"].tolist() == [ln.split()[0] for ln in lines]
    assert got["Ques1"].tolist() == [ln.split()[4][0] for ln in lines]


@pytest.mark.parametrize(
    "name", ["clinic", "oneper", "test_scores", "bicycles", "sales", "health", "demographic", "inventory", "purchase"]
)
def test_inline_tables_have_one_row_per_datalines_record(learn_tables, name):
    assert learn.load(name).count() == datalines_count(name)


def test_manyper_has_one_row_per_nonmissing_dx(learn_tables):
    oneper = learn.load("oneper").toPandas()
    expected = oneper.melt(id_vars="Subj", value_vars=["Dx1", "Dx2", "Dx3"]).dropna()
    assert learn.load("manyper").count() == len(expected)


def test_generated_tables_have_the_sas_loop_structure(learn_tables):
    """Generated tables use random numbers, so only their structure is checked."""
    assert learn.load("college").count() == 100
    hosp = learn.load("hosp").toPandas()
    assert hosp["Subject"].tolist() == list(range(1, len(hosp) + 1))
    assert (hosp["DischrDate"] >= hosp["AdmitDate"]).all()
