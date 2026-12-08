"""DATA step idioms that depend on observation order (_N_, LAG, RETAIN, FIRST./LAST.).

Spark DataFrames are unordered, so order-dependent steps first number the
observations with ``with_n`` and then use window functions over that number.
"""

from __future__ import annotations

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

N = "_N_"


def with_n(df: DataFrame, name: str = N) -> DataFrame:
    """Add the SAS automatic variable ``_N_`` (1-based observation number)."""
    if name in df.columns:
        return df
    tmp = "__mono_id"
    return (
        df.withColumn(tmp, F.monotonically_increasing_id())
        .withColumn(name, F.row_number().over(Window.orderBy(tmp)))
        .drop(tmp)
    )


def _window(by=None, order: str | list = N):
    order = [order] if isinstance(order, str) else order
    w = Window.orderBy(*order)
    if by:
        w = Window.partitionBy(*([by] if isinstance(by, str) else by)).orderBy(*order)
    return w


def lag(col: str | Column, n: int = 1, by=None, order: str | list = N) -> Column:
    """LAGn(col) for a LAG executed on every observation."""
    return F.lag(col, n).over(_window(by, order))


def dif(col: str, n: int = 1, by=None, order: str | list = N) -> Column:
    """DIFn(col) = col - LAGn(col)."""
    return F.col(col) - lag(col, n, by, order)


def running_sum(col: str | Column, by=None, order: str | list = N) -> Column:
    """The SAS sum statement ``Total + col;`` (missing values are ignored, starts at 0)."""
    w = _window(by, order).rowsBetween(Window.unboundedPreceding, Window.currentRow)
    return F.coalesce(F.sum(col).over(w), F.lit(0.0))


def running_count(by=None, order: str | list = N) -> Column:
    """``Count + 1;`` (optionally reset with ``if first.by then Count = 0``)."""
    return F.row_number().over(_window(by, order)).cast("double")


def retain_last(col: str | Column, by=None, order: str | list = N) -> Column:
    """RETAIN of the last non-missing value of ``col`` (carry forward)."""
    w = _window(by, order).rowsBetween(Window.unboundedPreceding, Window.currentRow)
    return F.last(col, ignorenulls=True).over(w)


def by_flags(df: DataFrame, by: list[str], order: str | list = N) -> DataFrame:
    """Add ``FIRST_<var>``/``LAST_<var>`` booleans for a ``BY`` statement."""
    order = [order] if isinstance(order, str) else order
    for i, var in enumerate(by):
        keys = by[: i + 1]
        asc = Window.partitionBy(*keys).orderBy(*order)
        desc = Window.partitionBy(*keys).orderBy(*[F.col(o).desc() for o in order])
        df = df.withColumn(f"FIRST_{var}", F.row_number().over(asc) == 1).withColumn(
            f"LAST_{var}", F.row_number().over(desc) == 1
        )
    return df


def drop_flags(df: DataFrame) -> DataFrame:
    return df.drop(*[c for c in df.columns if c.startswith(("FIRST_", "LAST_")) or c == N])


def sas_sum(*cols) -> Column:
    """SUM(of ...): ignores missing values; missing only if all are missing."""
    cols = [F.col(c) if isinstance(c, str) else c for c in cols]
    total = sum((F.coalesce(c, F.lit(0.0)) for c in cols), F.lit(0.0))
    return F.when(F.greatest(*[c.isNotNull() for c in cols]) if len(cols) > 1 else cols[0].isNotNull(), total)


def sas_mean(*cols) -> Column:
    """MEAN(of ...): average of the non-missing arguments."""
    cols = [F.col(c) if isinstance(c, str) else c for c in cols]
    n = sum((F.when(c.isNotNull(), 1).otherwise(0) for c in cols), F.lit(0))
    return F.when(n > 0, sas_sum(*cols) / n)


