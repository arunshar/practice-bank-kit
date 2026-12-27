"""Clickstream data investigation: reference solution (standard library only).

The file follows the order of the interview round:
warm-up sort, unpack, read, daily CTR, far days, chart, other columns, cleaning.
"""

from __future__ import annotations

import json
import lzma
import math
import re
import statistics
import tarfile
import zlib
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from gzip import BadGzipFile
from html import escape
from pathlib import Path
from typing import Any

_DISTINCT_CAP = 1000  # ColumnDay.distinct stops counting here
METRICS = ("missing_rate", "mean", "other_rate", "distinct")

_ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- warm-up

def _topic_key(name: str) -> tuple[str, int, str]:
    prefix, underscore, digits = name.rpartition("_")
    if not underscore or not prefix.isalpha() or not digits:
        raise ValueError(f"not a letters_number name: {name!r}")
    if not _ASCII_DIGITS.issuperset(digits):
        raise ValueError(f"not a letters_number name: {name!r}")
    # (length, text) without leading zeros orders exactly like int(digits),
    # and it also works past Python's 4300-digit limit for int().
    stripped = digits.lstrip("0")
    return prefix, len(stripped), stripped


def sort_topics(names: Iterable[str]) -> list[str]:
    """Return a new list ordered by letter prefix, then by numeric suffix.

    Names that compare equal, such as a_2 and a_02, keep their input order.
    Raise ValueError for a name that is not letters, one underscore, digits.
    """
    return sorted(names, key=_topic_key)


# ---------------------------------------------------------------- unpack

def extract_jsonl(tar_path: str | Path, dest: str | Path) -> list[Path]:
    """Unpack the .jsonl files of the archive into dest and return their paths, sorted.

    Raise ValueError when the archive is damaged or cut short, when it holds
    no .jsonl file, or when a .jsonl member would land outside dest.
    """
    root = Path(dest)
    root.mkdir(parents=True, exist_ok=True)
    found: list[Path] = []
    try:
        with tarfile.open(tar_path) as archive:
            for member in archive:
                if member.isfile() and member.name.endswith(".jsonl"):
                    archive.extract(member, root, filter="data")
                    found.append(root / member.name.lstrip("/"))
            # tarfile stops quietly when a download was cut between two members,
            # so look for the block of zeros that ends every complete archive.
            archive.fileobj.seek(archive.offset)
            if archive.fileobj.read(tarfile.BLOCKSIZE) != tarfile.NUL * tarfile.BLOCKSIZE:
                raise tarfile.ReadError("the end marker is missing")
            while archive.fileobj.read(1 << 20):
                pass  # a compressed file checks its checksum only at the very end
    except (tarfile.TarError, EOFError, zlib.error, lzma.LZMAError, BadGzipFile) as error:
        raise ValueError(f"cannot unpack the archive: {error}") from error
    if not found:
        raise ValueError("the archive holds no .jsonl file")
    return sorted(set(found))


# ---------------------------------------------------------------- read

@dataclass
class LoadReport:
    """Counts of the non-blank lines that a read has seen so far."""

    parsed: int = 0
    recovered: int = 0
    rejected: int = 0


_SCALAR = r'(-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?|"(?:[^"\\]|\\.)*"|true|false|null)'


