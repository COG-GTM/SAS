# SAS to PySpark migration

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

`C:\books\learning\...` paths are mapped case-insensitively to `Data/`. On Databricks, set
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

## Coverage

| Source | Total | migrated | partial | skipped |
|---|---|---|---|---|
| `Programs Used in the Second Edition.sas` | 331 | 311 | 9 | 11 |
| `Solutions_to_Odd_Numbered_problems.sas` | 119 | 105 | 9 | 5 |
| **All** | **450** | **416** | **18** | **16** |

`Create_Datasets.sas` is ported to `pyspark/datasets/create_datasets.py`. All of its LEARN tables are written. Tables generated with RANUNI/RANNOR/RAND keep the SAS structure, but their values come from NumPy and differ from SAS.

## Book programs

| SAS program | PySpark module | Function | Status | Notes |
|---|---|---|---|---|
| 1-1 | `pyspark/chapters/ch01.py` | `program_1_1` | migrated |  |
| 1-2 | `pyspark/chapters/ch01.py` | `program_1_2` | migrated |  |
| 2-1 | `pyspark/chapters/ch02.py` | `program_2_1` | migrated |  |
| 2-2 | `pyspark/chapters/ch02.py` | `program_2_2` | migrated |  |
| 3-1 | `pyspark/chapters/ch03.py` | `program_3_1` | migrated |  |
| 3-2 | `pyspark/chapters/ch03.py` | `program_3_2` | migrated |  |
| 3-3 | `pyspark/chapters/ch03.py` | `program_3_3` | migrated |  |
| 3-4 | `pyspark/chapters/ch03.py` | `program_3_4` | migrated |  |
| 3-5 | `pyspark/chapters/ch03.py` | `program_3_5` | migrated |  |
| 3-6 | `pyspark/chapters/ch03.py` | `program_3_6` | migrated |  |
| 3-7 | `pyspark/chapters/ch03.py` | `program_3_7` | migrated |  |
| 3-8 | `pyspark/chapters/ch03.py` | `program_3_8` | migrated |  |
| 3-9 | `pyspark/chapters/ch03.py` | `program_3_9` | migrated |  |
| 3-10 | `pyspark/chapters/ch03.py` | `program_3_10` | migrated |  |
| 3-11 | `pyspark/chapters/ch03.py` | `program_3_11` | migrated |  |
| 3-12 | `pyspark/chapters/ch03.py` | `program_3_12` | migrated |  |
| 4-1 | `pyspark/chapters/ch04.py` | `program_4_1` | migrated |  |
| 4-2 | `pyspark/chapters/ch04.py` | `program_4_2` | migrated |  |
| 4-3 | `pyspark/chapters/ch04.py` | `program_4_3` | migrated |  |
| 4-4 | `pyspark/chapters/ch04.py` | `program_4_4` | migrated |  |
| 4-5 | `pyspark/chapters/ch04.py` | `program_4_5` | migrated |  |
| 4-6 | `pyspark/chapters/ch04.py` | `program_4_6` | migrated |  |
| 4-7 | `pyspark/chapters/ch04.py` | `program_4_7` | migrated |  |
| 4-8 | `pyspark/chapters/ch04.py` | `program_4_8` | migrated |  |
| 5-1 | `pyspark/chapters/ch05.py` | `program_5_1` | migrated |  |
| 5-2 | `pyspark/chapters/ch05.py` | `program_5_2` | migrated |  |
| 5-3 | `pyspark/chapters/ch05.py` | `program_5_3` | migrated |  |
| 5-4 | `pyspark/chapters/ch05.py` | `program_5_4` | migrated |  |
| 5-5 | `pyspark/chapters/ch05.py` | `program_5_5` | migrated |  |
| 5-6 | `pyspark/chapters/ch05.py` | `program_5_6` | migrated |  |
| 5-7 | `pyspark/chapters/ch05.py` | `program_5_7` | migrated |  |
| 5-8 | `pyspark/chapters/ch05.py` | `program_5_8` | migrated |  |
| 5-9 | `pyspark/chapters/ch05.py` | `program_5_9` | migrated |  |
| 5-10 | `pyspark/chapters/ch05.py` | `program_5_10` | migrated |  |
| 5-11 | `pyspark/chapters/ch05.py` | `program_5_11` | migrated |  |
| 6-1 | `pyspark/chapters/ch06.py` | - | skipped | Commented out in the SAS source (needs an interactive Import Wizard step) |
| 6-2 | `pyspark/chapters/ch06.py` | - | skipped | Commented out in the SAS source (Project.Verybig does not exist) |
| 6-3 | `pyspark/chapters/ch06.py` | `program_6_3` | migrated |  |
| 6-4 | `pyspark/chapters/ch06.py` | `program_6_4` | migrated |  |
| 7-1 | `pyspark/chapters/ch07.py` | `program_7_1` | migrated |  |
| 7-2 | `pyspark/chapters/ch07.py` | `program_7_2` | migrated |  |
| 7-3 | `pyspark/chapters/ch07.py` | `program_7_3` | migrated |  |
| 7-4 | `pyspark/chapters/ch07.py` | `program_7_4` | migrated |  |
| 7-5 | `pyspark/chapters/ch07.py` | `program_7_5` | migrated |  |
| 7-6 | `pyspark/chapters/ch07.py` | `program_7_6` | migrated |  |
| 7-7 | `pyspark/chapters/ch07.py` | `program_7_7` | migrated |  |
| 7-8 | `pyspark/chapters/ch07.py` | `program_7_8` | migrated |  |
| 8-1 | `pyspark/chapters/ch08.py` | `program_8_1` | migrated |  |
| 8-2 | `pyspark/chapters/ch08.py` | `program_8_2` | migrated |  |
| 8-3 | `pyspark/chapters/ch08.py` | `program_8_3` | migrated |  |
| 8-4 | `pyspark/chapters/ch08.py` | `program_8_4` | migrated |  |
| 8-5 | `pyspark/chapters/ch08.py` | `program_8_5` | migrated |  |
| 8-6 | `pyspark/chapters/ch08.py` | `program_8_6` | migrated |  |
| 8-7 | `pyspark/chapters/ch08.py` | `program_8_7` | migrated |  |
| 8-8 | `pyspark/chapters/ch08.py` | `program_8_8` | migrated |  |
| 8-9 | `pyspark/chapters/ch08.py` | `program_8_9` | migrated |  |
| 8-10 | `pyspark/chapters/ch08.py` | `program_8_10` | migrated |  |
| 8-11 | `pyspark/chapters/ch08.py` | `program_8_11` | migrated |  |
| 8-12 | `pyspark/chapters/ch08.py` | `program_8_12` | migrated |  |
| 8-13 | `pyspark/chapters/ch08.py` | `program_8_13` | migrated |  |
| 8-14 | `pyspark/chapters/ch08.py` | `program_8_14` | migrated |  |
| 8-15 | `pyspark/chapters/ch08.py` | `program_8_15` | migrated |  |
| 8-16 | `pyspark/chapters/ch08.py` | `program_8_16` | migrated |  |
| 8-17 | `pyspark/chapters/ch08.py` | `program_8_17` | migrated |  |
| 8-18 | `pyspark/chapters/ch08.py` | `program_8_18` | migrated |  |
| 8-19 | `pyspark/chapters/ch08.py` | `program_8_19` | migrated |  |
| 9-1 | `pyspark/chapters/ch09.py` | `program_9_1` | migrated |  |
| 9-2 | `pyspark/chapters/ch09.py` | `program_9_2` | migrated |  |
| 9-3 | `pyspark/chapters/ch09.py` | `program_9_3` | migrated |  |
| 9-4 | `pyspark/chapters/ch09.py` | `program_9_4` | migrated |  |
| 9-5 | `pyspark/chapters/ch09.py` | `program_9_5` | migrated |  |
| 9-6 | `pyspark/chapters/ch09.py` | `program_9_6` | migrated |  |
| 9-7 | `pyspark/chapters/ch09.py` | `program_9_7` | migrated |  |
| 9-8 | `pyspark/chapters/ch09.py` | `program_9_8` | migrated |  |
| 9-9 | `pyspark/chapters/ch09.py` | `program_9_9` | migrated |  |
| 9-10 | `pyspark/chapters/ch09.py` | `program_9_10` | migrated |  |
| 9-11 | `pyspark/chapters/ch09.py` | `program_9_11` | migrated |  |
| 10-1 | `pyspark/chapters/ch10.py` | `program_10_1` | migrated |  |
| 10-2 | `pyspark/chapters/ch10.py` | `program_10_2` | migrated |  |
| 10-3 | `pyspark/chapters/ch10.py` | `program_10_3` | migrated |  |
| 10-4 | `pyspark/chapters/ch10.py` | `program_10_4` | migrated |  |
| 10-5 | `pyspark/chapters/ch10.py` | `program_10_5` | migrated |  |
| 10-6 | `pyspark/chapters/ch10.py` | `program_10_6` | migrated |  |
| 10-7 | `pyspark/chapters/ch10.py` | `program_10_7` | migrated |  |
| 10-8 | `pyspark/chapters/ch10.py` | `program_10_8` | migrated |  |
| 10-9 | `pyspark/chapters/ch10.py` | `program_10_9` | migrated |  |
| 10-10 | `pyspark/chapters/ch10.py` | `program_10_10` | migrated |  |
| 10-11 | `pyspark/chapters/ch10.py` | `program_10_11` | migrated |  |
| 10-12 | `pyspark/chapters/ch10.py` | `program_10_12` | migrated |  |
| 10-13 | `pyspark/chapters/ch10.py` | `program_10_13` | migrated |  |
| 10-14 | `pyspark/chapters/ch10.py` | `program_10_14` | migrated |  |
| 10-15 | `pyspark/chapters/ch10.py` | `program_10_15` | migrated |  |
| 10-16 | `pyspark/chapters/ch10.py` | `program_10_16` | migrated |  |
| 11-1 | `pyspark/chapters/ch11.py` | `program_11_1` | migrated |  |
| 11-2 | `pyspark/chapters/ch11.py` | `program_11_2` | migrated |  |
| 11-3 | `pyspark/chapters/ch11.py` | `program_11_3` | migrated |  |
| 11-4 | `pyspark/chapters/ch11.py` | `program_11_4` | migrated |  |
| 11-5 | `pyspark/chapters/ch11.py` | `program_11_5` | migrated |  |
| 11-6 | `pyspark/chapters/ch11.py` | `program_11_6` | migrated |  |
| 11-7 | `pyspark/chapters/ch11.py` | `program_11_7` | migrated |  |
| 11-8 | `pyspark/chapters/ch11.py` | `program_11_8` | migrated |  |
| 11-9 | `pyspark/chapters/ch11.py` | `program_11_9` | partial | Random numbers come from NumPy, not the SAS Mersenne-Twister stream |
| 11-10 | `pyspark/chapters/ch11.py` | `program_11_10` | partial | Seeded NumPy stream (seed 1234567); values differ from SAS |
| 11-11 | `pyspark/chapters/ch11.py` | `program_11_11` | partial | Spark rand() selects different rows than SAS RAND |
| 11-12 | `pyspark/chapters/ch11.py` | `program_11_12` | partial | Spark RNG: same sample size as SAS, different rows |
| 11-13 | `pyspark/chapters/ch11.py` | `program_11_13` | migrated |  |
| 11-14 | `pyspark/chapters/ch11.py` | `program_11_14` | migrated |  |
| 11-15 | `pyspark/chapters/ch11.py` | `program_11_15` | migrated |  |
| 11-16 | `pyspark/chapters/ch11.py` | `program_11_16` | migrated |  |
| 11-17 | `pyspark/chapters/ch11.py` | `program_11_17` | migrated |  |
| 11-18 | `pyspark/chapters/ch11.py` | `program_11_18` | migrated |  |
| 11-19 | `pyspark/chapters/ch11.py` | `program_11_19` | migrated |  |
| 11-20 | `pyspark/chapters/ch11.py` | `program_11_20` | migrated |  |
| 12-1 | `pyspark/chapters/ch12.py` | `program_12_1` | migrated |  |
| 12-2 | `pyspark/chapters/ch12.py` | `program_12_2` | migrated |  |
| 12-3 | `pyspark/chapters/ch12.py` | `program_12_3` | migrated | PROPCASE uses Spark initcap (capitalises after blanks only) |
| 12-4 | `pyspark/chapters/ch12.py` | `program_12_4` | migrated |  |
| 12-5 | `pyspark/chapters/ch12.py` | `program_12_5` | migrated |  |
| 12-6 | `pyspark/chapters/ch12.py` | `program_12_6` | migrated |  |
| 12-7 | `pyspark/chapters/ch12.py` | `program_12_7` | migrated |  |
| 12-8 | `pyspark/chapters/ch12.py` | `program_12_8` | migrated |  |
| 12-9 | `pyspark/chapters/ch12.py` | `program_12_9` | migrated |  |
| 12-10 | `pyspark/chapters/ch12.py` | `program_12_10` | migrated |  |
| 12-11 | `pyspark/chapters/ch12.py` | `program_12_11` | migrated |  |
| 12-12 | `pyspark/chapters/ch12.py` | `program_12_12` | migrated |  |
| 12-13 | `pyspark/chapters/ch12.py` | `program_12_13` | migrated |  |
| 12-14 | `pyspark/chapters/ch12.py` | `program_12_14` | migrated |  |
| 12-15 | `pyspark/chapters/ch12.py` | `program_12_15` | partial | SPEDIS cost table replaced by Spark levenshtein()*100/length; values differ from SAS |
| 12-16 | `pyspark/chapters/ch12.py` | `program_12_16` | migrated |  |
| 12-17 | `pyspark/chapters/ch12.py` | `program_12_17` | migrated |  |
| 13-1 | `pyspark/chapters/ch13.py` | `program_13_1` | migrated |  |
| 13-2 | `pyspark/chapters/ch13.py` | `program_13_2` | migrated |  |
| 13-3 | `pyspark/chapters/ch13.py` | `program_13_3` | migrated |  |
| 13-4 | `pyspark/chapters/ch13.py` | `program_13_4` | migrated |  |
| 13-5 | `pyspark/chapters/ch13.py` | `program_13_5` | migrated |  |
| 13-6 | `pyspark/chapters/ch13.py` | `program_13_6` | migrated |  |
| 13-7 | `pyspark/chapters/ch13.py` | `program_13_7` | migrated |  |
| 13-8 | `pyspark/chapters/ch13.py` | `program_13_8` | migrated |  |
| 13-9 | `pyspark/chapters/ch13.py` | `program_13_9` | migrated |  |
| 14-1 | `pyspark/chapters/ch14.py` | `program_14_1` | migrated |  |
| 14-2 | `pyspark/chapters/ch14.py` | `program_14_2` | migrated |  |
| 14-3 | `pyspark/chapters/ch14.py` | `program_14_3` | migrated |  |
| 14-4 | `pyspark/chapters/ch14.py` | `program_14_4` | migrated |  |
| 14-5 | `pyspark/chapters/ch14.py` | `program_14_5` | migrated |  |
| 14-6 | `pyspark/chapters/ch14.py` | `program_14_6` | migrated |  |
| 14-7 | `pyspark/chapters/ch14.py` | `program_14_7` | migrated |  |
| 14-8 | `pyspark/chapters/ch14.py` | `program_14_8` | migrated |  |
| 14-9 | `pyspark/chapters/ch14.py` | `program_14_9` | migrated |  |
| 14-10 | `pyspark/chapters/ch14.py` | `program_14_10` | migrated |  |
| 14-11 | `pyspark/chapters/ch14.py` | `program_14_11` | migrated |  |
| 14-12 | `pyspark/chapters/ch14.py` | `program_14_12` | migrated |  |
| 14-13 | `pyspark/chapters/ch14.py` | `program_14_13` | migrated |  |
| 14-14 | `pyspark/chapters/ch14.py` | `program_14_14` | migrated |  |
| 14-15 | `pyspark/chapters/ch14.py` | `program_14_15` | migrated |  |
| 14-16 | `pyspark/chapters/ch14.py` | `program_14_16` | migrated |  |
| 14-17 | `pyspark/chapters/ch14.py` | `program_14_17` | migrated |  |
| 15-1 | `pyspark/chapters/ch15.py` | `program_15_1` | migrated |  |
| 15-2 | `pyspark/chapters/ch15.py` | `program_15_2` | migrated |  |
| 15-3 | `pyspark/chapters/ch15.py` | `program_15_3` | migrated |  |
| 15-4 | `pyspark/chapters/ch15.py` | `program_15_4` | migrated |  |
| 15-5 | `pyspark/chapters/ch15.py` | `program_15_5` | migrated |  |
| 15-6 | `pyspark/chapters/ch15.py` | `program_15_6` | migrated |  |
| 15-7 | `pyspark/chapters/ch15.py` | `program_15_7` | migrated |  |
| 15-8 | `pyspark/chapters/ch15.py` | `program_15_8` | migrated |  |
| 15-9 | `pyspark/chapters/ch15.py` | `program_15_9` | migrated |  |
| 15-10 | `pyspark/chapters/ch15.py` | `program_15_10` | migrated |  |
| 15-11 | `pyspark/chapters/ch15.py` | `program_15_11` | migrated |  |
| 15-12 | `pyspark/chapters/ch15.py` | `program_15_12` | migrated |  |
| 15-13 | `pyspark/chapters/ch15.py` | `program_15_13` | migrated |  |
| 15-14 | `pyspark/chapters/ch15.py` | `program_15_14` | migrated |  |
| 15-15 | `pyspark/chapters/ch15.py` | `program_15_15` | migrated |  |
| 15-16 | `pyspark/chapters/ch15.py` | `program_15_16` | migrated |  |
| 15-17 | `pyspark/chapters/ch15.py` | `program_15_17` | migrated |  |
| 15-18 | `pyspark/chapters/ch15.py` | `program_15_18` | migrated |  |
| 15-19 | `pyspark/chapters/ch15.py` | `program_15_19` | migrated |  |
| 15-20 | `pyspark/chapters/ch15.py` | `program_15_20` | migrated |  |
| 16-1 | `pyspark/chapters/ch16.py` | `program_16_1` | migrated |  |
| 16-2 | `pyspark/chapters/ch16.py` | `program_16_2` | migrated |  |
| 16-3 | `pyspark/chapters/ch16.py` | `program_16_3` | migrated |  |
| 16-4 | `pyspark/chapters/ch16.py` | `program_16_4` | migrated |  |
| 16-5 | `pyspark/chapters/ch16.py` | `program_16_5` | migrated |  |
| 16-6 | `pyspark/chapters/ch16.py` | `program_16_6` | migrated |  |
| 16-7 | `pyspark/chapters/ch16.py` | `program_16_7` | migrated |  |
| 16-8 | `pyspark/chapters/ch16.py` | `program_16_8` | migrated |  |
| 16-9 | `pyspark/chapters/ch16.py` | `program_16_9` | migrated |  |
| 16-10 | `pyspark/chapters/ch16.py` | `program_16_10` | migrated |  |
| 16-11 | `pyspark/chapters/ch16.py` | `program_16_11` | migrated |  |
| 16-12 | `pyspark/chapters/ch16.py` | `program_16_12` | migrated |  |
| 16-13 | `pyspark/chapters/ch16.py` | `program_16_13` | migrated |  |
| 16-14 | `pyspark/chapters/ch16.py` | `program_16_14` | migrated |  |
| 16-15 | `pyspark/chapters/ch16.py` | `program_16_15` | migrated |  |
| 16-16 | `pyspark/chapters/ch16.py` | `program_16_16` | migrated |  |
| 16-17 | `pyspark/chapters/ch16.py` | `program_16_17` | migrated |  |
| 17-1 | `pyspark/chapters/ch17.py` | `program_17_1` | migrated |  |
| 17-2 | `pyspark/chapters/ch17.py` | `program_17_2` | migrated |  |
| 17-3 | `pyspark/chapters/ch17.py` | `program_17_3` | migrated |  |
| 17-4 | `pyspark/chapters/ch17.py` | `program_17_4` | migrated |  |
| 17-5 | `pyspark/chapters/ch17.py` | `program_17_5` | migrated |  |
| 17-6 | `pyspark/chapters/ch17.py` | `program_17_6` | migrated |  |
| 17-7 | `pyspark/chapters/ch17.py` | `program_17_7` | migrated |  |
| 17-8 | `pyspark/chapters/ch17.py` | `program_17_8` | migrated |  |
| 17-9 | `pyspark/chapters/ch17.py` | `program_17_9` | migrated |  |
| 17-10 | `pyspark/chapters/ch17.py` | `program_17_10` | migrated |  |
| 17-11 | `pyspark/chapters/ch17.py` | `program_17_11` | migrated |  |
| 18-1 | `pyspark/chapters/ch18.py` | `program_18_1` | migrated |  |
| 18-2 | `pyspark/chapters/ch18.py` | `program_18_2` | migrated |  |
| 18-3 | `pyspark/chapters/ch18.py` | `program_18_3` | migrated |  |
| 18-4 | `pyspark/chapters/ch18.py` | `program_18_4` | migrated |  |
| 18-5 | `pyspark/chapters/ch18.py` | `program_18_5` | migrated |  |
| 18-6 | `pyspark/chapters/ch18.py` | `program_18_6` | migrated |  |
| 18-7 | `pyspark/chapters/ch18.py` | `program_18_7` | migrated |  |
| 18-8 | `pyspark/chapters/ch18.py` | `program_18_8` | migrated |  |
| 18-9 | `pyspark/chapters/ch18.py` | `program_18_9` | migrated |  |
| 18-10 | `pyspark/chapters/ch18.py` | `program_18_10` | migrated |  |
| 18-11 | `pyspark/chapters/ch18.py` | `program_18_11` | migrated |  |
| 18-12 | `pyspark/chapters/ch18.py` | `program_18_12` | migrated |  |
| 18-13 | `pyspark/chapters/ch18.py` | `program_18_13` | migrated |  |
| 18-14 | `pyspark/chapters/ch18.py` | `program_18_14` | migrated |  |
| 18-15 | `pyspark/chapters/ch18.py` | `program_18_15` | migrated |  |
| 18-16 | `pyspark/chapters/ch18.py` | `program_18_16` | migrated |  |
| 18-17 | `pyspark/chapters/ch18.py` | `program_18_17` | migrated |  |
| 18-18 | `pyspark/chapters/ch18.py` | `program_18_18` | migrated |  |
| 18-19 | `pyspark/chapters/ch18.py` | `program_18_19` | migrated |  |
| 18-20 | `pyspark/chapters/ch18.py` | `program_18_20` | migrated |  |
| 18-21 | `pyspark/chapters/ch18.py` | `program_18_21` | migrated |  |
| 18-22 | `pyspark/chapters/ch18.py` | `program_18_22` | migrated |  |
| 19-1 | `pyspark/chapters/ch19.py` | `program_19_1` | migrated |  |
| 19-2 | `pyspark/chapters/ch19.py` | `program_19_2` | migrated |  |
| 19-3 | `pyspark/chapters/ch19.py` | `program_19_3` | migrated |  |
| 19-4 | `pyspark/chapters/ch19.py` | `program_19_4` | migrated |  |
| 19-5 | `pyspark/chapters/ch19.py` | `program_19_5` | migrated |  |
| 19-6 | `pyspark/chapters/ch19.py` | `program_19_6` | migrated |  |
| 19-7 | `pyspark/chapters/ch19.py` | `program_19_7` | migrated |  |
| 20-1 | `pyspark/chapters/ch20.py` | `program_20_1` | migrated |  |
| 20-2 | `pyspark/chapters/ch20.py` | `program_20_2` | migrated |  |
| 20-3 | `pyspark/chapters/ch20.py` | `program_20_3` | migrated |  |
| 20-4 | `pyspark/chapters/ch20.py` | `program_20_4` | migrated |  |
| 20-5 | `pyspark/chapters/ch20.py` | `program_20_5` | migrated |  |
| 20-6 | `pyspark/chapters/ch20.py` | `program_20_6` | migrated |  |
| 20-7 | `pyspark/chapters/ch20.py` | `program_20_7` | migrated |  |
| 20-8 | `pyspark/chapters/ch20.py` | `program_20_8` | migrated | Penalized B-spline drawn with a SciPy smoothing spline |
| 20-9 | `pyspark/chapters/ch20.py` | `program_20_9` | migrated |  |
| 20-10 | `pyspark/chapters/ch20.py` | `program_20_10` | migrated |  |
| 20-11 | `pyspark/chapters/ch20.py` | `program_20_11` | migrated |  |
| 20-12 | `pyspark/chapters/ch20.py` | `program_20_12` | migrated |  |
| 20-13 | `pyspark/chapters/ch20.py` | `program_20_13` | migrated |  |
| 21-1 | `pyspark/chapters/ch21.py` | `program_21_1` | migrated |  |
| 21-2 | `pyspark/chapters/ch21.py` | `program_21_2` | migrated |  |
| 21-3 | `pyspark/chapters/ch21.py` | `program_21_3` | migrated |  |
| 21-4 | `pyspark/chapters/ch21.py` | `program_21_4` | migrated |  |
| 21-5 | `pyspark/chapters/ch21.py` | `program_21_5` | migrated |  |
| 21-6 | `pyspark/chapters/ch21.py` | `program_21_6` | migrated |  |
| 21-7 | `pyspark/chapters/ch21.py` | `program_21_7` | migrated |  |
| 21-8 | `pyspark/chapters/ch21.py` | - | skipped | Commented-out demonstration program (pseudo-code with '. . .') |
| 21-9 | `pyspark/chapters/ch21.py` | - | skipped | Commented-out demonstration program (pseudo-code with '. . .') |
| 21-10 | `pyspark/chapters/ch21.py` | - | skipped | Commented-out demonstration program (FILEVAR= with pseudo-code) |
| 21-11 | `pyspark/chapters/ch21.py` | - | skipped | Commented-out demonstration program (FILEVAR= with pseudo-code) |
| 21-12 | `pyspark/chapters/ch21.py` | `program_21_12` | migrated |  |
| 21-13 | `pyspark/chapters/ch21.py` | `program_21_13` | migrated |  |
| 21-14 | `pyspark/chapters/ch21.py` | - | skipped | Commented-out demonstration of the wrong way (re-reads the record); 21-15 is the fix |
| 21-15 | `pyspark/chapters/ch21.py` | `program_21_15` | migrated |  |
| 21-16 | `pyspark/chapters/ch21.py` | `program_21_16` | migrated |  |
| 21-17 | `pyspark/chapters/ch21.py` | `program_21_17` | migrated |  |
| 21-18 | `pyspark/chapters/ch21.py` | `program_21_18` | migrated |  |
| 22-1 | `pyspark/chapters/ch22.py` | `program_22_1` | migrated |  |
| 22-2 | `pyspark/chapters/ch22.py` | `program_22_2` | migrated |  |
| 22-3 | `pyspark/chapters/ch22.py` | `program_22_3` | migrated |  |
| 22-4 | `pyspark/chapters/ch22.py` | `program_22_4` | migrated |  |
| 22-5 | `pyspark/chapters/ch22.py` | `program_22_5` | migrated |  |
| 22-6 | `pyspark/chapters/ch22.py` | `program_22_6` | migrated |  |
| 22-7 | `pyspark/chapters/ch22.py` | `program_22_7` | migrated |  |
| 22-8 | `pyspark/chapters/ch22.py` | `program_22_8` | migrated |  |
| 22-9 | `pyspark/chapters/ch22.py` | `program_22_9` | migrated |  |
| 22-10 | `pyspark/chapters/ch22.py` | `program_22_10` | migrated |  |
| 22-11 | `pyspark/chapters/ch22.py` | `program_22_11` | migrated |  |
| 22-12 | `pyspark/chapters/ch22.py` | `program_22_12` | migrated |  |
| 22-13 | `pyspark/chapters/ch22.py` | `program_22_13` | migrated |  |
| 22-14 | `pyspark/chapters/ch22.py` | `program_22_14` | migrated |  |
| 22-15 | `pyspark/chapters/ch22.py` | `program_22_15` | migrated |  |
| 22-16 | `pyspark/chapters/ch22.py` | `program_22_16` | migrated |  |
| 22-17 | `pyspark/chapters/ch22.py` | `program_22_17` | migrated |  |
| 22-18 | `pyspark/chapters/ch22.py` | `program_22_18` | migrated |  |
| 22-19 | `pyspark/chapters/ch22.py` | `program_22_19` | migrated |  |
| 22-20 | `pyspark/chapters/ch22.py` | `program_22_20` | migrated |  |
| 22-21 | `pyspark/chapters/ch22.py` | - | skipped | Commented-out demonstration program (incomplete PROC FORMAT with '. . .') |
| 22-22 | `pyspark/chapters/ch22.py` | `program_22_22` | migrated |  |
| 22-23 | `pyspark/chapters/ch22.py` | `program_22_23` | migrated |  |
| 22-24 | `pyspark/chapters/ch22.py` | `program_22_24` | migrated |  |
| 23-1 | `pyspark/chapters/ch23.py` | `program_23_1` | migrated | Writes to the MANYPER library folder, not over LEARN.MANYPER |
| 23-2 | `pyspark/chapters/ch23.py` | `program_23_2` | migrated |  |
| 23-3 | `pyspark/chapters/ch23.py` | `program_23_3` | migrated |  |
| 23-4 | `pyspark/chapters/ch23.py` | `program_23_4` | migrated |  |
| 23-5 | `pyspark/chapters/ch23.py` | `program_23_5` | migrated |  |
| 24-1 | `pyspark/chapters/ch24.py` | `program_24_1` | migrated |  |
| 24-2 | `pyspark/chapters/ch24.py` | `program_24_2` | migrated |  |
| 24-3 | `pyspark/chapters/ch24.py` | `program_24_3` | migrated |  |
| 24-4 | `pyspark/chapters/ch24.py` | `program_24_4` | migrated |  |
| 24-5 | `pyspark/chapters/ch24.py` | `program_24_5` | migrated |  |
| 24-6 | `pyspark/chapters/ch24.py` | `program_24_6` | migrated |  |
| 24-7 | `pyspark/chapters/ch24.py` | `program_24_7` | migrated |  |
| 24-8 | `pyspark/chapters/ch24.py` | `program_24_8` | migrated |  |
| 25-1 | `pyspark/chapters/ch25.py` | `program_25_1` | migrated |  |
| 25-2 | `pyspark/chapters/ch25.py` | `program_25_2` | migrated |  |
| 25-3 | `pyspark/chapters/ch25.py` | `program_25_3` | partial | RAND('uniform') stream differs from SAS; NumPy generator used, values are not reproducible |
| 25-4 | `pyspark/chapters/ch25.py` | `program_25_4` | partial | RAND('uniform') stream differs from SAS; NumPy generator used, values are not reproducible |
| 25-5 | `pyspark/chapters/ch25.py` | `program_25_5` | partial | RAND('uniform') stream differs from SAS; NumPy generator used, values are not reproducible |
| 25-6 | `pyspark/chapters/ch25.py` | `program_25_6` | migrated |  |
| 25-7 | `pyspark/chapters/ch25.py` | - | skipped | Commented-out demonstration of an unresolved macro variable (&Prefix123) |
| 25-8 | `pyspark/chapters/ch25.py` | `program_25_8` | migrated |  |
| 25-9 | `pyspark/chapters/ch25.py` | - | skipped | Commented-out demonstration of a missing period after &libref |
| 25-10 | `pyspark/chapters/ch25.py` | `program_25_10` | migrated |  |
| 25-11 | `pyspark/chapters/ch25.py` | `program_25_11` | migrated |  |
| 26-1 | `pyspark/chapters/ch26.py` | `program_26_1` | migrated |  |
| 26-2 | `pyspark/chapters/ch26.py` | `program_26_2` | migrated |  |
| 26-3 | `pyspark/chapters/ch26.py` | `program_26_3` | migrated |  |
| 26-4 | `pyspark/chapters/ch26.py` | `program_26_4` | migrated |  |
| 26-5 | `pyspark/chapters/ch26.py` | `program_26_5` | migrated |  |
| 26-6 | `pyspark/chapters/ch26.py` | `program_26_6` | migrated |  |
| 26-7 | `pyspark/chapters/ch26.py` | `program_26_7` | migrated |  |
| 26-8 | `pyspark/chapters/ch26.py` | `program_26_8` | migrated |  |
| 26-9 | `pyspark/chapters/ch26.py` | `program_26_9` | migrated |  |
| 26-10 | `pyspark/chapters/ch26.py` | - | skipped | Commented-out demonstration program (UNION ALL CORRESPONDING sketch, no QUIT/semicolon) |
| 26-11 | `pyspark/chapters/ch26.py` | `program_26_11` | migrated |  |
| 26-12 | `pyspark/chapters/ch26.py` | `program_26_12` | migrated |  |
| 26-13 | `pyspark/chapters/ch26.py` | `program_26_13` | partial | SPEDIS replaced by levenshtein()*100/length (as in 12-15); matches may differ from SAS |
| 27-1 | `pyspark/chapters/ch27.py` | `program_27_1` | migrated |  |
| 27-2 | `pyspark/chapters/ch27.py` | `program_27_2` | migrated |  |
| 27-3 | `pyspark/chapters/ch27.py` | `program_27_3` | migrated |  |
| 27-4 | `pyspark/chapters/ch27.py` | `program_27_4` | migrated |  |
| 27-5 | `pyspark/chapters/ch27.py` | `program_27_5` | migrated |  |
| 27-6 | `pyspark/chapters/ch27.py` | `program_27_6` | migrated |  |

