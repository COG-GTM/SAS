"""SAS formats and informats.

* ``value_format`` / ``invalue_format`` take the body of a ``PROC FORMAT`` VALUE or
  INVALUE statement verbatim and return an object usable from Python (``fmt(x)``) and
  from Spark (``fmt.col(F.col("x"))``).
* ``put``/``put_col`` implement the SAS-supplied formats used in the book
  (DOLLAR, COMMA, DATE9, MMDDYY, WORDDATE, Zw., SSN11, w.d, ...).
"""

from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass, field

from pyspark.sql import Column
from pyspark.sql import functions as F

from .sas_input import parse_date

_TOKEN = re.compile(r"""'(?:[^']|'')*'[dD]?|"(?:[^"]|"")*"[dD]?|\[[^\]]*\]|[=,<\-]|[^\s=,<\-'"\[]+""")
_FMT_NAME = re.compile(r"^(\$?)([A-Za-z_]*?)(\d*)\.(\d*)$")
_MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
_DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@dataclass
class _Range:
    lo: object = None  # None means LOW (or a single missing value when missing=True)
    hi: object = None  # None means HIGH
    lo_excl: bool = False
    hi_excl: bool = False
    missing: bool = False
    other: bool = False

    def matches(self, v) -> bool:
        if self.other:
            return True
        if self.missing:
            return v is None
        if v is None:
            return False
        if self.lo is not None and (v < self.lo or (self.lo_excl and v == self.lo)):
            return False
        if self.hi is not None and (v > self.hi or (self.hi_excl and v == self.hi)):
            return False
        return True

    def condition(self, c: Column) -> Column:
        if self.other:
            return F.lit(True)
        if self.missing:
            return c.isNull()
        cond = c.isNotNull()
        if self.lo is not None:
            cond = cond & ((c > F.lit(self.lo)) if self.lo_excl else (c >= F.lit(self.lo)))
        if self.hi is not None:
            cond = cond & ((c < F.lit(self.hi)) if self.hi_excl else (c <= F.lit(self.hi)))
        return cond


def _literal(tok: str, char: bool):
    if tok[0] in "'\"":
        quote = tok[0]
        is_date = tok[-1] in "dD" and tok[-2] == quote
        text = tok[1:-2] if is_date else tok[1:-1]
        text = text.replace(quote * 2, quote)
        if is_date:
            return parse_date(text, "date")
        return text
    if char:
        return tok
    return float(tok)


def _parse_body(body: str, char: bool):
    tokens = _TOKEN.findall(body)
    entries: list[tuple[list[_Range], str]] = []
    i = 0
    while i < len(tokens):
        ranges: list[_Range] = []
        while True:
            tok = tokens[i]
            low = tok.lower()
            rng = _Range()
            if low == "other":
                rng.other = True
                i += 1
            else:
                if low == "low":
                    lo = None
                elif tok == "." or (tok[0] in "'\"" and tok[1:-1].strip() == "" and char):
                    rng.missing = True
                    lo = None
                else:
                    lo = _literal(tok, char)
                i += 1
                if i < len(tokens) and tokens[i] == "<":
                    rng.lo_excl = True
                    i += 1
                if i < len(tokens) and tokens[i] == "-":
                    i += 1
                    if tokens[i] == "<":
                        rng.hi_excl = True
                        i += 1
                    hi_tok = tokens[i]
                    hi = None if hi_tok.lower() == "high" else _literal(hi_tok, char)
                    i += 1
                    rng.lo, rng.hi = lo, hi
                elif not rng.missing:
                    rng.lo = rng.hi = lo
            ranges.append(rng)
            if tokens[i] == ",":
                i += 1
                continue
            break
        if tokens[i] != "=":
            raise ValueError(f"expected '=' in format body near {tokens[i : i + 3]}")
        label = tokens[i + 1]
        i += 2
        entries.append((ranges, label))
    return entries


def _label_text(tok: str) -> str:
    if tok[0] in "'\"":
        return tok[1:-1].replace(tok[0] * 2, tok[0])
    return tok


def _default_text(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, float):
        return number(v)
    return str(v)