def read_events(
    lines: Iterable[str | bytes],
    drop_columns: Collection[str] = (),
    recover_columns: Sequence[str] = (),
    report: LoadReport | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield one dict for each usable line, in input order, without drop_columns.

    A line that is not a valid JSON object yields only recover_columns, when
    all of them can be read from it. Otherwise the line is rejected.
    Blank lines are ignored. The counts go into report.
    """
    counts = report if report is not None else LoadReport()
    dropped = set(drop_columns)
    for raw in lines:
        # A bad byte must not stop a long read, so it becomes U+FFFD.
        line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except (ValueError, RecursionError):
            saved = recover_fields(line, recover_columns) if recover_columns else None
            if saved is None:
                counts.rejected += 1
            else:
                counts.recovered += 1
                yield saved
            continue
        if not isinstance(value, dict):
            counts.rejected += 1
            continue
        counts.parsed += 1
        yield {k: v for k, v in value.items() if k not in dropped}


def recover_fields(line: str, columns: Sequence[str]) -> dict[str, Any] | None:
    """Return the named scalar values from a line that is not valid JSON.

    Return None unless every named column appears exactly once with a complete
    scalar value (number, string, true, false or null) followed by , or }.
    """
    record: dict[str, Any] = {}
    for column in columns:
        key = re.escape(json.dumps(column)) + r"\s*:\s*"
        starts = list(re.finditer(key, line))
        if len(starts) != 1:
            return None
        value = re.compile(_SCALAR + r"\s*(?=[,}])").match(line, starts[0].end())
        if value is None:
            return None
        try:
            record[column] = json.loads(value[1])
        except ValueError:
            return None
    return record


# ---------------------------------------------------------------- daily CTR

def utc_day(timestamp: Any) -> str:
    """Return the UTC calendar day of a timestamp as YYYY-MM-DD.

    A number is Unix time in seconds. A string is ISO 8601 text, and text
    without an offset is UTC. Raise ValueError for anything else, which
    includes Unix time that is stored as text.
    """
    try:
        if isinstance(timestamp, str):
            # fromisoformat reads some 13-digit millisecond texts as a day in 1791.
            if timestamp.isdecimal() and len(timestamp) != 8:
                raise ValueError("digits only")
            moment = datetime.fromisoformat(timestamp)
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            moment = moment.astimezone(timezone.utc)
        elif isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool):
            moment = datetime.fromtimestamp(timestamp, timezone.utc)
        else:
            raise ValueError("unsupported type")
    except (ValueError, OverflowError, OSError) as error:
        raise ValueError(f"not a timestamp: {timestamp!r}") from error
    return moment.date().isoformat()


@dataclass
class DayCtr:
    """Click counts of one day. events counts only rows whose event value is 0 or 1."""

    day: str
    events: int = 0
    clicks: int = 0
    invalid: int = 0  # rows whose event value is missing or is not 0 or 1

    @property
    def ctr(self) -> float | None:
        """Return clicks divided by events, or None when events is 0."""
        return self.clicks / self.events if self.events else None


@dataclass
class DailyReport:
    """Days in calendar order, plus the number of rows without a usable timestamp."""

    days: list[DayCtr] = field(default_factory=list)
    undated: int = 0


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def daily_ctr(
    records: Iterable[Mapping[str, Any]],
    time_column: str = "timestamp",
    event_column: str = "event_type",
) -> DailyReport:
    """Return the click counts of each UTC day that has at least one row."""
    by_day: dict[str, DayCtr] = {}
    undated = 0
    for record in records:
        try:
            day = utc_day(record.get(time_column))
        except ValueError:
            undated += 1
            continue
        entry = by_day.setdefault(day, DayCtr(day))
        value = record.get(event_column)
        if _is_number(value) and value in (0, 1):
            entry.events += 1
            entry.clicks += int(value)
        else:
            entry.invalid += 1
    return DailyReport([by_day[day] for day in sorted(by_day)], undated)


def missing_days(days: Iterable[str]) -> list[str]:
    """Return the calendar days absent between the first and the last given day."""
    present = {date.fromisoformat(day) for day in days}
    if not present:
        return []
    first, last = min(present), max(present)
    # The last day is present by definition, so the range may stop before it.
    span = (first + timedelta(days=i) for i in range((last - first).days))
    return [day.isoformat() for day in span if day not in present]


# ---------------------------------------------------------------- far days

def flag_days(
    values: Mapping[str, float],
    direction: str = "both",
    threshold: float = 3.5,
    min_change: float = 0.2,
) -> list[str]:
    """Return, in sorted order, the days whose value is far from the others.

    Let m be the median of the values and s the median of the distances |v - m|.
    A day is far when its distance is above zero, is strictly greater than
    threshold * 1.4826 * s, and is at least min_change * |m|. Values that differ
    only by float rounding count as equal in these two comparisons.
    direction "low" keeps only values below m, "high" only values above m,
    and "both" keeps the two kinds. Fewer than 3 days give an empty list.
    Raise ValueError for another direction, a negative setting or a
    value that is not finite.
    """
    if direction not in ("low", "high", "both"):
        raise ValueError(f"unknown direction: {direction!r}")
    if not (threshold >= 0 and min_change >= 0):
        raise ValueError("threshold and min_change must be at least 0")
    if not all(math.isfinite(v) for v in values.values()):
        raise ValueError("every value must be finite")
    if len(values) < 3:
        return []
    middle = statistics.median(values.values())
    spread = 1.4826 * statistics.median(abs(v - middle) for v in values.values())
    far = []
    for day, value in values.items():
        gap = abs(value - middle)
        wanted = direction == "both" or (value < middle) == (direction == "low")
        limit, change = threshold * spread, min_change * abs(middle)
        beyond = gap > limit and not math.isclose(gap, limit)
        if wanted and beyond and (gap >= change or math.isclose(gap, change)):
            far.append(day)
    return sorted(far)


def low_ctr_days(
    days: Iterable[DayCtr],
    min_events: int = 1,
    threshold: float = 3.5,
    min_change: float = 0.2,
) -> list[str]:
    """Return the days whose CTR is far below the others, by the flag_days rule.

    Days with fewer than min_events events take no part in the comparison.
    Raise ValueError when min_events is below 1.
    """
    if min_events < 1:
        raise ValueError("min_events must be at least 1")
    ctrs = {d.day: d.clicks / d.events for d in days if d.events >= min_events}
    return flag_days(ctrs, "low", threshold, min_change)


# ---------------------------------------------------------------- chart

def line_chart_svg(
    values: Mapping[str, float],
    title: str,
    flagged: Collection[str] = (),
    width: int = 800,
    height: int = 300,
) -> str:
    """Return an SVG line chart with one <circle> for each day, in sorted day order.

    The value axis includes zero. Each circle holds a <title> "day: value".
    The class of a circle is "bad" for a flagged day and "ok" otherwise.
    Raise ValueError when values is empty or holds a value that is not finite.
    """
    if not values:
        raise ValueError("nothing to draw")
    if not all(math.isfinite(v) for v in values.values()):
        raise ValueError("every value must be finite")
    days = sorted(values)
    pad = 50
    low, high = min(0.0, *values.values()), max(0.0, *values.values())
    span = (high - low) or 1.0
    step = (width - 2 * pad) / max(1, len(days) - 1)

    def x(i: int) -> float:
        return round(pad + i * step, 2)

    def y(v: float) -> float:  # SVG y grows downward
        return round(height - pad - (v - low) / span * (height - 2 * pad), 2)

    line = " ".join(f"{x(i)},{y(values[d])}" for i, d in enumerate(days))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        f'<text x="{pad}" y="20">{escape(title)}</text>',
        f'<text x="2" y="{y(high)}" font-size="10">{high:.4g}</text>',
        f'<text x="2" y="{y(low)}" font-size="10">{low:.4g}</text>',
        f'<text x="{pad}" y="{height - 10}" font-size="10">{escape(days[0])}</text>',
        f'<text x="{width - pad}" y="{height - 10}" font-size="10" '
        f'text-anchor="end">{escape(days[-1])}</text>',
        f'<polyline points="{line}" fill="none" stroke="steelblue"/>',
    ]
    marked = set(flagged)
    for i, day in enumerate(days):
        kind, color, radius = ("bad", "crimson", 6) if day in marked else ("ok", "steelblue", 3)
        parts.append(
            f'<circle class="{kind}" cx="{x(i)}" cy="{y(values[day])}" r="{radius}" '
            f'fill="{color}"><title>{escape(day)}: {values[day]:.6g}</title></circle>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------- other columns

@dataclass
class ColumnDay:
    """Summary of one column on one day."""

    rows: int            # all rows of the day
    present: int         # rows where the column exists and is not null
    numbers: int         # present values that are finite numbers (true/false are not)
    mean: float | None   # mean of those numbers, or None when there are none
    distinct: int        # number of different present values, at most _DISTINCT_CAP

    @property
    def missing_rate(self) -> float:
        """Return the share of the day's rows where the column is absent or null."""
        return 1 - self.present / self.rows

    @property
    def other_rate(self) -> float | None:
        """Return the share of present values that are not finite numbers, or None."""
        return 1 - self.numbers / self.present if self.present else None


