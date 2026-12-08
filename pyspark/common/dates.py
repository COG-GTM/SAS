"""SAS date functions as Spark column expressions (SAS dates map to ``DateType``)."""

from __future__ import annotations

import datetime as dt
import calendar

from pyspark.sql import Column
from pyspark.sql import functions as F
from pyspark.sql import types as T

SAS_EPOCH = dt.date(1960, 1, 1)


def _c(c) -> Column:
    return F.col(c) if isinstance(c, str) else c


def sas_date(n: float | int) -> dt.date:
    """SAS date value (days since 01JAN1960) -> ``date``."""
    return SAS_EPOCH + dt.timedelta(days=int(n))


def sas_number(c) -> Column:
    """``DateType`` column -> SAS date value (days since 01JAN1960)."""
    return F.datediff(_c(c), F.lit(SAS_EPOCH)).cast("double")


def mdy(month, day, year) -> Column:
    """MDY(); an invalid date gives a missing value, as in SAS."""
    m, d, y = (_c(x) if not isinstance(x, (int, float)) else F.lit(x) for x in (month, day, year))
    valid = m.between(1, 12) & (d >= 1) & y.isNotNull()
    built = F.make_date(y.cast("int"), m.cast("int"), F.lit(1))
    ok = valid & (d <= F.dayofmonth(F.last_day(built)))
    return F.when(ok, F.make_date(y.cast("int"), m.cast("int"), d.cast("int")))


def intck(interval: str, start, end, method: str = "discrete") -> Column:
    """INTCK(): number of interval boundaries crossed between two dates."""
    s, e = _c(start), _c(end)
    interval = interval.lower()
    if method.lower().startswith("c"):
        if interval == "year":
            full = F.year(e) - F.year(s)
            before = (F.month(e) < F.month(s)) | ((F.month(e) == F.month(s)) & (F.dayofmonth(e) < F.dayofmonth(s)))
            return (full - F.when(before, 1).otherwise(0)).cast("double")
        if interval == "month":
            full = (F.year(e) * 12 + F.month(e)) - (F.year(s) * 12 + F.month(s))
            return (full - F.when(F.dayofmonth(e) < F.dayofmonth(s), 1).otherwise(0)).cast("double")
        raise ValueError(f"continuous {interval} not implemented")
    if interval == "year":
        out = F.year(e) - F.year(s)
    elif interval in ("qtr", "quarter"):
        out = (F.year(e) * 4 + F.quarter(e)) - (F.year(s) * 4 + F.quarter(s))
    elif interval == "month":
        out = (F.year(e) * 12 + F.month(e)) - (F.year(s) * 12 + F.month(s))
    elif interval == "week":
        out = F.floor((F.datediff(e, F.lit(SAS_EPOCH)) + 5) / 7) - F.floor((F.datediff(s, F.lit(SAS_EPOCH)) + 5) / 7)
    elif interval == "day":
        out = F.datediff(e, s)
    else:
        raise ValueError(f"interval {interval!r} not implemented")
    return out.cast("double")


def intnx(interval: str, start, n, alignment: str = "beginning") -> Column:
    """INTNX(): advance a date by ``n`` intervals with B/M/E/S alignment."""
    s = _c(start)
    n = F.lit(n) if isinstance(n, (int, float)) else _c(n)
    a = alignment.lower()[0]
    interval = interval.lower()
    if interval == "day":
        return F.date_add(s, n.cast("int"))
    if interval == "week":
        begin = F.date_add(F.date_sub(s, F.dayofweek(s) - 1), (n * 7).cast("int"))
        return {
            "b": begin,
            "e": F.date_add(begin, 6),
            "m": F.date_add(begin, 3),
            "s": F.date_add(s, (n * 7).cast("int")),
        }[a]
    months = {"month": 1, "qtr": 3, "quarter": 3, "year": 12}[interval]
    moved = F.add_months(s, (n * months).cast("int"))
    if a == "s":
        return moved
    unit = {1: "month", 3: "quarter", 12: "year"}[months]
    begin = F.trunc(moved, unit)
    end = F.date_sub(F.add_months(begin, months), 1)
    if a == "b":
        return begin
    if a == "e":
        return end
    return F.date_add(begin, (F.datediff(end, begin) / 2).cast("int"))


def yrdif_py(start: dt.date | None, end: dt.date | None, basis: str = "AGE") -> float | None:
    """YRDIF() for the ACT/ACT ('Actual') and AGE bases."""
    if start is None or end is None:
        return None
    basis = basis.upper()
    if basis in ("ACT/ACT", "ACTUAL"):
        if start.year == end.year:
            return (end - start).days / (366 if calendar.isleap(start.year) else 365)
        first = (dt.date(start.year + 1, 1, 1) - start).days / (366 if calendar.isleap(start.year) else 365)
        last = (end - dt.date(end.year, 1, 1)).days / (366 if calendar.isleap(end.year) else 365)
        return first + (end.year - start.year - 1) + last
    if basis == "AGE":
        sign = 1
        if end < start:
            start, end, sign = end, start, -1
        years = end.year - start.year
        if (end.month, end.day) < (start.month, start.day):
            years -= 1
        anniv = _add_years(start, years)
        nxt = _add_years(start, years + 1)
        return sign * (years + (end - anniv).days / (nxt - anniv).days)
    if basis == "30/360":
        d1, d2 = min(start.day, 30), min(end.day, 30)
        return ((end.year - start.year) * 360 + (end.month - start.month) * 30 + (d2 - d1)) / 360
    if basis == "ACT/365":
        return (end - start).days / 365
    if basis == "ACT/360":
        return (end - start).days / 360
    raise ValueError(basis)


def _add_years(d: dt.date, years: int) -> dt.date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


_yrdif_udfs: dict[str, object] = {}


def yrdif(start, end, basis: str = "AGE") -> Column:
    if basis not in _yrdif_udfs:
        _yrdif_udfs[basis] = F.udf(lambda a, b, _b=basis: yrdif_py(a, b, _b), T.DoubleType())
    return _yrdif_udfs[basis](_c(start), _c(end))


def weekday(c) -> Column:
    """WEEKDAY(): 1 = Sunday ... 7 = Saturday (same convention as Spark)."""
    return F.dayofweek(_c(c)).cast("double")


def date_literal(text: str) -> dt.date:
    """``'01jan2017'd`` -> ``date(2017, 1, 1)``."""
    return dt.datetime.strptime(text, "%d%b%Y").date()
