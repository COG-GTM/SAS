"""Spark implementations of the SAS procedures used in the book.

Each function returns a Spark DataFrame (or a dict of them) holding the numbers SAS
would print; layout is handled by ``common.report``.
"""

from __future__ import annotations

import itertools
import math
from typing import Iterable, Sequence

import pandas as pd
from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F
from pyspark.sql import types as T

from .datastep import N, with_n
from .formats import ValueFormat, put

STAT_LABELS = {
    "N": "N",
    "NMiss": "N Miss",
    "Mean": "Mean",
    "StdDev": "Std Dev",
    "Min": "Minimum",
    "Max": "Maximum",
    "Sum": "Sum",
    "Median": "Median",
    "Range": "Range",
    "Var": "Variance",
    "StdErr": "Std Error",
    "Q1": "Lower Quartile",
    "Q3": "Upper Quartile",
    "QRange": "Quartile Range",
    "CV": "Coeff of Variation",
    "LCLM": "Lower 95% CL for Mean",
    "UCLM": "Upper 95% CL for Mean",
    "Mode": "Mode",
    "NObs": "N Obs",
}
_ALIASES = {
    "n": "N",
    "nmiss": "NMiss",
    "mean": "Mean",
    "std": "StdDev",
    "stddev": "StdDev",
    "min": "Min",
    "max": "Max",
    "sum": "Sum",
    "median": "Median",
    "p50": "Median",
    "range": "Range",
    "var": "Var",
    "stderr": "StdErr",
    "q1": "Q1",
    "p25": "Q1",
    "q3": "Q3",
    "p75": "Q3",
    "qrange": "QRange",
    "cv": "CV",
    "lclm": "LCLM",
    "uclm": "UCLM",
    "mode": "Mode",
}
DEFAULT_STATS = ("n", "mean", "std", "min", "max")


def stat_name(stat: str) -> str:
    s = stat.lower()
    if s in _ALIASES:
        return _ALIASES[s]
    if s.startswith("p") and s[1:].isdigit():
        return s.upper()
    raise ValueError(f"statistic {stat!r} not supported")


def sas_percentile(values: Sequence[float], p: float) -> float | None:
    """Percentile with SAS's default definition (QNTLDEF=5)."""
    xs = sorted(v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v)))
    n = len(xs)
    if n == 0:
        return None
    if p <= 0:
        return xs[0]
    if p >= 1:
        return xs[-1]
    np_ = n * p
    j = int(math.floor(np_ + 1e-12))
    g = np_ - j
    if abs(g) < 1e-12:
        return (xs[j - 1] + xs[j]) / 2 if j >= 1 else xs[0]
    return xs[min(j, n - 1)]


_pctl_udf = F.udf(lambda xs, p: sas_percentile(xs, p), T.DoubleType())


def _t_crit(n, alpha=0.05):
    from scipy import stats

    return float(stats.t.ppf(1 - alpha / 2, n - 1)) if n and n > 1 else None


_t_udf = F.udf(lambda n, a: _t_crit(n, a), T.DoubleType())


