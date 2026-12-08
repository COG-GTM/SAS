"""Emulation of the SAS ``INPUT`` statement for raw text files and DATALINES.

The book's programs read raw data with every INPUT style SAS offers.  Rather than
hand-writing a parser per program, the original INPUT specification is passed as a
string and interpreted here, e.g.::

    datalines(spark, "Subj $ 1-3 Gender $ 4 Age 5-6", text)
    infile(spark, r"C:\\books\\learning\\bank.txt",
           "@1 Subj $3. @4 DOB mmddyy10. @14 Gender $1. @15 Balance 7.")

Supported:

* list input (``x y $``), with ``DLM=``/``DSD`` handling of delimiters and quotes
* column input (``Name $ 4-12``)
* formatted input (``@4 DOB mmddyy10.``) with ``@n``, ``+n``, ``#n`` and ``/`` pointers
* modified list input (``Name : $15.``, ``Name & $15.``)
* variable lists and grouped informats (``(Q1-Q5)($1. +1)``)
* trailing ``@@`` (several observations per line)
* the FLOWOVER (default), MISSOVER, TRUNCOVER and PAD INFILE options
* user-defined informats (``informats={"convert": callable}``)

Character values are stripped of trailing blanks and an all-blank value becomes
``None`` (SAS's blank missing value).  Numeric values are doubles, dates read with a
date informat become Python ``datetime.date`` (Spark ``DateType``).
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import types as T

from .paths import data_file

MONTHS = {
    m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)
}
DATE_INFORMATS = {"mmddyy", "ddmmyy", "yymmdd", "date", "anydtdte"}
_INFORMAT_RE = re.compile(r"^(\$?)([A-Za-z_][A-Za-z_0-9]*?)?(\d*)\.(\d*)$")
_VARLIST_RE = re.compile(r"^([A-Za-z_]\w*?)(\d+)-([A-Za-z_]\w*?)(\d+)$")
_IDENT_RE = re.compile(r"^[A-Za-z_]\w*$")
_COLUMNS_RE = re.compile(r"^(\d+)(?:-(\d+))?$")


def two_digit_year(year: int, yearcutoff: int = 1920) -> int:
    century = yearcutoff // 100 * 100
    year += century
    return year + 100 if year < yearcutoff else year


def parse_date(text: str, kind: str, yearcutoff: int = 1920) -> dt.date | None:
    """Parse a date the way the MMDDYY, DDMMYY, YYMMDD and DATE informats do."""
    text = text.strip()
    if not text or text == ".":
        return None
    try:
        if kind == "date" or (kind == "anydtdte" and re.search("[A-Za-z]", text)):
            m = re.fullmatch(r"(\d{1,2})[-/ ]?([A-Za-z]{3})[-/ ]?(\d{2}|\d{4})", text)
            if not m:
                return None
            day, mon, year = int(m.group(1)), MONTHS[m.group(2).lower()], int(m.group(3))
        else:
            parts = re.split(r"[-/. ]+", text)
            if len(parts) != 3:
                digits = re.sub(r"\D", "", text)
                if len(digits) not in (6, 8):
                    return None
                if kind == "yymmdd":
                    split = 2 if len(digits) == 6 else 4
                    parts = [digits[:split], digits[split : split + 2], digits[split + 2 :]]
                else:
                    parts = [digits[:2], digits[2:4], digits[4:]]
            if kind == "yymmdd":
                ystr, a, b = parts
                mon, day = int(a), int(b)
            else:
                a, b, ystr = parts
                mon, day = (int(b), int(a)) if kind == "ddmmyy" else (int(a), int(b))
            year = int(ystr)
            if len(ystr) <= 2:
                year = two_digit_year(year, yearcutoff)
        if len(str(year)) <= 2:
            year = two_digit_year(year, yearcutoff)
        return dt.date(year, mon, day)
    except (ValueError, KeyError):
        return None


def parse_number(text: str, decimals: int | None = None, comma: bool = False) -> float | None:
    """Standard numeric (``w.d``) and COMMA/DOLLAR informats."""
    text = text.strip()
    if comma:
        negative = text.startswith("(") and text.endswith(")")
        text = re.sub(r"[$,%()\s]", "", text)
        if negative:
            text = "-" + text
    if text in ("", "."):
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if decimals and "." not in text and "e" not in text.lower():
        value /= 10**decimals
    return value


@dataclass
class Informat:
    name: str
    width: int | None = None
    decimals: int | None = None
    char: bool = False
    custom: Callable[[str], object] | None = None

    @classmethod
    def parse(cls, token: str, custom: dict[str, Callable] | None = None) -> "Informat":
        m = _INFORMAT_RE.match(token)
        if not m:
            raise ValueError(f"not an informat: {token!r}")
        dollar, name, width, dec = m.groups()
        name = (name or "").lower()
        fn = None
        if custom and name and (dollar + name) in custom:
            fn = custom[dollar + name]
        elif custom and name and name in custom:
            fn = custom[name]
        elif name not in {"", "char", "comma", "dollar", "best", "percent"} | DATE_INFORMATS:
            raise ValueError(f"unknown informat {token!r}; pass it in informats=")
        return cls(name, int(width) if width else None, int(dec) if dec else None, bool(dollar), fn)

    @property
    def is_date(self) -> bool:
        return self.custom is None and self.name in DATE_INFORMATS

    def read(self, text: str, yearcutoff: int = 1920):
        if self.custom is not None:
            return self.custom(text)
        if self.char:
            text = text.rstrip() if self.name == "char" else text.strip()
            return text or None
        if self.is_date:
            return parse_date(text, self.name, yearcutoff)
        return parse_number(text, self.decimals, comma=self.name in ("comma", "dollar", "percent"))


@dataclass
class Field:
    name: str
    char: bool
    style: str  # "list", "column" or "formatted"
    informat: Informat | None = None
    modifier: str | None = None  # ":" or "&"
    start: int | None = None
    end: int | None = None


@dataclass
class Pointer:
    kind: str  # "@", "+", "#", "/"
    value: int = 0


def expand_varlist(token: str) -> list[str]:
    """``Ques1-Ques5`` -> ``[Ques1, ..., Ques5]`` (SAS numbered range list)."""
    m = _VARLIST_RE.match(token)
    if not m or m.group(1).lower() != m.group(3).lower():
        return [token]
    lo, hi = int(m.group(2)), int(m.group(4))
    width = len(m.group(2)) if m.group(2).startswith("0") else 0
    return [f"{m.group(1)}{str(i).zfill(width)}" for i in range(lo, hi + 1)]


def _tokenize(spec: str) -> list[str]:
    raw = re.findall(r"\(|\)|'[^']*'|\"[^\"]*\"|[^\s()]+", spec)
    tokens: list[str] = []
    for tok in raw:
        if len(tok) > 1 and tok[0] in ":&" and tok not in ("@@",):
            tokens.extend([tok[0], tok[1:]])
        elif len(tok) > 1 and tok[0] == "$" and not _INFORMAT_RE.match(tok):
            tokens.extend(["$", tok[1:]])
        else:
            tokens.append(tok)
    merged: list[str] = []
    i = 0
    while i < len(tokens):
        if tokens[i] in ("+", "#") and i + 1 < len(tokens) and tokens[i + 1].isdigit():
            merged.append(tokens[i] + tokens[i + 1])
            i += 2
        elif (
            i + 2 < len(tokens)
            and tokens[i + 1] == "-"
            and _IDENT_RE.match(tokens[i])
            and _IDENT_RE.match(tokens[i + 2])
        ):
            merged.append(f"{tokens[i]}-{tokens[i + 2]}")
            i += 3
        else:
            merged.append(tokens[i])
            i += 1
    return merged


def _is_pointer(tok: str) -> bool:
    return tok == "/" or bool(re.fullmatch(r"[@+#]\d+", tok))


def _pointer(tok: str) -> Pointer:
    return Pointer("/") if tok == "/" else Pointer(tok[0], int(tok[1:]))


def parse_spec(spec: str, informats: dict | None = None, char_vars: set[str] | None = None):
    """Translate an INPUT specification into a list of Field/Pointer items."""
    char_vars = {v.lower() for v in (char_vars or ())}
    tokens = _tokenize(spec)
    items: list[Field | Pointer] = []
    hold = None
    i = 0

    def is_informat(tok: str) -> bool:
        return "." in tok and bool(_INFORMAT_RE.match(tok)) and tok != "."

    while i < len(tokens):
        tok = tokens[i]
        if tok in ("@", "@@"):
            hold = tok
            i += 1
            continue
        if _is_pointer(tok):
            items.append(_pointer(tok))
            i += 1
            continue
        if tok == "(":
            close = tokens.index(")", i)
            names = [n for t in tokens[i + 1 : close] for n in expand_varlist(t)]
            if close + 1 < len(tokens) and tokens[close + 1] == "(":
                end = tokens.index(")", close + 1)
                fmt_list = tokens[close + 2 : end]
                i = end + 1
            else:
                fmt_list, i = [], close + 1
            j = 0
            for name in names:
                modifier = None
                while fmt_list:
                    f = fmt_list[j % len(fmt_list)]
                    j += 1
                    if _is_pointer(f):
                        items.append(_pointer(f))
                    elif f in (":", "&"):
                        modifier = f
                    else:
                        inf = Informat.parse(f, informats)
                        style = "list" if modifier else "formatted"
                        items.append(Field(name, inf.char, style, inf, modifier))
                        break
                else:
                    items.append(Field(name, name.lower() in char_vars, "list"))
            continue
        names = expand_varlist(tok)
        i += 1
        char = False
        modifier = None
        if i < len(tokens) and tokens[i] == "$":
            char = True
            i += 1
        if i < len(tokens) and tokens[i] in (":", "&"):
            modifier = tokens[i]
            i += 1
        if i < len(tokens) and tokens[i] == "$":
            char = True
            i += 1
        nxt = tokens[i] if i < len(tokens) else None
        if nxt is not None and _COLUMNS_RE.match(nxt) and modifier is None:
            m = _COLUMNS_RE.match(nxt)
            start = int(m.group(1))
            end = int(m.group(2) or start)
            i += 1
            dec = None
            if i < len(tokens) and re.fullmatch(r"\.\d+", tokens[i]):
                dec = int(tokens[i][1:])
                i += 1
            inf = Informat("$" if char else "", end - start + 1, dec, char)
            items.append(Field(names[0], char, "column", inf, None, start, end))
            continue
        if nxt is not None and is_informat(nxt):
            inf = Informat.parse(("$" + nxt) if char and not nxt.startswith("$") else nxt, informats)
            i += 1
            for name in names:
                items.append(Field(name, inf.char, "list" if modifier else "formatted", inf, modifier))
            continue
        for name in names:
            is_char = char or name.lower() in char_vars
            items.append(Field(name, is_char, "list", None, modifier))
    return items, hold


class _Exhausted(Exception):
    """Raised when FLOWOVER runs past the last line (SAS stops the DATA step)."""


class _Cursor:
    def __init__(self, lines, delims, dsd, mode):
        self.lines, self.delims, self.dsd, self.mode = lines, delims, dsd, mode
        self.line = 0
        self.col = 0
        self.missing_rest = False

    @property
    def text(self) -> str:
        if self.line >= len(self.lines):
            raise _Exhausted
        return self.lines[self.line]

    def next_line(self):
        self.line += 1
        self.col = 0
        if self.line >= len(self.lines):
            raise _Exhausted

    def at_end(self) -> bool:
        text = self.text
        if self.dsd:
            return self.col > len(text)
        col = self.col
        while col < len(text) and text[col] in self.delims:
            col += 1
        return col >= len(text)

    def list_token(self, ampersand: bool) -> str | None:
        while self.at_end():
            if self.mode != "flowover":
                self.missing_rest = True
                return None
            self.next_line()
        text = self.text
        if self.dsd:
            quote = self.col if " " in self.delims else len(text) - len(text[self.col :].lstrip(" "))
            if quote < len(text) and text[quote] == '"':
                self.col = quote
                end = text.find('"', self.col + 1)
                end = len(text) if end < 0 else end
                value = text[self.col + 1 : end]
                self.col = end + 1
                while self.col < len(text) and text[self.col] not in self.delims:
                    self.col += 1
            else:
                end = self.col
                while end < len(text) and text[end] not in self.delims:
                    end += 1
                value = text[self.col : end]
                self.col = end
            self.col += 1
            return value
        while text[self.col] in self.delims:
            self.col += 1
        start = self.col
        if ampersand:
            m = re.compile(f"[{re.escape(''.join(self.delims))}]{{2}}|$").search(text, start)
            end = m.start()
        else:
            end = start
            while end < len(text) and text[end] not in self.delims:
                end += 1
        self.col = end + 1
        return text[start:end]

    def fixed(self, start: int, width: int) -> str | None:
        text = self.text
        if start >= len(text) and text.strip() and self.mode == "flowover" and width:
            self.next_line()
            text = self.text
        if start + width > len(text):
            if self.mode == "missover" and start < len(text):
                return None
            if start >= len(text):
                return None
        return text[start : start + width]


def read_records(
    lines: list[str],
    spec: str,
    *,
    dlm: str | None = None,
    dsd: bool = False,
    missover: bool = False,
    truncover: bool = False,
    pad: bool = False,
    firstobs: int = 1,
    obs: int | None = None,
    lengths: dict[str, int] | None = None,
    informats: dict[str, Callable] | None = None,
    yearcutoff: int = 1920,
    char_vars: set[str] | None = None,
) -> tuple[list[dict], list[Field]]:
    """Run an INPUT statement over a list of lines; returns (rows, fields)."""
    lengths = {k.lower(): v for k, v in (lengths or {}).items()}
    char_vars = set(char_vars or ()) | set(lengths)
    items, hold = parse_spec(spec, informats, char_vars)
    fields = [it for it in items if isinstance(it, Field)]
    lines = [ln.rstrip("\r\n") for ln in lines][firstobs - 1 : obs]
    delims = (dlm if dlm is not None else ("," if dsd else " ")) + ("\t" if dlm is None else "")
    mode = "truncover" if (truncover or pad) else "missover" if missover else "flowover"
    group = max([it.value for it in items if isinstance(it, Pointer) and it.kind == "#"] or [1])
    group = max(group, 1 + sum(1 for it in items if isinstance(it, Pointer) and it.kind == "/"))
    cur = _Cursor(lines, set(delims), dsd, mode)
    rows: list[dict] = []
    while cur.line < len(lines):
        if hold == "@@" and cur.at_end():
            cur.line += 1
            cur.col = 0
            if cur.line >= len(lines):
                break
            continue
        base = cur.line
        cur.missing_rest = False
        row: dict = {}
        try:
            for it in items:
                if isinstance(it, Pointer):
                    if it.kind == "#":
                        cur.line, cur.col = base + it.value - 1, 0
                    elif it.kind == "/":
                        cur.line, cur.col = cur.line + 1, 0
                    elif it.kind == "@":
                        cur.col = it.value - 1
                    else:
                        cur.col += it.value
                    continue
                if cur.missing_rest and it.style == "list":
                    row[it.name] = None
                    continue
                if it.style == "list":
                    raw = cur.list_token(it.modifier == "&")
                elif it.style == "column":
                    raw = cur.fixed(it.start - 1, it.end - it.start + 1)
                else:
                    raw = cur.fixed(cur.col, it.informat.width or 1)
                    cur.col += it.informat.width or 1
                row[it.name] = _convert(raw, it, lengths, yearcutoff)
        except _Exhausted:
            break
        rows.append(row)
        if hold != "@@":
            cur.line = max(cur.line + 1, base + group)
            cur.col = 0
    return rows, fields


def _convert(raw: str | None, field: Field, lengths: dict[str, int], yearcutoff: int):
    if raw is None:
        return None
    inf = field.informat
    if inf is not None and inf.custom is not None:
        return inf.custom(raw)
    if field.char:
        value = raw.strip() if (inf is None or inf.name != "char") else raw.rstrip()
        length = lengths.get(field.name.lower())
        if length is None:
            length = inf.width if inf is not None and inf.width else 8
        value = value[:length].rstrip()
        return None if value == "." and (inf is None or inf.name != "char") else value or None
    if inf is None:
        return parse_number(raw)
    return inf.read(raw, yearcutoff)


def _field_type(field: Field):
    inf = field.informat
    if inf is not None and inf.custom is not None:
        return T.StringType() if inf.char else T.DoubleType()
    if field.char:
        return T.StringType()
    if inf is not None and inf.is_date:
        return T.DateType()
    return T.DoubleType()


def records_to_df(
    spark: SparkSession,
    rows: list[dict],
    fields: list[Field],
    lengths: dict | None = None,
    types: dict | None = None,
    keep: list[str] | None = None,
) -> DataFrame:
    """Build a DataFrame with SAS PDV column order (LENGTH variables first)."""
    order: list[str] = []
    for name in list(lengths or {}) + [f.name for f in fields]:
        if name.lower() not in {o.lower() for o in order}:
            order.append(name)
    ftypes = {f.name.lower(): _field_type(f) for f in fields}
    for name in lengths or {}:
        ftypes.setdefault(name.lower(), T.StringType())
    for name, typ in (types or {}).items():
        ftypes[name.lower()] = typ
    if keep is not None:
        order = [o for o in order if o.lower() in {k.lower() for k in keep}]
    schema = T.StructType([T.StructField(n, ftypes[n.lower()], True) for n in order])
    lookup = [{k.lower(): v for k, v in r.items()} for r in rows]
    data = [tuple(_coerce(r.get(n.lower()), ftypes[n.lower()]) for n in order) for r in lookup]
    return spark.createDataFrame(data, schema)


def _coerce(value, typ):
    if value is None:
        return None
    if isinstance(typ, T.DoubleType):
        return float(value)
    if isinstance(typ, T.StringType):
        return str(value)
    return value


_OPTS = ("dlm", "dsd", "missover", "truncover", "pad", "firstobs", "obs", "informats", "yearcutoff", "char_vars")


def datalines(spark: SparkSession, spec: str, text: str, *, lengths=None, types=None, keep=None, **opts) -> DataFrame:
    """``INPUT spec; DATALINES; text ;`` -> DataFrame."""
    lines = text.split("\n")
    if lines and lines[0] == "":
        lines = lines[1:]
    if lines and lines[-1].strip() == "":
        lines = lines[:-1]
    rows, fields = read_records(lines, spec, lengths=lengths, **opts)
    return records_to_df(spark, rows, fields, lengths, types, keep)


def read_lines(path: str | Path) -> list[str]:
    return data_file(str(path)).read_text(encoding="latin-1").splitlines()


def infile(
    spark: SparkSession, path: str | Path, spec: str, *, lengths=None, types=None, keep=None, **opts
) -> DataFrame:
    """``INFILE 'path' opts; INPUT spec;`` -> DataFrame (path mapped to ``Data/``)."""
    rows, fields = read_records(read_lines(path), spec, lengths=lengths, **opts)
    return records_to_df(spark, rows, fields, lengths, types, keep)