@dataclass
class ValueFormat:
    """A user-defined format created with ``PROC FORMAT; VALUE ...``."""

    name: str
    entries: list
    char: bool = False
    multilabel: bool = False
    _labels: list = field(default_factory=list)

    def _label(self, label: str, v):
        if label.startswith("["):
            return put(v, label[1:-1])
        return _label_text(label)

    def __call__(self, v):
        for ranges, label in self.entries:
            if any(r.matches(v) for r in ranges):
                return self._label(label, v)
        return _default_text(v)

    def labels(self, v) -> list[str]:
        """All matching labels (MULTILABEL formats)."""
        out = [self._label(label, v) for ranges, label in self.entries if any(r.matches(v) for r in ranges)]
        return out or [_default_text(v)]

    def _label_col(self, label: str, c: Column) -> Column:
        if label.startswith("["):
            return put_col(c, label[1:-1])
        return F.lit(_label_text(label))

    def col(self, c: Column | str) -> Column:
        """Spark expression equivalent to ``put(c, fmt.)``."""
        c = F.col(c) if isinstance(c, str) else c
        default = c.cast("string")
        if not self.char:
            default = F.regexp_replace(default, r"\.0$", "")
        expr = None
        for ranges, label in self.entries:
            cond = ranges[0].condition(c)
            for r in ranges[1:]:
                cond = cond | r.condition(c)
            value = self._label_col(label, c)
            expr = F.when(cond, value) if expr is None else expr.when(cond, value)
        return default if expr is None else expr.otherwise(default)

    def labels_col(self, c: Column | str) -> Column:
        """Array of all matching labels, for MULTILABEL formats (explode it)."""
        c = F.col(c) if isinstance(c, str) else c
        items = []
        for ranges, label in self.entries:
            cond = ranges[0].condition(c)
            for r in ranges[1:]:
                cond = cond | r.condition(c)
            items.append(F.when(cond, self._label_col(label, c)))
        return F.filter(F.array(*items), lambda x: x.isNotNull())

    def order(self) -> list[str]:
        """Labels in definition order (PROC FORMAT NOTSORTED / ORDER=DATA)."""
        seen: list[str] = []
        for _, label in self.entries:
            text = _label_text(label)
            if text not in seen:
                seen.append(text)
        return seen

    def cntlout(self) -> list[dict]:
        """Rows equivalent to ``PROC FORMAT CNTLOUT=``."""
        rows = []
        for ranges, label in self.entries:
            for r in ranges:
                rows.append(
                    {
                        "FMTNAME": self.name.lstrip("$").upper(),
                        "START": "**OTHER**" if r.other else ("LOW" if r.lo is None else _default_text(r.lo)),
                        "END": "**OTHER**" if r.other else ("HIGH" if r.hi is None else _default_text(r.hi)),
                        "LABEL": _label_text(label),
                        "TYPE": "C" if self.char else "N",
                    }
                )
        return rows


def value_format(name: str, body: str, multilabel: bool = False) -> ValueFormat:
    char = name.startswith("$")
    return ValueFormat(name, _parse_body(body, char), char, multilabel)


def format_from_cntlin(name: str, rows: list[dict], char: bool | None = None) -> ValueFormat:
    """``PROC FORMAT CNTLIN=`` from rows with START, optional END, LABEL (and HLO='O')."""
    char = name.startswith("$") if char is None else char
    entries = []
    for row in rows:
        rec = {k.lower(): v for k, v in row.items()}
        if str(rec.get("hlo") or "").upper() == "O":
            rng = _Range(other=True)
        else:
            start = rec["start"]
            end = rec.get("end", start)
            if not char:
                start, end = float(start), float(end if end is not None else start)
            rng = _Range(start, end if end is not None else start)
        entries.append(([rng], "'" + str(rec["label"]).replace("'", "''") + "'"))
    return ValueFormat(name, entries, char)


@dataclass
class InFormat:
    """A user-defined informat created with ``PROC FORMAT; INVALUE ...``."""

    name: str
    entries: list
    char_out: bool
    upcase: bool = False

    def __call__(self, text):
        if text is None:
            return None
        text = str(text).strip()
        if self.upcase:
            text = text.upper()
        try:
            num = float(text)
        except ValueError:
            num = None
        for ranges, label in self.entries:
            for r in ranges:
                probe = num if isinstance(r.lo, float) or isinstance(r.hi, float) else text
                if r.other or (probe is not None and r.matches(probe)) or (r.missing and not text):
                    return self._value(label, text, num)
        return self._value("_same_", text, num)

    def _value(self, label: str, text: str, num):
        low = label.lower()
        if low == "_same_":
            return text or None if self.char_out else num
        if low == "_error_" or label == ".":
            return None
        if label[0] in "'\"":
            value = _label_text(label)
            return (value.strip() or None) if self.char_out else float(value)
        return label if self.char_out else float(label)

    def col(self, c: Column | str) -> Column:
        """Spark expression equivalent to ``input(c, informat.)``."""
        c = F.col(c) if isinstance(c, str) else c
        text = F.trim(c.cast("string"))
        if self.upcase:
            text = F.upper(text)
        num = text.cast("double")
        expr = None
        for ranges, label in self.entries:
            cond = None
            for r in ranges:
                numeric = isinstance(r.lo, float) or isinstance(r.hi, float)
                one = r.condition(num if numeric else text) if not r.missing else text.isNull()
                cond = one if cond is None else cond | one
            low = label.lower()
            if low == "_same_":
                value = text if self.char_out else num
            elif low == "_error_" or label == ".":
                value = F.lit(None).cast("string" if self.char_out else "double")
            elif self.char_out:
                value = F.lit(_label_text(label))
            else:
                value = F.lit(float(_label_text(label)))
            expr = F.when(cond, value) if expr is None else expr.when(cond, value)
        default = text if self.char_out else num
        return default if expr is None else expr.otherwise(default)


def invalue_format(name: str, body: str, upcase: bool = False) -> InFormat:
    char_out = name.startswith("$")
    return InFormat(name, _parse_body(body, char=False), char_out, upcase)


