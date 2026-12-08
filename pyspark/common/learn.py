"""The ``LEARN`` library (``libname learn 'c:\\books\\learning'``) stored as Parquet.

Tables are written to ``SAS_LEARN_DIR`` (default ``pyspark/output/learn``).  On
Databricks, point ``SAS_LEARN_DIR`` at a volume path.  Each table is written as a
single file so that a plain read returns rows in their original (SAS) order.
"""

from __future__ import annotations

from pathlib import Path

from pyspark.sql import DataFrame

from .paths import LEARN_DIR, OUTPUT_DIR
from .session import get_spark


def path(name: str, lib: str = "learn") -> str:
    """Location of ``lib.name``; libraries other than LEARN live under ``SAS_OUTPUT_DIR``."""
    root = LEARN_DIR if lib.lower() == "learn" else OUTPUT_DIR / lib.lower()
    return str(root / name.lower())


def exists(name: str, lib: str = "learn") -> bool:
    return (Path(path(name, lib)) / "_SUCCESS").exists()


def save(df: DataFrame, name: str, lib: str = "learn") -> DataFrame:
    df.coalesce(1).write.mode("overwrite").parquet(path(name, lib))
    return df


def load(name: str, lib: str = "learn") -> DataFrame:
    if lib.lower() == "learn" and not exists(name):
        from datasets import create_datasets

        create_datasets.main()
    return get_spark().read.parquet(path(name, lib))


def members(lib: str = "learn") -> list[str]:
    """Data sets in a library (PROC CONTENTS DATA=lib._ALL_ NODS)."""
    root = Path(path("x", lib)).parent
    return sorted(p.name.upper() for p in root.iterdir() if (p / "_SUCCESS").exists()) if root.exists() else []


def sashelp(name: str) -> DataFrame:
    """SASHELP sample tables shipped with SAS (only IRIS is used), stored as reference CSVs."""
    from .paths import REFERENCE_DIR

    return get_spark().read.csv(str(REFERENCE_DIR / f"{name.lower()}.csv"), header=True, inferSchema=True)
