"""Listing/report output: the PySpark stand-in for PROC PRINT, ODS HTML and FILE PRINT.

Every call writes ``<section>/<name>.html`` (formatted like the SAS listing) and, for
tables, ``<section>/<name>.csv`` (raw values) under ``SAS_OUTPUT_DIR``.
"""

from __future__ import annotations

import datetime as dt
import html
import math
import re
from typing import Callable, Iterable

import pandas as pd
from pyspark.sql import DataFrame

from .formats import ValueFormat, number, put
from .paths import output_path

CSS = """
body{font-family:Arial,Helvetica,sans-serif;margin:24px;color:#112277}
h1,h2,h3{font-weight:normal;text-align:center;margin:4px}
h1{font-size:16px} h2{font-size:14px} h3{font-size:13px}
table{border-collapse:collapse;margin:12px auto;font-size:12px}
th{background:#edf2f9;color:#112277;border:1px solid #c1c1c1;padding:3px 8px}
td{border:1px solid #c1c1c1;padding:3px 8px;color:#000;text-align:right}
td.c{text-align:left} p.note{text-align:center;font-size:12px;color:#000}
pre{font-size:12px;color:#000;margin:12px auto;width:max-content}
img{display:block;margin:12px auto;max-width:100%}
"""


_NUMERIC_TEXT = re.compile(r"\s*[-$(]?[\d,.]+%?\)?\s*")


def _titles(title) -> list[str]:
    if title is None:
        return []
    return [title] if isinstance(title, str) else list(title)


def _page(titles: list[str], body: str) -> str:
    heads = "".join(f"<h{min(i + 1, 3)}>{html.escape(t)}</h{min(i + 1, 3)}>" for i, t in enumerate(titles))
    return (
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(titles[0] if titles else '')}"
        f"</title><style>{CSS}</style></head><body>{heads}{body}</body></html>"
    )


def cell(v, fmt: str | Callable | None = None) -> str:
    if fmt is not None and not (v is None or (isinstance(v, float) and math.isnan(v))):
        return fmt(v) if callable(fmt) else put(v, fmt)
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "."
    if isinstance(v, pd.Timestamp):
        v = v.date()
    if isinstance(v, dt.date):
        return str((v - dt.date(1960, 1, 1)).days) if fmt == "raw" else v.isoformat()
    if isinstance(v, (bool,)):
        return str(int(v))
    if isinstance(v, (int, float)):
        return number(float(v))
    return str(v)


def to_pandas(df) -> pd.DataFrame:
    if isinstance(df, DataFrame):
        return df.toPandas()
    return df


