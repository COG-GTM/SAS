"""Path handling: maps the book's ``C:\\books\\learning`` paths onto this repository.

Every location can be overridden with an environment variable so the same code runs
locally or on Databricks (e.g. point ``SAS_DATA_DIR`` and ``SAS_LEARN_DIR`` at a
Unity Catalog volume such as ``/Volumes/main/sas/learning``).
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path

PYSPARK_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = PYSPARK_DIR.parent

DATA_DIR = Path(os.environ.get("SAS_DATA_DIR", REPO_DIR / "Data")).resolve()
OUTPUT_DIR = Path(os.environ.get("SAS_OUTPUT_DIR", PYSPARK_DIR / "output")).resolve()
LEARN_DIR = Path(os.environ.get("SAS_LEARN_DIR", OUTPUT_DIR / "learn")).resolve()
REFERENCE_DIR = PYSPARK_DIR / "datasets" / "reference"

_SAS_ROOT = re.compile(r"^[a-z]:[\\/]+books[\\/]+learning[\\/]*", re.IGNORECASE)


@lru_cache(maxsize=None)
def _listing(directory: Path) -> dict[str, Path]:
    return {p.name.lower(): p for p in directory.iterdir()}


def data_file(name: str) -> Path:
    """Resolve a SAS path (``C:\\books\\learning\\Bank.txt``) or bare file name to ``Data/``.

    File names are matched case-insensitively because the SAS programs were written on
    Windows and the files on disk do not always use the same case.
    """
    relative = _SAS_ROOT.sub("", name).replace("\\", "/")
    candidate = DATA_DIR / relative
    if candidate.exists():
        return candidate
    match = _listing(DATA_DIR).get(relative.lower())
    if match is None:
        raise FileNotFoundError(f"{name!r} not found in {DATA_DIR}")
    return match


def output_path(*parts: str) -> Path:
    path = OUTPUT_DIR.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