# ---------------------------------------------------------------------------
# SAS-supplied formats
# ---------------------------------------------------------------------------


def number(v, d: int | None = None) -> str:
    """BESTw. (``d`` None) or w.d formatting."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "."
    if d is not None:
        return f"{v:.{d}f}"
    if float(v).is_integer():
        return str(int(v))
    return f"{v:.10g}"


def _split(fmt: str):
    m = _FMT_NAME.match(fmt.strip())
    if not m:
        raise ValueError(f"bad format {fmt!r}")
    _, name, w, d = m.groups()
    return name.lower(), int(w) if w else None, int(d) if d else None


def put(v, fmt: str) -> str:
    """Python implementation of ``put(value, fmt.)`` for the formats used in the book."""
    name, w, d = _split(fmt)
    if v is None:
        return "." if name not in ("", "char") or fmt.startswith("$") is False else ""
    if isinstance(v, dt.datetime):
        v = v.date()
    if isinstance(v, dt.date):
        if name in ("date",):
            return v.strftime("%d%b%Y" if (w or 9) >= 9 else "%d%b%y").upper()
        if name == "mmddyy":
            return v.strftime("%m/%d/%Y" if (w or 8) >= 10 else "%m/%d/%y")
        if name == "ddmmyy":
            return v.strftime("%d/%m/%Y" if (w or 8) >= 10 else "%d/%m/%y")
        if name == "yymmdd":
            return v.strftime("%Y-%m-%d" if (w or 8) >= 10 else "%y-%m-%d")
        if name == "monyy":
            return v.strftime("%b%Y" if (w or 5) >= 7 else "%b%y").upper()
        if name == "worddate":
            return f"{_MONTH_NAMES[v.month - 1]} {v.day}, {v.year}"
        if name == "weekdate":
            return f"{_DAY_NAMES[v.weekday()]}, {_MONTH_NAMES[v.month - 1]} {v.day}, {v.year}"
        if name == "downame":
            return _DAY_NAMES[v.weekday()]
        if name == "monname":
            return _MONTH_NAMES[v.month - 1]
        if name == "year":
            return str(v.year)
        if name == "weekday":
            return str((v.weekday() + 1) % 7 + 1)
        return v.isoformat()
    if isinstance(v, str):
        return v[:w] if w else v
    if name == "dollar":
        return ("-" if v < 0 else "") + "$" + f"{abs(v):,.{d or 0}f}"
    if name == "comma":
        return f"{v:,.{d or 0}f}"
    if name == "percent":
        return f"{v * 100:.{d or 0}f}%"
    if name == "z":
        return f"{v:0{w}.{d or 0}f}"
    if name == "ssn":
        s = f"{int(v):09d}"
        return f"{s[:3]}-{s[3:5]}-{s[5:]}"
    if name in ("", "best"):
        if d is not None or (name == "" and w is not None):
            return f"{v:.{d or 0}f}"
        return number(v)
    raise ValueError(f"format {fmt!r} not implemented")


_SPARK_DATE = {
    "date": ("ddMMMyyyy", "ddMMMyy", 9),
    "mmddyy": ("MM/dd/yyyy", "MM/dd/yy", 10),
    "ddmmyy": ("dd/MM/yyyy", "dd/MM/yy", 10),
    "yymmdd": ("yyyy-MM-dd", "yy-MM-dd", 10),
    "monyy": ("MMMyyyy", "MMMyy", 7),
}


def put_col(c: Column | str, fmt: str) -> Column:
    """Spark implementation of ``put(column, fmt.)``."""
    c = F.col(c) if isinstance(c, str) else c
    name, w, d = _split(fmt)
    if name in _SPARK_DATE:
        long, short, width = _SPARK_DATE[name]
        out = F.date_format(c, long if (w or width) >= width else short)
        return F.upper(out) if name in ("date", "monyy") else out
    if name == "worddate":
        return F.concat_ws(
            " ",
            F.date_format(c, "MMMM"),
            F.concat(F.dayofmonth(c).cast("string"), F.lit(",")),
            F.year(c).cast("string"),
        )
    if name == "weekdate":
        return F.concat(F.date_format(c, "EEEE"), F.lit(", "), put_col(c, "worddate."))
    if name == "downame":
        return F.date_format(c, "EEEE")
    if name == "dollar":
        return F.when(
            c.isNotNull(),
            F.concat(F.when(c < 0, F.lit("-")).otherwise(F.lit("")), F.lit("$"), F.format_number(F.abs(c), d or 0)),
        )
    if name == "comma":
        return F.format_number(c, d or 0)
    if name == "z":
        return F.lpad(F.format_string(f"%.{d or 0}f", c), w, "0")
    if name == "ssn":
        s = F.lpad(c.cast("long").cast("string"), 9, "0")
        return F.concat_ws("-", F.substring(s, 1, 3), F.substring(s, 4, 2), F.substring(s, 6, 4))
    if name in ("", "best"):
        if d is not None or (name == "" and w is not None):
            return F.format_string(f"%.{d or 0}f", c)
        return F.regexp_replace(c.cast("string"), r"\.0$", "")
    raise ValueError(f"format {fmt!r} not implemented for Spark")
