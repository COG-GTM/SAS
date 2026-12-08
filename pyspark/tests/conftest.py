"""Test configuration: put ``pyspark/`` on the path and write all output to a temp dir."""

import os
import sys
import tempfile
from pathlib import Path

PYSPARK_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PYSPARK_DIR))
os.environ["SAS_OUTPUT_DIR"] = tempfile.mkdtemp(prefix="sas_pyspark_tests_")
os.environ.pop("SAS_LEARN_DIR", None)
os.environ.setdefault("MPLBACKEND", "Agg")

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def spark():
    from common.session import get_spark

    return get_spark()


@pytest.fixture(scope="session")
def learn_tables(spark):
    from datasets import create_datasets

    return create_datasets.main()


@pytest.fixture(scope="session")
def run(learn_tables):
    """Run a registered program/solution once per session and cache its result dict."""
    import importlib

    import run_all
    from common.registry import REGISTRY

    for name in run_all.modules([]):
        importlib.import_module(name)
    by_key = {(p.kind, p.number): p for p in REGISTRY}
    cache = {}

    def _run(number: str, kind: str = "program"):
        if (kind, number) not in cache:
            cache[kind, number] = by_key[kind, number].func()
        return cache[kind, number]

    return _run