@dataclass
class _Tally:
    present: int = 0
    numbers: int = 0
    total: float = 0.0
    seen: set[str] = field(default_factory=set)

    def add(self, value: Any) -> None:
        self.present += 1
        if len(self.seen) < _DISTINCT_CAP:
            self.seen.add(json.dumps(value, sort_keys=True))
        if _is_number(value):
            try:
                number = float(value)
            except OverflowError:  # an integer too large for a float
                return
            if math.isfinite(number):
                self.numbers += 1
                self.total += number


def profile_columns(
    records: Iterable[Mapping[str, Any]], time_column: str = "timestamp"
) -> dict[str, dict[str, ColumnDay]]:
    """Return column -> day -> ColumnDay for every column except time_column.

    Every column has an entry for every day that has a row, even when the
    column is absent on that day. Rows without a usable timestamp are ignored.
    Columns and days come in sorted order.
    """
    rows: dict[str, int] = {}
    tallies: dict[str, dict[str, _Tally]] = {}
    for record in records:
        try:
            day = utc_day(record.get(time_column))
        except ValueError:
            continue
        rows[day] = rows.get(day, 0) + 1
        for column, value in record.items():
            if column == time_column:
                continue
            per_day = tallies.setdefault(column, {})
            if value is not None:
                per_day.setdefault(day, _Tally()).add(value)

    profile: dict[str, dict[str, ColumnDay]] = {}
    for column in sorted(tallies):
        profile[column] = {}
        for day in sorted(rows):
            t = tallies[column].get(day, _Tally())
            mean = t.total / t.numbers if t.numbers else None
            profile[column][day] = ColumnDay(rows[day], t.present, t.numbers, mean, len(t.seen))
    return profile


def suspicious_columns(
    profile: Mapping[str, Mapping[str, ColumnDay]],
    threshold: float = 3.5,
    min_change: float = 0.2,
) -> list[tuple[str, str, str]]:
    """Return (column, metric, day) for each far value, by the flag_days rule.

    The metrics are the names in METRICS, checked in both directions. A day
    whose metric is None is skipped. The order is by column, then by position
    in METRICS, then by day.
    """
    found = []
    for column in sorted(profile):
        for metric in METRICS:
            series = {
                day: value
                for day, summary in profile[column].items()
                if (value := getattr(summary, metric)) is not None
            }
            for day in flag_days(series, "both", threshold, min_change):
                found.append((column, metric, day))
    return found


# ---------------------------------------------------------------- cleaning

def without_days(
    records: Iterable[Mapping[str, Any]],
    bad_days: Collection[str],
    time_column: str = "timestamp",
) -> Iterator[Mapping[str, Any]]:
    """Yield the records whose UTC day is known and is not in bad_days, in input order."""
    excluded = set(bad_days)
    for record in records:
        try:
            day = utc_day(record.get(time_column))
        except ValueError:
            continue
        if day not in excluded:
            yield record
