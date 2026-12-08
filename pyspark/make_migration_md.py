"""Regenerate ../MIGRATION.md from the program registry: ``python make_migration_md.py``."""

from __future__ import annotations

import collections
import importlib

import run_all
from common.paths import REPO_DIR
from common.registry import MIGRATED, PARTIAL, REGISTRY, SKIPPED

HEADER = """# SAS to PySpark migration

All SAS programs from *Learning SAS by Example, 2nd Edition* in `Example code/` are ported to
PySpark under [`pyspark/`](pyspark/). The SAS files are unchanged. This table is generated from
the program registry with `python pyspark/make_migration_md.py`.

## Verification policy

No SAS runtime was available. **Expected values in the tests come from an independent pandas /
plain-Python reference, not from SAS output.** Nothing here claims parity with SAS. The tests are:

* `tests/test_programs.py` runs every migrated or partial program and solution end to end.
* `tests/test_reference.py` checks row counts, columns and key values for at least one program per
  chapter (and several solutions) against pandas computations on the raw `Data/` files, the
  DATALINES in the SAS source, or the LEARN Parquet tables.
* `tests/test_common.py` and `tests/test_datasets.py` check the readers, formats, dates,
  DATA step helpers and `create_datasets.py` against pandas and the standard library.

Status meanings:

* **migrated**: the logic is ported and runs.
* **partial**: the port runs, but part of the SAS behaviour cannot be reproduced. The reason is
  given, for example the SAS random-number streams (RANUNI/RAND), SPEDIS, SASHELP.HEART, or
  listing-only layout options.
* **skipped**: there is nothing to run. The SAS source is commented out, is pseudo-code or a
  fragment, or depends on a file that does not exist. The reason is given.

## Mapping summary

| SAS construct | PySpark |
|---|---|
| DATA step, IF/WHERE, arrays, DO loops | DataFrame column expressions, Python loops over column lists (`common/datastep.py`) |
| INPUT (list, column, formatted, `@`, `@@`, `#n`, `/`), INFILE options, DATALINES | `common/sas_input.py` |
| RETAIN, LAG/DIF, FIRST./LAST., OUTPUT | window functions (`lag`, running sums, `by_flags`), `explode` |
| SET, MERGE, UPDATE, PROC SQL | `unionByName`, joins, `spark.sql` |
| PROC MEANS/FREQ/UNIVARIATE/TABULATE/REPORT/PRINT | `common/procs.py` + `common/report.py` (HTML/CSV/TXT under `pyspark/output/`) |
| PROC SORT/TRANSPOSE/RANK/SURVEYSELECT/TTEST | `orderBy`/`dropDuplicates`, pivot/stack, `percent_rank`, sampling, SciPy |
| PROC FORMAT, informats, dates (MDY, INTCK, INTNX, YRDIF) | `common/formats.py`, `common/dates.py` |
| Macros, CALL SYMPUT | parameterised Python functions, collected values |
| PRX functions | `rlike`, `regexp_extract`, `regexp_replace` |
| PROC SGPLOT, ODS | matplotlib PNGs and HTML (`common/charts.py`, `common/report.py`) |
| LIBNAME LEARN | Parquet tables (`common/learn.py`, `SAS_LEARN_DIR`) |

`C:\\books\\learning\\...` paths are mapped case-insensitively to `Data/`. On Databricks, set
`SAS_DATA_DIR`, `SAS_LEARN_DIR` and `SAS_OUTPUT_DIR` to volume paths. `get_spark()` reuses the
active session.

## Running

```bash
cd pyspark
pip install -r requirements.txt          # PySpark 4 needs JDK 17
python -m datasets.create_datasets       # LEARN library -> output/learn/<table>/ (Parquet)
python run_all.py                        # every program and solution (or: python run_all.py ch03 solutions.ch12)
python -m pytest tests                   # full test-suite
```
"""


def main() -> None:
    for name in run_all.modules([]):
        importlib.import_module(name)
    lines = [HEADER, "## Coverage\n", "| Source | Total | migrated | partial | skipped |", "|---|---|---|---|---|"]
    groups = {
        "program": "Programs Used in the Second Edition.sas",
        "solution": "Solutions_to_Odd_Numbered_problems.sas",
    }
    grand = collections.Counter()
    for kind, src in groups.items():
        c = collections.Counter(p.status for p in REGISTRY if p.kind == kind)
        grand.update(c)
        lines.append(f"| `{src}` | {sum(c.values())} | {c[MIGRATED]} | {c[PARTIAL]} | {c[SKIPPED]} |")
    lines.append(
        f"| **All** | **{sum(grand.values())}** | **{grand[MIGRATED]}** | **{grand[PARTIAL]}** | **{grand[SKIPPED]}** |"
    )
    lines.append(
        "\n`Create_Datasets.sas` is ported to `pyspark/datasets/create_datasets.py`. All of its LEARN "
        "tables are written. Tables generated with RANUNI/RANNOR/RAND keep the SAS structure, "
        "but their values come from NumPy and differ from SAS.\n"
    )
    for kind, title in (("program", "Book programs"), ("solution", "Odd-numbered solutions")):
        lines += [
            f"## {title}\n",
            "| SAS program | PySpark module | Function | Status | Notes |",
            "|---|---|---|---|---|",
        ]
        entries = sorted((p for p in REGISTRY if p.kind == kind), key=lambda p: tuple(map(int, p.number.split("-"))))
        for p in entries:
            path = "pyspark/" + p.module.replace(".", "/") + ".py"
            note = p.note.replace("|", "\\|")
            lines.append(f"| {p.number} | `{path}` | {f'`{p.name}`' if p.name else '-'} | {p.status} | {note} |")
        lines.append("")
    (REPO_DIR / "MIGRATION.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