def _mode(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    s = pd.Series(xs).value_counts()
    return float(min(s[s == s.max()].index))


_mode_udf = F.udf(_mode, T.DoubleType())


def stat_expr(var: str, stat: str, alpha: float = 0.05) -> Column:
    c = F.col(var).cast("double")
    s = stat_name(stat)
    n = F.count(c)
    mean = F.avg(c)
    std = F.stddev_samp(c)
    exprs = {
        "N": n.cast("double"),
        "NMiss": F.sum(F.when(c.isNull(), 1).otherwise(0)).cast("double"),
        "Mean": mean,
        "StdDev": std,
        "Min": F.min(c),
        "Max": F.max(c),
        "Sum": F.sum(c),
        "Median": F.median(c),
        "Range": F.max(c) - F.min(c),
        "Var": F.var_samp(c),
        "StdErr": std / F.sqrt(n),
        "CV": 100 * std / mean,
        "Mode": _mode_udf(F.collect_list(c)),
        "LCLM": mean - _t_udf(n, F.lit(alpha)) * std / F.sqrt(n),
        "UCLM": mean + _t_udf(n, F.lit(alpha)) * std / F.sqrt(n),
        "Q1": _pctl_udf(F.collect_list(c), F.lit(0.25)),
        "Q3": _pctl_udf(F.collect_list(c), F.lit(0.75)),
        "QRange": _pctl_udf(F.collect_list(c), F.lit(0.75)) - _pctl_udf(F.collect_list(c), F.lit(0.25)),
    }
    if s in exprs:
        return exprs[s]
    return _pctl_udf(F.collect_list(c), F.lit(int(s[1:]) / 100))


def _apply_formats(df: DataFrame, cols: Iterable[str], formats: dict | None) -> tuple[DataFrame, list[str]]:
    """Group on formatted values while keeping an internal-order sort key per column."""
    sort_cols = []
    for c in cols:
        key = f"__sort_{c}"
        df = df.withColumn(key, F.col(c))
        fmt = (formats or {}).get(c)
        if fmt is not None:
            df = df.withColumn(c, fmt.col(c) if isinstance(fmt, ValueFormat) else fmt(F.col(c)))
        sort_cols.append(key)
    return df, sort_cols


def means(
    df: DataFrame,
    var: Sequence[str],
    class_: Sequence[str] | None = None,
    stats: Sequence[str] = DEFAULT_STATS,
    *,
    by: Sequence[str] | None = None,
    maxdec: int | None = None,
    alpha: float = 0.05,
    missing: bool = False,
    formats: dict | None = None,
) -> DataFrame:
    """PROC MEANS printed output: one row per class level and analysis variable."""
    class_ = list(class_ or [])
    by = list(by or [])
    keys = by + class_
    df, sorts = _apply_formats(df, keys, formats)
    if not missing:
        for k in class_:
            df = df.filter(F.col(f"__sort_{k}").isNotNull())
    names = [stat_name(s) for s in stats]
    parts = []
    for i, v in enumerate(var):
        aggs = [F.min(s).alias(s) for s in sorts]
        if class_:
            aggs.append(F.count(F.lit(1)).cast("double").alias("NObs"))
        aggs += [stat_expr(v, s, alpha).alias(n) for s, n in zip(stats, names)]
        g = df.groupBy(*keys).agg(*aggs) if keys else df.agg(*aggs)
        parts.append(g.withColumn("Variable", F.lit(v)).withColumn("__var", F.lit(i)))
    out = parts[0]
    for p in parts[1:]:
        out = out.unionByName(p)
    if maxdec is not None:
        for n in names:
            if n not in ("N", "NMiss"):
                out = out.withColumn(n, F.round(n, maxdec))
    cols = keys + (["NObs"] if class_ else []) + ["Variable"] + names
    return out.orderBy(*sorts, "__var").select(*cols)


def means_output(
    df: DataFrame,
    var: Sequence[str],
    class_: Sequence[str] | None = None,
    stats: Sequence[tuple[str, Sequence[str] | None]] | None = None,
    *,
    by: Sequence[str] | None = None,
    autoname: bool = False,
    nway: bool = False,
    types: Sequence[Sequence[str]] | None = None,
    chartype: bool = False,
    missing: bool = False,
    formats: dict | None = None,
) -> DataFrame:
    """``PROC MEANS ... ; OUTPUT OUT= stat=names ... ;`` with _TYPE_ and _FREQ_."""
    class_ = list(class_ or [])
    by = list(by or [])
    stats = list(stats or [(s, None) for s in DEFAULT_STATS])
    df, _ = _apply_formats(df, by + class_, formats)
    if not missing:
        for k in class_:
            df = df.filter(F.col(f"__sort_{k}").isNotNull())
    subsets = [c for r in range(len(class_) + 1) for c in itertools.combinations(class_, r)]
    if nway:
        subsets = [tuple(class_)]
    elif types is not None:
        subsets = [tuple(t) for t in types]
    k = len(class_)
    out_cols: list[tuple[str, str, str]] = []
    for stat, names in stats:
        sname = stat_name(stat)
        for j, v in enumerate(var):
            if names:
                if j >= len(names):
                    continue
                out = names[j]
            elif autoname:
                out = f"{v}_{sname}"
            else:
                out = v
            out_cols.append((v, stat, out))
    parts = []
    for subset in subsets:
        typ = sum(1 << (k - 1 - class_.index(c)) for c in subset)
        aggs = [F.count(F.lit(1)).cast("double").alias("_FREQ_")]
        aggs += [stat_expr(v, s).alias(o) for v, s, o in out_cols]
        keys = by + list(subset)
        g = df.groupBy(*keys).agg(*aggs) if keys else df.agg(*aggs)
        for c in class_:
            if c not in subset:
                g = g.withColumn(c, F.lit(None).cast(df.schema[c].dataType))
        t = F.lit(format(typ, f"0{k}b") if k else "0") if chartype else F.lit(float(typ))
        parts.append(g.withColumn("_TYPE_", t))
    out = parts[0]
    for p in parts[1:]:
        out = out.unionByName(p)
    return out.orderBy(*by, "_TYPE_", *class_).select(*by, *class_, "_TYPE_", "_FREQ_", *[o for _, _, o in out_cols])


def freq(
    df: DataFrame, var: str, *, fmt=None, missing: bool = False, order: str = "internal", weight: str | None = None
) -> tuple[DataFrame, int]:
    """One-way PROC FREQ table; returns (table, frequency missing)."""
    df, (sort,) = _apply_formats(df, [var], {var: fmt} if fmt else None)
    df = with_n(df) if order == "data" else df
    w = F.sum(F.col(weight)) if weight else F.count(F.lit(1))
    n_missing = 0
    if not missing:
        n_missing = df.filter(F.col(sort).isNull()).count()
        df = df.filter(F.col(sort).isNotNull())
    g = df.groupBy(var).agg(
        w.cast("double").alias("Frequency"),
        F.min(sort).alias("__sort"),
        *([F.min(N).alias("__data")] if order == "data" else []),
    )
    key = {
        "internal": [F.col("__sort").asc_nulls_first()],
        "formatted": [F.col(var).asc_nulls_first()],
        "freq": [F.col("Frequency").desc(), F.col("__sort")],
        "data": [F.col("__data")],
    }[order]
    total = Window.partitionBy()
    cum = Window.orderBy(*key).rowsBetween(Window.unboundedPreceding, Window.currentRow)
    out = (
        g.withColumn("Percent", 100 * F.col("Frequency") / F.sum("Frequency").over(total))
        .withColumn("CumFrequency", F.sum("Frequency").over(cum))
        .withColumn("CumPercent", 100 * F.col("CumFrequency") / F.sum("Frequency").over(total))
        .orderBy(*key)
        .select(var, "Frequency", "Percent", "CumFrequency", "CumPercent")
    )
    return out, n_missing


def crosstab(
    df: DataFrame, row: str, col: str, *, formats: dict | None = None, missing: bool = False, weight: str | None = None
) -> DataFrame:
    """Two-way PROC FREQ table in long form (Frequency, Percent, RowPct, ColPct)."""
    df, (rs, cs) = _apply_formats(df, [row, col], formats)
    if not missing:
        df = df.filter(F.col(row).isNotNull() & F.col(col).isNotNull())
    w = F.sum(F.col(weight)) if weight else F.count(F.lit(1))
    g = df.groupBy(row, col).agg(w.cast("double").alias("Frequency"), F.min(rs).alias("__r"), F.min(cs).alias("__c"))
    allw = Window.partitionBy()
    return (
        g.withColumn("Percent", 100 * F.col("Frequency") / F.sum("Frequency").over(allw))
        .withColumn("RowPct", 100 * F.col("Frequency") / F.sum("Frequency").over(Window.partitionBy(row)))
        .withColumn("ColPct", 100 * F.col("Frequency") / F.sum("Frequency").over(Window.partitionBy(col)))
        .orderBy("__r", "__c")
        .drop("__r", "__c")
    )


def chisq(table: DataFrame, row: str, col: str) -> DataFrame:
    """Pearson chi-square test for a crosstab (PROC FREQ / CHISQ)."""
    from scipy import stats

    pdf = table.toPandas().pivot(index=row, columns=col, values="Frequency").fillna(0)
    chi2, p, dof, _ = stats.chi2_contingency(pdf.values, correction=False)
    return table.sparkSession.createDataFrame(
        [("Chi-Square", float(dof), float(chi2), float(p))], "Statistic string, DF double, Value double, Prob double"
    )


def univariate(df: DataFrame, var: str, id: str | None = None) -> dict[str, pd.DataFrame]:
    """PROC UNIVARIATE: Moments, Basic Measures, Quantiles and Extreme Observations."""
    from scipy import stats

    cols = [var] + ([id] if id else [])
    pdf = with_n(df).select(N, *cols).toPandas()
    x = pdf[var].dropna().astype(float).to_numpy()
    n = len(x)
    mean, std = x.mean(), x.std(ddof=1)
    moments = pd.DataFrame(
        {
            "Statistic": [
                "N",
                "Mean",
                "Std Deviation",
                "Skewness",
                "Uncorrected SS",
                "Coeff Variation",
                "Sum Weights",
                "Sum Observations",
                "Variance",
                "Kurtosis",
                "Corrected SS",
                "Std Error Mean",
            ],
            "Value": [
                n,
                mean,
                std,
                stats.skew(x, bias=False),
                float((x**2).sum()),
                100 * std / mean,
                n,
                x.sum(),
                x.var(ddof=1),
                stats.kurtosis(x, bias=False),
                float(((x - mean) ** 2).sum()),
                std / math.sqrt(n),
            ],
        }
    )
    basic = pd.DataFrame(
        {
            "Measure": ["Mean", "Median", "Mode", "Std Deviation", "Variance", "Range", "Interquartile Range"],
            "Value": [
                mean,
                sas_percentile(x, 0.5),
                _mode(list(x)),
                std,
                x.var(ddof=1),
                x.max() - x.min(),
                sas_percentile(x, 0.75) - sas_percentile(x, 0.25),
            ],
        }
    )
    levels = [
        (1, "100% Max"),
        (0.99, "99%"),
        (0.95, "95%"),
        (0.9, "90%"),
        (0.75, "75% Q3"),
        (0.5, "50% Median"),
        (0.25, "25% Q1"),
        (0.1, "10%"),
        (0.05, "5%"),
        (0.01, "1%"),
        (0, "0% Min"),
    ]
    quantiles = pd.DataFrame({"Level": [l for _, l in levels], "Quantile": [sas_percentile(x, p) for p, _ in levels]})
    valid = pdf.dropna(subset=[var]).sort_values([var, N], kind="mergesort")
    lo, hi = valid.head(5), valid.tail(5)
    key = id or N
    extremes = pd.DataFrame(
        {
            "Lowest": lo[var].to_list(),
            "Lowest " + key: lo[key].to_list(),
            "Highest": hi[var].to_list(),
            "Highest " + key: hi[key].to_list(),
        }
    )
    missing = int(pdf[var].isna().sum())
    return {
        "Moments": moments,
        "BasicMeasures": basic,
        "Quantiles": quantiles,
        "ExtremeObs": extremes,
        "Missing": pd.DataFrame({"Missing": [missing]}),
    }


def ttest(df: DataFrame, class_: str, var: str) -> dict[str, pd.DataFrame]:
    """PROC TTEST with a CLASS variable: Statistics, TTests and Equality tables."""
    from scipy import stats

    pdf = df.select(class_, var).dropna().toPandas()
    groups = sorted(pdf[class_].unique())
    a, b = (pdf.loc[pdf[class_] == g, var].astype(float).to_numpy() for g in groups)
    rows = []
    for g, x in zip(groups, (a, b)):
        rows.append(
            {
                class_: g,
                "N": len(x),
                "Mean": x.mean(),
                "StdDev": x.std(ddof=1),
                "StdErr": x.std(ddof=1) / math.sqrt(len(x)),
                "Min": x.min(),
                "Max": x.max(),
            }
        )
    rows.append(
        {
            class_: "Diff (1-2)",
            "N": None,
            "Mean": a.mean() - b.mean(),
            "StdDev": None,
            "StdErr": None,
            "Min": None,
            "Max": None,
        }
    )
    pooled = stats.ttest_ind(a, b, equal_var=True)
    satt = stats.ttest_ind(a, b, equal_var=False)
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    satt_df = (va + vb) ** 2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    tests = pd.DataFrame(
        {
            "Method": ["Pooled", "Satterthwaite"],
            "Variances": ["Equal", "Unequal"],
            "DF": [len(a) + len(b) - 2, satt_df],
            "tValue": [pooled.statistic, satt.statistic],
            "Probt": [pooled.pvalue, satt.pvalue],
        }
    )
    s2a, s2b = a.var(ddof=1), b.var(ddof=1)
    num, den = (s2a, s2b) if s2a >= s2b else (s2b, s2a)
    dfn, dfd = (len(a) - 1, len(b) - 1) if s2a >= s2b else (len(b) - 1, len(a) - 1)
    fval = num / den
    pf = min(1.0, 2 * stats.f.sf(fval, dfn, dfd))
    equality = pd.DataFrame({"Method": ["Folded F"], "NumDF": [dfn], "DenDF": [dfd], "FValue": [fval], "ProbF": [pf]})
    return {"Statistics": pd.DataFrame(rows), "TTests": tests, "Equality": equality}


def tabulate(
    df: DataFrame,
    rows: Sequence[Sequence[str]],
    cols: Sequence[Sequence[str]],
    *,
    var: Sequence[str] | None = None,
    stats: Sequence[str] = ("n",),
    formats: dict | None = None,
    missing: bool = False,
    class_: Sequence[str] | None = None,
) -> DataFrame:
    """PROC TABULATE in long form.

    ``rows``/``cols`` are the concatenated terms of each dimension; each term lists its
    nested class variables, with ``"ALL"`` for a total, e.g. ``TABLES (Gender ALL),
    Region*Item`` -> ``rows=[["Gender"], ["ALL"]], cols=[["Region", "Item"]]``.
    Statistics may be n, sum, mean, ... and pctn, colpctn, rowpctn, pctsum,
    colpctsum, rowpctsum.  Returns one row per table cell:
    (Row, Column, Variable, Statistic, Value, row/col sort keys).
    """
    class_vars = sorted({v for term in list(rows) + list(cols) for v in term if v != "ALL"})
    df, sorts = _apply_formats(df, class_vars, formats)
    if not missing:
        for c in sorted(set(class_vars) | set(class_ or [])):
            df = df.filter(F.col(c).isNotNull())
    var = list(var or [None])
    pieces = []
    for ri, rterm in enumerate(rows):
        for ci, cterm in enumerate(cols):
            pieces.append(_tab_cells(df, ri, rterm, ci, cterm, var, stats, rows, cols))
    out = pieces[0]
    for p in pieces[1:]:
        out = out.unionByName(p)
    return out.orderBy("RowTerm", "RowSort", "ColTerm", "ColSort", "VarOrder", "StatOrder")


def _label(term, alias_prefix):
    parts = [F.lit("All") if v == "ALL" else F.coalesce(F.col(v).cast("string"), F.lit(".")) for v in term]
    return F.concat_ws(" / ", *parts)


def _sortkey(term):
    parts = [F.lit("~") if v == "ALL" else F.coalesce(F.col(f"__sort_{v}").cast("string"), F.lit("")) for v in term]
    return F.concat_ws("|", *[F.lpad(p, 20, " ") for p in parts])


def _tab_cells(df, ri, rterm, ci, cterm, var, stats, rows, cols):
    keys = [v for v in list(rterm) + list(cterm) if v != "ALL"]
    rkeys = [v for v in rterm if v != "ALL"]
    ckeys = [v for v in cterm if v != "ALL"]
    out = []
    for vi, v in enumerate(var):
        for si, s in enumerate(stats):
            low = s.lower()
            base = None
            if low.endswith("pctn") or low.endswith("pctsum"):
                measure = F.count(F.lit(1)) if low.endswith("pctn") else F.sum(v)
                denom_keys = {
                    "pctn": [],
                    "pctsum": [],
                    "colpctn": ckeys,
                    "colpctsum": ckeys,
                    "rowpctn": rkeys,
                    "rowpctsum": rkeys,
                }[low]
                g = df.groupBy(*keys).agg(
                    measure.cast("double").alias("__m"), *[F.min(f"__sort_{k}").alias(f"__sort_{k}") for k in keys]
                )
                w = Window.partitionBy(*denom_keys) if denom_keys else Window.partitionBy()
                if keys:
                    g = g.withColumn("Value", 100 * F.col("__m") / F.sum("__m").over(w))
                else:
                    g = g.withColumn("Value", F.lit(100.0))
                base = g
            else:
                expr = F.count(F.lit(1)).cast("double") if (low == "n" and v is None) else stat_expr(v, s)
                aggs = [expr.alias("Value")] + [F.min(f"__sort_{k}").alias(f"__sort_{k}") for k in keys]
                base = df.groupBy(*keys).agg(*aggs) if keys else df.agg(*aggs)
            base = base.select(
                _label(rterm, "r").alias("Row"),
                _label(cterm, "c").alias("Column"),
                F.lit(v or "").alias("Variable"),
                F.lit(s.upper() if low == "n" else s).alias("Statistic"),
                F.col("Value").cast("double").alias("Value"),
                F.lit(ri).alias("RowTerm"),
                _sortkey(rterm).alias("RowSort"),
                F.lit(ci).alias("ColTerm"),
                _sortkey(cterm).alias("ColSort"),
                F.lit(vi).alias("VarOrder"),
                F.lit(si).alias("StatOrder"),
            )
            out.append(base)
    res = out[0]
    for o in out[1:]:
        res = res.unionByName(o)
    return res


def tabulate_wide(long: DataFrame, fmt: str | None = None, cell_formats: dict | None = None) -> pd.DataFrame:
    """Pivot ``tabulate`` output into the familiar two-dimensional table.

    ``fmt`` is the PROC TABULATE ``FORMAT=`` option and ``cell_formats`` the ``*f=`` crossings,
    keyed by ``"Var|stat"``, ``"Var"`` or ``"stat"`` (most specific wins).
    """
    pdf = long.toPandas()
    if fmt or cell_formats:
        cell_formats = {k.lower(): v for k, v in (cell_formats or {}).items()}

        def show(r):
            var, stat = (r["Variable"] or "").lower(), (r["Statistic"] or "").lower()
            f = cell_formats.get(f"{var}|{stat}") or cell_formats.get(var) or cell_formats.get(stat) or fmt
            return put(r["Value"], f).strip() if f else r["Value"]

        pdf["Value"] = pdf.apply(show, axis=1)
    pdf["Col"] = pdf.apply(lambda r: " | ".join(x for x in (r["Column"], r["Variable"], r["Statistic"]) if x), axis=1)
    row_order = list(dict.fromkeys(pdf.sort_values(["RowTerm", "RowSort"])["Row"]))
    col_order = list(dict.fromkeys(pdf.sort_values(["ColTerm", "ColSort", "VarOrder", "StatOrder"])["Col"]))
    wide = pdf.pivot_table(index="Row", columns="Col", values="Value", aggfunc="first")
    wide = wide.reindex(index=row_order, columns=col_order)
    wide.columns.name = None
    return wide.reset_index()


def transpose(
    df: DataFrame,
    var: Sequence[str],
    by: Sequence[str] | None = None,
    id: str | None = None,
    prefix: str = "COL",
    name: str = "_NAME_",
) -> DataFrame:
    """PROC TRANSPOSE."""
    by = list(by or [])
    df = with_n(df)
    long = df.unpivot([N] + by + ([id] if id else []), list(var), name, "__value")
    if id:
        piv_key = F.col(id).cast("string")
    else:
        rn = F.row_number().over(Window.partitionBy(*by, name).orderBy(N))
        piv_key = F.concat(F.lit(prefix), rn.cast("string"))
    long = long.withColumn("__key", piv_key).withColumn(
        "__var", F.array_position(F.array(*[F.lit(v) for v in var]), F.col(name))
    )
    keys = long.select("__key", N).groupBy("__key").agg(F.min(N).alias("o")).orderBy("o").collect()
    order = [r["__key"] for r in keys]
    wide = long.groupBy(*by, name, "__var").pivot("__key", order).agg(F.first("__value"))
    return wide.orderBy(*by, "__var").drop("__var")


def rank(
    df: DataFrame,
    var: Sequence[str],
    out: Sequence[str] | None = None,
    *,
    groups: int | None = None,
    descending: bool = False,
    by: Sequence[str] | None = None,
    ties: str = "mean",
) -> DataFrame:
    """PROC RANK (TIES=MEAN by default, GROUPS= for quantile groups)."""
    out = list(out or var)
    by = list(by or [])
    df = with_n(df)
    for v, o in zip(var, out):
        order = F.col(v).desc() if descending else F.col(v).asc()
        w = Window.partitionBy(*by).orderBy(order) if by else Window.orderBy(order)
        same = Window.partitionBy(*by, v)
        nonmiss = Window.partitionBy(*by) if by else Window.partitionBy()
        r = F.rank().over(w).cast("double")
        cnt = F.count(F.lit(1)).over(same)
        if ties == "mean":
            r = r + (cnt - 1) / 2.0
        elif ties == "high":
            r = r + (cnt - 1)
        df = df.withColumn(o, F.when(F.col(v).isNotNull(), r))
        if groups:
            n = F.count(F.col(v)).over(nonmiss)
            df = df.withColumn(o, F.floor(F.col(o) * groups / (n + 1)).cast("double"))
    return df.orderBy(N).drop(N)


def surveyselect(df: DataFrame, n: int | None = None, rate: float | None = None, seed: int = 0) -> DataFrame:
    """PROC SURVEYSELECT METHOD=SRS (simple random sample without replacement).

    Uses Spark's RNG, so the rows chosen differ from SAS for the same SEED.
    """
    df = with_n(df)
    if n is None:
        n = int(round(rate * df.count()))
    sample = df.orderBy(F.rand(seed)).limit(n)
    return sample.orderBy(N).drop(N)


def contents(df: DataFrame, labels: dict | None = None) -> DataFrame:
    """PROC CONTENTS variable list (Spark types instead of SAS Num/Char lengths)."""
    labels = labels or {}
    rows = []
    for i, f in enumerate(df.schema.fields, 1):
        typ = "Char" if isinstance(f.dataType, T.StringType) else "Num"
        rows.append((float(i), f.name, typ, f.dataType.simpleString(), labels.get(f.name)))
    return df.sparkSession.createDataFrame(
        rows, "Num double, Variable string, Type string, SparkType string, Label string"
    )


def sort_nodupkey(df: DataFrame, by: Sequence[str]) -> DataFrame:
    """PROC SORT NODUPKEY: keep the first observation of each BY value."""
    df = with_n(df)
    w = Window.partitionBy(*by).orderBy(N)
    return df.withColumn("__rn", F.row_number().over(w)).filter("__rn = 1").orderBy(*by).drop("__rn", N)