## Odd-numbered solutions

| SAS program | PySpark module | Function | Status | Notes |
|---|---|---|---|---|
| 1-1 | `pyspark/solutions/ch01.py` | - | skipped | Answer is a comment only (no code) |
| 1-3 | `pyspark/solutions/ch01.py` | - | skipped | Answer is a comment only (no code) |
| 1-5 | `pyspark/solutions/ch01.py` | - | skipped | Answer is a comment only (no code) |
| 2-1 | `pyspark/solutions/ch02.py` | `solution_2_1` | migrated |  |
| 2-3 | `pyspark/solutions/ch02.py` | - | skipped | Answer is a comment only (an assignment statement) |
| 2-5 | `pyspark/solutions/ch02.py` | `solution_2_5` | migrated | INFILE takes precedence over the DATALINES in the SAS solution, as in SAS |
| 3-1 | `pyspark/solutions/ch03.py` | `solution_3_1` | migrated |  |
| 3-3 | `pyspark/solutions/ch03.py` | `solution_3_3` | migrated |  |
| 3-5 | `pyspark/solutions/ch03.py` | `solution_3_5` | migrated |  |
| 3-7 | `pyspark/solutions/ch03.py` | `solution_3_7` | migrated |  |
| 3-9 | `pyspark/solutions/ch03.py` | `solution_3_9` | migrated |  |
| 3-11 | `pyspark/solutions/ch03.py` | `solution_3_11` | migrated |  |
| 4-1 | `pyspark/solutions/ch04.py` | `solution_4_1` | migrated |  |
| 4-3 | `pyspark/solutions/ch04.py` | `solution_4_3` | migrated |  |
| 5-1 | `pyspark/solutions/ch05.py` | `solution_5_1` | migrated |  |
| 5-3 | `pyspark/solutions/ch05.py` | `solution_5_3` | migrated |  |
| 5-5 | `pyspark/solutions/ch05.py` | `solution_5_5` | migrated |  |
| 6-1 | `pyspark/solutions/ch06.py` | - | skipped | Answer is SAS Import Wizard menu instructions (no code) |
| 6-3 | `pyspark/solutions/ch06.py` | `solution_6_3` | migrated |  |
| 7-1 | `pyspark/solutions/ch07.py` | `solution_7_1` | migrated |  |
| 7-3 | `pyspark/solutions/ch07.py` | `solution_7_3` | migrated |  |
| 7-5 | `pyspark/solutions/ch07.py` | `solution_7_5` | migrated |  |
| 7-7 | `pyspark/solutions/ch07.py` | `solution_7_7` | migrated |  |
| 8-1 | `pyspark/solutions/ch08.py` | `solution_8_1` | migrated |  |
| 8-3 | `pyspark/solutions/ch08.py` | `solution_8_3` | migrated |  |
| 8-5 | `pyspark/solutions/ch08.py` | `solution_8_5` | migrated |  |
| 8-7 | `pyspark/solutions/ch08.py` | `solution_8_7` | migrated |  |
| 8-9 | `pyspark/solutions/ch08.py` | `solution_8_9` | migrated |  |
| 8-11 | `pyspark/solutions/ch08.py` | `solution_8_11` | migrated |  |
| 8-13 | `pyspark/solutions/ch08.py` | `solution_8_13` | migrated |  |
| 9-1 | `pyspark/solutions/ch09.py` | `solution_9_1` | migrated |  |
| 9-3 | `pyspark/solutions/ch09.py` | `solution_9_3` | migrated |  |
| 9-5 | `pyspark/solutions/ch09.py` | `solution_9_5` | migrated |  |
| 9-7 | `pyspark/solutions/ch09.py` | `solution_9_7` | migrated |  |
| 9-9 | `pyspark/solutions/ch09.py` | `solution_9_9` | migrated |  |
| 9-11 | `pyspark/solutions/ch09.py` | `solution_9_11` | migrated |  |
| 9-13 | `pyspark/solutions/ch09.py` | `solution_9_13` | migrated |  |
| 10-1 | `pyspark/solutions/ch10.py` | `solution_10_1` | migrated |  |
| 10-3 | `pyspark/solutions/ch10.py` | `solution_10_3` | migrated |  |
| 10-5 | `pyspark/solutions/ch10.py` | `solution_10_5` | migrated |  |
| 10-7 | `pyspark/solutions/ch10.py` | `solution_10_7` | migrated |  |
| 10-9 | `pyspark/solutions/ch10.py` | `solution_10_9` | migrated |  |
| 10-11 | `pyspark/solutions/ch10.py` | `solution_10_11` | migrated |  |
| 10-13 | `pyspark/solutions/ch10.py` | `solution_10_13` | migrated |  |
| 11-1 | `pyspark/solutions/ch11.py` | `solution_11_1` | migrated |  |
| 11-3 | `pyspark/solutions/ch11.py` | `solution_11_3` | migrated |  |
| 11-5 | `pyspark/solutions/ch11.py` | `solution_11_5` | migrated |  |
| 11-7 | `pyspark/solutions/ch11.py` | `solution_11_7` | migrated |  |
| 11-9 | `pyspark/solutions/ch11.py` | `solution_11_9` | partial | RAND('uniform') stream differs from SAS; NumPy generator used |
| 11-11 | `pyspark/solutions/ch11.py` | `solution_11_11` | migrated |  |
| 11-13 | `pyspark/solutions/ch11.py` | `solution_11_13` | migrated |  |
| 12-1 | `pyspark/solutions/ch12.py` | `solution_12_1` | partial | Spark strings have no storage length; the SAS compile-time length rules are applied explicitly to reproduce the LENGTHC values |
| 12-3 | `pyspark/solutions/ch12.py` | `solution_12_3` | migrated |  |
| 12-5 | `pyspark/solutions/ch12.py` | `solution_12_5` | migrated |  |
| 12-7 | `pyspark/solutions/ch12.py` | `solution_12_7` | migrated |  |
| 12-9 | `pyspark/solutions/ch12.py` | `solution_12_9` | migrated |  |
| 12-11 | `pyspark/solutions/ch12.py` | `solution_12_11` | migrated |  |
| 12-13 | `pyspark/solutions/ch12.py` | `solution_12_13` | partial | SPEDIS replaced by levenshtein()*100/length (see 12-15); WITHIN25 may differ from SAS |
| 12-15 | `pyspark/solutions/ch12.py` | `solution_12_15` | migrated |  |
| 12-17 | `pyspark/solutions/ch12.py` | `solution_12_17` | migrated |  |
| 13-1 | `pyspark/solutions/ch13.py` | `solution_13_1` | migrated |  |
| 13-3 | `pyspark/solutions/ch13.py` | `solution_13_3` | migrated |  |
| 13-5 | `pyspark/solutions/ch13.py` | `solution_13_5` | migrated |  |
| 14-1 | `pyspark/solutions/ch14.py` | `solution_14_1` | migrated |  |
| 14-3 | `pyspark/solutions/ch14.py` | `solution_14_3` | migrated |  |
| 15-1 | `pyspark/solutions/ch15.py` | `solution_15_1` | migrated |  |
| 15-3 | `pyspark/solutions/ch15.py` | `solution_15_3` | migrated |  |
| 15-5 | `pyspark/solutions/ch15.py` | `solution_15_5` | migrated |  |
| 15-7 | `pyspark/solutions/ch15.py` | `solution_15_7` | migrated |  |
| 15-9 | `pyspark/solutions/ch15.py` | `solution_15_9` | migrated |  |
| 16-1 | `pyspark/solutions/ch16.py` | `solution_16_1` | migrated |  |
| 16-3 | `pyspark/solutions/ch16.py` | `solution_16_3` | migrated |  |
| 16-5 | `pyspark/solutions/ch16.py` | `solution_16_5` | migrated |  |
| 16-7 | `pyspark/solutions/ch16.py` | `solution_16_7` | migrated |  |
| 17-1 | `pyspark/solutions/ch17.py` | `solution_17_1` | migrated |  |
| 17-3 | `pyspark/solutions/ch17.py` | `solution_17_3` | migrated |  |
| 17-5 | `pyspark/solutions/ch17.py` | `solution_17_5` | migrated |  |
| 17-7 | `pyspark/solutions/ch17.py` | `solution_17_7` | migrated |  |
| 18-1 | `pyspark/solutions/ch18.py` | `solution_18_1` | migrated |  |
| 18-3 | `pyspark/solutions/ch18.py` | `solution_18_3` | migrated |  |
| 18-5 | `pyspark/solutions/ch18.py` | `solution_18_5` | migrated |  |
| 18-7 | `pyspark/solutions/ch18.py` | `solution_18_7` | migrated |  |
| 18-9 | `pyspark/solutions/ch18.py` | `solution_18_9` | migrated |  |
| 19-1 | `pyspark/solutions/ch19.py` | `solution_19_1` | migrated |  |
| 19-3 | `pyspark/solutions/ch19.py` | `solution_19_3` | migrated |  |
| 19-5 | `pyspark/solutions/ch19.py` | `solution_19_5` | migrated |  |
| 20-1 | `pyspark/solutions/ch20.py` | `solution_20_1` | partial | SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns |
| 20-3 | `pyspark/solutions/ch20.py` | `solution_20_3` | partial | SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns |
| 20-5 | `pyspark/solutions/ch20.py` | `solution_20_5` | partial | SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns |
| 20-7 | `pyspark/solutions/ch20.py` | `solution_20_7` | partial | SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns |
| 20-9 | `pyspark/solutions/ch20.py` | `solution_20_9` | partial | SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns |
| 20-11 | `pyspark/solutions/ch20.py` | `solution_20_11` | partial | SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns |
| 21-1 | `pyspark/solutions/ch21.py` | `solution_21_1` | migrated |  |
| 21-3 | `pyspark/solutions/ch21.py` | `solution_21_3` | migrated |  |
| 21-5 | `pyspark/solutions/ch21.py` | `solution_21_5` | migrated |  |
| 21-7 | `pyspark/solutions/ch21.py` | `solution_21_7` | migrated |  |
| 21-9 | `pyspark/solutions/ch21.py` | `solution_21_9` | migrated |  |
| 21-11 | `pyspark/solutions/ch21.py` | `solution_21_11` | migrated |  |
| 22-1 | `pyspark/solutions/ch22.py` | `solution_22_1` | migrated |  |
| 22-3 | `pyspark/solutions/ch22.py` | `solution_22_3` | migrated |  |
| 22-5 | `pyspark/solutions/ch22.py` | `solution_22_5` | migrated | $convert. is applied to each blank-delimited value (the SAS default informat width is not reproduced) |
| 22-7 | `pyspark/solutions/ch22.py` | `solution_22_7` | migrated |  |
| 22-9 | `pyspark/solutions/ch22.py` | `solution_22_9` | migrated |  |
| 23-1 | `pyspark/solutions/ch23.py` | `solution_23_1` | migrated |  |
| 23-3 | `pyspark/solutions/ch23.py` | `solution_23_3` | migrated |  |
| 24-1 | `pyspark/solutions/ch24.py` | `solution_24_1` | migrated |  |
| 24-3 | `pyspark/solutions/ch24.py` | `solution_24_3` | migrated |  |
| 24-5 | `pyspark/solutions/ch24.py` | `solution_24_5` | migrated |  |
| 24-7 | `pyspark/solutions/ch24.py` | `solution_24_7` | migrated |  |
| 25-1 | `pyspark/solutions/ch25.py` | `solution_25_1` | migrated |  |
| 25-3 | `pyspark/solutions/ch25.py` | `solution_25_3` | migrated |  |
| 25-5 | `pyspark/solutions/ch25.py` | `solution_25_5` | migrated |  |
| 26-1 | `pyspark/solutions/ch26.py` | `solution_26_1` | migrated |  |
| 26-3 | `pyspark/solutions/ch26.py` | `solution_26_3` | migrated |  |
| 26-5 | `pyspark/solutions/ch26.py` | `solution_26_5` | migrated |  |
| 26-7 | `pyspark/solutions/ch26.py` | `solution_26_7` | migrated |  |
| 26-9 | `pyspark/solutions/ch26.py` | `solution_26_9` | migrated |  |
| 27-1 | `pyspark/solutions/ch27.py` | `solution_27_1` | migrated |  |
| 27-3 | `pyspark/solutions/ch27.py` | `solution_27_3` | migrated |  |
