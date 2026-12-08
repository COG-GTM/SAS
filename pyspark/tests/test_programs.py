"""Execute every registered book program and odd-numbered solution (all chapters 1-27).

Each test runs the PySpark port end to end and checks that every DataFrame it returns can
be materialised and has columns.  Value-level checks live in ``test_reference.py``.
"""

import importlib
import re

import pandas as pd
import pytest
from pyspark.sql import DataFrame

import run_all
from common.paths import REPO_DIR
from common.registry import PARTIAL, REGISTRY, SKIPPED

for _name in run_all.modules([]):
    importlib.import_module(_name)

ENTRIES = sorted(REGISTRY, key=lambda p: (p.kind, *map(int, p.number.split("-"))))


def _sas_ids(file_name: str) -> set[str]:
    text = (REPO_DIR / "Example code" / file_name).read_text(encoding="latin-1")
    return {f"{int(a)}-{int(b)}" for a, b in re.findall(r"^\*(\d+)[-.](\d+)\s*;", text, re.M)}


def test_registry_covers_every_sas_program():
    """Every ``*n-m;`` program header in the SAS files has exactly one registry entry."""
    for kind, file_name in (
        ("program", "Programs Used in the Second Edition.sas"),
        ("solution", "Solutions_to_Odd_Numbered_problems.sas"),
    ):
        registered = [p.number for p in REGISTRY if p.kind == kind]
        assert len(registered) == len(set(registered)), kind
        assert set(registered) == _sas_ids(file_name), kind


def test_partial_and_skipped_entries_have_reasons():
    for p in REGISTRY:
        if p.status in (PARTIAL, SKIPPED):
            assert p.note, (p.kind, p.number)


@pytest.mark.parametrize("entry", [p for p in ENTRIES if p.func], ids=lambda p: f"{p.kind}-{p.number}")
def test_program_runs(run, entry):
    result = run(entry.number, entry.kind)
    assert isinstance(result, dict) and result, "program returned no outputs"
    for key, value in result.items():
        if isinstance(value, DataFrame):
            assert value.columns, key
            value.collect()
        elif isinstance(value, pd.DataFrame):
            assert len(value.columns), key
