"""PROC SGPLOT stand-ins drawn with matplotlib (Agg backend, written as PNG).

Data are aggregated in Spark first; only the small aggregated result (or the plotted
columns) is brought to the driver.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyspark.sql import DataFrame  # noqa: E402
from pyspark.sql import functions as F  # noqa: E402

COLORS = ["#6f7eb3", "#d05b5b", "#66a5a0", "#a9865b", "#94bdd8", "#b689cd", "#e0c35c"]


def new(title: str | list[str] | None = None, xlabel: str | None = None, ylabel: str | None = None, size=(7, 4.5)):
    fig, ax = plt.subplots(figsize=size)
    if title:
        ax.set_title("\n".join([title] if isinstance(title, str) else title))
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.3)
    return fig, ax


def bar_data(
    df: DataFrame, category: str, response: str | None = None, stat: str = "freq", group: str | None = None
) -> pd.DataFrame:
    """Aggregate for VBAR/HBAR: frequency, sum or mean of ``response`` per category (and group)."""
    keys = [category] + ([group] if group else [])
    if response is None or stat == "freq":
        agg = F.count(F.lit(1)).alias("value")
    elif stat == "mean":
        agg = F.avg(response).alias("value")
    else:
        agg = F.sum(response).alias("value")
    return df.filter(F.col(category).isNotNull()).groupBy(*keys).agg(agg).orderBy(*keys).toPandas()


def bar(
    df: DataFrame,
    category: str,
    *,
    response: str | None = None,
    stat: str = "freq",
    group: str | None = None,
    groupdisplay: str = "stack",
    horizontal: bool = False,
    title=None,
    order: list | None = None,
    datalabel: bool = False,
    fill: bool = True,
):
    """VBAR / HBAR."""
    data = bar_data(df, category, response, stat, group)
    label = "Frequency" if (response is None or stat == "freq") else f"{response} ({stat.title()})"
    fig, ax = new(title, category if not horizontal else label, label if not horizontal else category)
    cats = order or list(dict.fromkeys(data[category]))
    pos = np.arange(len(cats))
    draw = ax.barh if horizontal else ax.bar
    if group:
        groups = list(dict.fromkeys(data[group]))
        width = 0.8 / (len(groups) if groupdisplay == "cluster" else 1)
        base = np.zeros(len(cats))
        for i, g in enumerate(groups):
            vals = np.array([data.loc[(data[category] == c) & (data[group] == g), "value"].sum() for c in cats])
            offset = (i - (len(groups) - 1) / 2) * width if groupdisplay == "cluster" else 0
            kwargs = {"left" if horizontal else "bottom": base} if groupdisplay != "cluster" else {}
            draw(pos + offset, vals, width, color=COLORS[i % len(COLORS)], label=str(g), **kwargs)
            if groupdisplay != "cluster":
                base = base + vals
        ax.legend(title=group)
    else:
        vals = [data.loc[data[category] == c, "value"].sum() for c in cats]
        bars = draw(pos, vals, 0.7, color=COLORS[0] if fill else "none", edgecolor="#333")
        if datalabel:
            ax.bar_label(bars, fmt="%g")
    (ax.set_yticks if horizontal else ax.set_xticks)(pos, [str(c) for c in cats])
    return fig, data


def histogram(
    df: DataFrame,
    var: str,
    *,
    title=None,
    bins: int | str = "auto",
    density: str | None = None,
    group: str | None = None,
    binwidth: float | None = None,
    binstart: float | None = None,
):
    """HISTOGRAM (+ DENSITY normal/kernel overlays)."""
    pdf = df.select(var, *([group] if group else [])).dropna(subset=[var]).toPandas()
    fig, ax = new(title, var, "Percent")
    x = pdf[var].astype(float)
    if binwidth:
        start = binstart if binstart is not None else np.floor(x.min() / binwidth) * binwidth
        bins = np.arange(start - binwidth / 2, x.max() + binwidth, binwidth)
    if isinstance(bins, str):
        bins = np.histogram_bin_edges(x, bins)
    weights = np.ones(len(x)) * 100 / len(x)
    counts, edges, _ = ax.hist(x, bins=bins, weights=weights, color=COLORS[0], edgecolor="white", alpha=0.85)
    grid = np.linspace(edges[0], edges[-1], 200)
    width = edges[1] - edges[0]
    if density in ("normal", "both"):
        from scipy import stats

        ax.plot(grid, stats.norm.pdf(grid, x.mean(), x.std(ddof=1)) * 100 * width, color="#1f3f8f", label="Normal")
    if density in ("kernel", "both"):
        from scipy import stats

        ax.plot(grid, stats.gaussian_kde(x)(grid) * 100 * width, color="#b23a3a", label="Kernel")
    if density:
        ax.legend()
    return fig, pd.DataFrame({"bin_start": edges[:-1], "bin_end": edges[1:], "percent": counts})


def box(df: DataFrame, var: str, category: str | None = None, *, horizontal: bool = False, title=None):
    """VBOX / HBOX."""
    pdf = df.select(var, *([category] if category else [])).dropna(subset=[var]).toPandas()
    fig, ax = new(title)
    if category:
        cats = sorted(pdf[category].dropna().unique())
        data = [pdf.loc[pdf[category] == c, var].astype(float) for c in cats]
        labels = [str(c) for c in cats]
    else:
        data, labels = [pdf[var].astype(float)], [var]
    ax.boxplot(
        data,
        vert=not horizontal,
        tick_labels=labels,
        showmeans=True,
        whis=1.5,
        patch_artist=True,
        boxprops={"facecolor": "#dfe5f3"},
    )
    (ax.set_xlabel if horizontal else ax.set_ylabel)(var)
    return fig, pdf


def scatter(
    df: DataFrame,
    x: str,
    y: str,
    *,
    group: str | None = None,
    title=None,
    ax=None,
    fig=None,
    datalabel: str | None = None,
):
    """SCATTER."""
    cols = [x, y] + ([group] if group else []) + ([datalabel] if datalabel else [])
    pdf = df.select(*dict.fromkeys(cols)).toPandas()
    if ax is None:
        fig, ax = new(title, x, y)
    if group:
        for i, (g, part) in enumerate(pdf.groupby(group, dropna=False)):
            ax.scatter(part[x], part[y], s=18, color=COLORS[i % len(COLORS)], label=str(g))
        ax.legend(title=group)
    else:
        ax.scatter(pdf[x], pdf[y], s=18, color=COLORS[0])
    if datalabel:
        for _, r in pdf.iterrows():
            ax.annotate(str(r[datalabel]), (r[x], r[y]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    return fig, pdf


def series(df: DataFrame, x: str, y: str, *, group: str | None = None, title=None, markers: bool = False):
    """SERIES."""
    cols = [x, y] + ([group] if group else [])
    pdf = df.select(*cols).orderBy(*([group] if group else []), x).toPandas()
    fig, ax = new(title, x, y)
    style = "-o" if markers else "-"
    if group:
        for i, (g, part) in enumerate(pdf.groupby(group)):
            ax.plot(part[x], part[y], style, color=COLORS[i % len(COLORS)], label=str(g), ms=4)
        ax.legend(title=group)
    else:
        ax.plot(pdf[x], pdf[y], style, color=COLORS[0], ms=4)
    return fig, pdf


def reg(
    df: DataFrame,
    x: str,
    y: str,
    *,
    degree: int = 1,
    clm: bool = False,
    cli: bool = False,
    group: str | None = None,
    title=None,
    alpha: float = 0.05,
):
    """REG: scatter plus a least-squares fit with optional confidence/prediction limits."""
    from scipy import stats

    pdf = df.select(x, y, *([group] if group else [])).dropna(subset=[x, y]).toPandas()
    fig, ax = new(title, x, y)
    parts = list(pdf.groupby(group)) if group else [(None, pdf)]
    fits = []
    for i, (g, part) in enumerate(parts):
        xs, ys = part[x].astype(float).to_numpy(), part[y].astype(float).to_numpy()
        color = COLORS[i % len(COLORS)]
        ax.scatter(xs, ys, s=12, color=color, alpha=0.6, label=None if g is None else str(g))
        X = np.vander(xs, degree + 1)
        beta, *_ = np.linalg.lstsq(X, ys, rcond=None)
        grid = np.linspace(xs.min(), xs.max(), 100)
        G = np.vander(grid, degree + 1)
        fit = G @ beta
        ax.plot(grid, fit, color=color, lw=2)
        n, p = len(xs), degree + 1
        resid = ys - X @ beta
        s2 = resid @ resid / (n - p)
        xtx_inv = np.linalg.pinv(X.T @ X)
        lev = np.einsum("ij,jk,ik->i", G, xtx_inv, G)
        t = stats.t.ppf(1 - alpha / 2, n - p)
        if clm:
            half = t * np.sqrt(s2 * lev)
            ax.fill_between(grid, fit - half, fit + half, color=color, alpha=0.25, label="95% Confidence Limits")
        if cli:
            half = t * np.sqrt(s2 * (1 + lev))
            ax.plot(grid, fit - half, "--", color=color, lw=1)
            ax.plot(grid, fit + half, "--", color=color, lw=1, label="95% Prediction Limits")
        fits.append({"group": g, "coefficients": beta.tolist(), "rmse": float(np.sqrt(s2)), "n": n})
    if group or clm or cli:
        ax.legend()
    return fig, pd.DataFrame(fits)


def lowess(xs: np.ndarray, ys: np.ndarray, frac: float = 0.5, grid: np.ndarray | None = None) -> tuple:
    """Locally weighted (tricube) linear regression, as drawn by the LOESS statement."""
    order = np.argsort(xs)
    xs, ys = xs[order], ys[order]
    grid = xs if grid is None else grid
    k = max(int(np.ceil(frac * len(xs))), 3)
    out = []
    for g in grid:
        d = np.abs(xs - g)
        h = np.sort(d)[k - 1] or 1e-9
        w = np.clip(1 - (d / h) ** 3, 0, None) ** 3
        W = np.sqrt(w)
        A = np.c_[np.ones_like(xs), xs - g] * W[:, None]
        beta, *_ = np.linalg.lstsq(A, ys * W, rcond=None)
        out.append(beta[0])
    return grid, np.array(out)


def smooth(df: DataFrame, x: str, y: str, *, method: str = "loess", title=None):
    """LOESS / PBSPLINE fit lines over a scatter plot."""
    pdf = df.select(x, y).dropna().toPandas()
    xs, ys = pdf[x].astype(float).to_numpy(), pdf[y].astype(float).to_numpy()
    fig, ax = new(title, x, y)
    ax.scatter(xs, ys, s=12, color=COLORS[0], alpha=0.6)
    grid = np.linspace(xs.min(), xs.max(), 200)
    if method == "loess":
        gx, gy = lowess(xs, ys, grid=grid)
    else:
        from scipy.interpolate import UnivariateSpline

        agg = pdf.groupby(x)[y].mean()
        spline = UnivariateSpline(agg.index.to_numpy(float), agg.to_numpy(float), k=3)
        gx, gy = grid, spline(grid)
    ax.plot(gx, gy, color=COLORS[1], lw=2, label=method.upper())
    ax.legend()
    return fig, pd.DataFrame({x: gx, y: gy})