def sas_n(*cols) -> Column:
    """N(of ...): number of non-missing arguments."""
    cols = [F.col(c) if isinstance(c, str) else c for c in cols]
    return sum((F.when(c.isNotNull(), 1).otherwise(0) for c in cols), F.lit(0)).cast("double")


def sas_nmiss(*cols) -> Column:
    cols = [F.col(c) if isinstance(c, str) else c for c in cols]
    return sum((F.when(c.isNull(), 1).otherwise(0) for c in cols), F.lit(0)).cast("double")


def sas_min(*cols) -> Column:
    return F.least(*[F.col(c) if isinstance(c, str) else c for c in cols])


def sas_max(*cols) -> Column:
    return F.greatest(*[F.col(c) if isinstance(c, str) else c for c in cols])


def sas_round(col, unit: float = 1.0) -> Column:
    """ROUND(x, unit) with SAS half-away-from-zero rounding."""
    c = F.col(col) if isinstance(col, str) else col
    if unit == 1:
        return F.round(c, 0)
    return F.round(c / unit, 0) * unit


def varlist(prefix: str, lo: int, hi: int) -> list[str]:
    """``Q1-Q5`` -> ``['Q1', ..., 'Q5']``."""
    return [f"{prefix}{i}" for i in range(lo, hi + 1)]


def set_(*dfs: DataFrame, by: list[str] | None = None) -> DataFrame:
    """``SET a b ...;`` (concatenate, columns aligned by name) or ``SET a b; BY ...;`` (interleave)."""
    parts = [with_n(d).withColumn("__src", F.lit(i)) for i, d in enumerate(dfs)]
    out = parts[0]
    for p in parts[1:]:
        out = out.unionByName(p, allowMissingColumns=True)
    keys = [F.col(c).asc_nulls_first() for c in (by or [])]
    return out.orderBy(*keys, "__src", N).drop("__src", N)


def merge(
    left: DataFrame, right: DataFrame, by: list[str], *, in_left: str | None = None, in_right: str | None = None
) -> DataFrame:
    """``MERGE left(in=) right(in=); BY ...;`` for one-to-one and one-to-many matches.

    Overlapping non-BY variables take the value from ``right`` when ``right`` contributes
    the observation (SAS overwrites left to right).
    """
    lcols = [c for c in left.columns if c not in by]
    rcols = [c for c in right.columns if c not in by]
    l2 = left.select(*by, *[F.col(c).alias(f"__l_{c}") for c in lcols], F.lit(True).alias("__inl"))
    r2 = right.select(*by, *[F.col(c).alias(f"__r_{c}") for c in rcols], F.lit(True).alias("__inr"))
    j = l2.join(r2, on=by, how="full")
    il, ir = F.coalesce("__inl", F.lit(False)), F.coalesce("__inr", F.lit(False))
    cols = [F.col(b) for b in by]
    for c in dict.fromkeys(lcols + rcols):
        if c in lcols and c in rcols:
            cols.append(F.when(ir, F.col(f"__r_{c}")).otherwise(F.col(f"__l_{c}")).alias(c))
        elif c in lcols:
            cols.append(F.col(f"__l_{c}").alias(c))
        else:
            cols.append(F.col(f"__r_{c}").alias(c))
    if in_left:
        cols.append(il.alias(in_left))
    if in_right:
        cols.append(ir.alias(in_right))
    return j.select(*cols).orderBy(*[F.col(b).asc_nulls_first() for b in by])


def update(master: DataFrame, transaction: DataFrame, by: list[str]) -> DataFrame:
    """``UPDATE master transaction; BY ...;`` (missing transaction values do not overwrite)."""
    m = merge(
        master, transaction.select(*by, *[F.col(c).alias(f"__t_{c}") for c in transaction.columns if c not in by]), by
    )
    for c in transaction.columns:
        if c not in by:
            m = m.withColumn(
                c, F.coalesce(F.col(f"__t_{c}"), F.col(c)) if c in master.columns else F.col(f"__t_{c}")
            ).drop(f"__t_{c}")
    return m