def html_table(
    pdf: pd.DataFrame,
    formats: dict | None = None,
    labels: dict | None = None,
    obs: bool = False,
    index_label: str = "Obs",
) -> str:
    formats = {k.lower(): v for k, v in (formats or {}).items()}
    labels = {k.lower(): v for k, v in (labels or {}).items()}
    cols = list(pdf.columns)
    head = (f"<th>{index_label}</th>" if obs else "") + "".join(
        f"<th>{html.escape(str(labels.get(str(c).lower(), c)))}</th>" for c in cols
    )
    rows = []
    for i, rec in enumerate(pdf.itertuples(index=False), 1):
        tds = [f"<td>{i}</td>"] if obs else []
        for c, v in zip(cols, rec):
            text = cell(None if (v is pd.NaT) else v, formats.get(str(c).lower()))
            klass = " class='c'" if isinstance(v, str) and not _NUMERIC_TEXT.fullmatch(v) else ""
            tds.append(f"<td{klass}>{html.escape(text)}</td>")
        rows.append("<tr>" + "".join(tds) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


class Output:
    """Writes the listings for one chapter (``Output('ch03')``)."""

    def __init__(self, section: str):
        self.section = section

    def path(self, name: str, ext: str):
        return output_path(self.section, f"{name}.{ext}")

    def print(
        self,
        df,
        name: str,
        title=None,
        *,
        var: Iterable[str] | None = None,
        id: Iterable[str] | str | None = None,
        by: Iterable[str] | str | None = None,
        sum: Iterable[str] | None = None,
        formats: dict | None = None,
        labels: dict | None = None,
        noobs: bool = False,
        obs: int | None = None,
        note: str | None = None,
    ):
        """PROC PRINT."""
        pdf = to_pandas(df.limit(obs) if (obs and isinstance(df, DataFrame)) else df)
        if obs and not isinstance(df, DataFrame):
            pdf = pdf.head(obs)
        ids = [id] if isinstance(id, str) else list(id or [])
        bys = [by] if isinstance(by, str) else list(by or [])
        cols = ids + [c for c in (var or [c for c in pdf.columns if c not in ids + bys]) if c not in ids]
        cols = list(dict.fromkeys(c for c in cols if c in pdf.columns))
        pdf[[b for b in bys if b not in cols] + cols].to_csv(self.path(name, "csv"), index=False)
        parts = []
        groups = [((), pdf)] if not bys else list(pdf.groupby(bys, sort=False, dropna=False))
        for key, part in groups:
            if bys:
                key = key if isinstance(key, tuple) else (key,)
                fmts = {k.lower(): v for k, v in (formats or {}).items()}
                parts.append(
                    "<p class='note'>"
                    + html.escape(", ".join(f"{b}={cell(k, fmts.get(b.lower()))}" for b, k in zip(bys, key)))
                    + "</p>"
                )
            view = part[cols].copy()
            if sum:
                total = {c: (view[c].sum() if c in sum else None) for c in cols}
                view = pd.concat([view, pd.DataFrame([total])], ignore_index=True)
            parts.append(html_table(view, formats, labels, obs=not noobs and not ids))
        if sum and bys:
            grand = pd.DataFrame([{c: (pdf[c].sum() if c in sum else None) for c in cols}])
            parts.append("<p class='note'>Grand total</p>" + html_table(grand, formats, labels, obs=False))
        if note:
            parts.append(f"<p class='note'>{html.escape(note)}</p>")
        self.path(name, "html").write_text(_page(_titles(title), "".join(parts)))
        return df

    def table(
        self,
        df,
        name: str,
        title=None,
        *,
        formats: dict | None = None,
        labels: dict | None = None,
        note: str | None = None,
    ):
        """Summary tables (PROC MEANS/FREQ/TABULATE/REPORT/SQL output)."""
        pdf = to_pandas(df)
        pdf.to_csv(self.path(name, "csv"), index=False)
        body = html_table(pdf, formats, labels)
        if note:
            body += f"<p class='note'>{html.escape(note)}</p>"
        self.path(name, "html").write_text(_page(_titles(title), body))
        return df

    def tables(self, items: list[tuple[str, object]], name: str, title=None, formats: dict | None = None):
        """Several tables on one page (e.g. PROC UNIVARIATE output objects)."""
        body = ""
        for caption, df in items:
            pdf = to_pandas(df)
            body += f"<h3>{html.escape(caption)}</h3>" + html_table(pdf, formats)
        self.path(name, "html").write_text(_page(_titles(title), body))

    def text(self, lines: Iterable[str], name: str, title=None) -> list[str]:
        """``FILE PRINT; PUT ...;`` output."""
        lines = list(lines)
        self.path(name, "txt").write_text("\n".join(lines) + "\n")
        body = "<pre>" + html.escape("\n".join(lines)) + "</pre>"
        self.path(name, "html").write_text(_page(_titles(title), body))
        return lines

    def figure(self, fig, name: str, title=None):
        """ODS graphics -> PNG (and an HTML page embedding it)."""
        png = self.path(name, "png")
        fig.savefig(png, dpi=110, bbox_inches="tight")
        import matplotlib.pyplot as plt

        plt.close(fig)
        self.path(name, "html").write_text(_page(_titles(title), f"<img src='{png.name}'>"))
        return png


def formatted(pdf: pd.DataFrame, formats: dict[str, str | ValueFormat]) -> pd.DataFrame:
    out = pdf.copy()
    for col, fmt in formats.items():
        out[col] = [cell(v, fmt) for v in out[col]]
    return out
