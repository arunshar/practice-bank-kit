"""m049: warn when one column of a metric stream breaches a threshold repeatedly.

Run it as a script:
    vmstat 1 | python3 solution.py --column 4 --threshold 100 --count 3
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import deque
from decimal import Decimal, InvalidOperation
from typing import Iterable, Iterator, Optional, Sequence, TextIO, Union

Number = Union[int, float, Decimal]

# Only ASCII digits, an optional sign, an optional fraction and an optional exponent.
# float() would also accept "nan", "inf", "1_000" and digits from other scripts.
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_POSITIVE_INT = re.compile(r"\+?[0-9]+")


def parse_number(text: str) -> Optional[Decimal]:
    """Return the exact value of a plain decimal number, or None when the text is not one."""
    if not _NUMBER.fullmatch(text):
        return None
    try:
        return Decimal(text)
    except InvalidOperation:  # the exponent is too large for Decimal to hold
        return None


def _check_positive(name: str, value: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as column 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer, got {value!r}")


def _check_settings(column: int, threshold: Number, count: int) -> None:
    _check_positive("column", column)
    _check_positive("count", count)
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float, Decimal)):
        raise ValueError(f"threshold must be a number, got {threshold!r}")
    if not Decimal(threshold).is_finite():
        raise ValueError("threshold must be finite")


def _breaches(lines: Iterable[str], column: int, threshold: Number) -> Iterator[tuple[int, bool]]:
    """Yield (line number, is above threshold) for every line with a usable reading."""
    # Splitting stops after the wanted column, so a long tail is never cut up.
    # str.split rejects a limit above sys.maxsize, hence the min().
    max_splits = min(column, sys.maxsize)
    for line_number, line in enumerate(lines, start=1):
        fields = line.split(maxsplit=max_splits)
        if len(fields) < column:
            continue
        value = parse_number(fields[column - 1])
        if value is not None:
            yield line_number, value > threshold


def find_alert_line(lines: Iterable[str], column: int, threshold: Number, count: int) -> Optional[int]:
    """Return the 1-based number of the line that holds breach number `count`, or None.

    Read nothing after that line, and do not keep earlier lines.
    """
    _check_settings(column, threshold, count)
    seen = 0
    for line_number, breached in _breaches(lines, column, threshold):
        if breached:
            seen += 1
            if seen == count:
                return line_number
    return None


def find_streak_alert_line(lines: Iterable[str], column: int, threshold: Number, count: int) -> Optional[int]:
    """Variant 3: Return the 1-based number of the line that completes `count` breaches in a row, or None."""
    _check_settings(column, threshold, count)
    streak = 0
    for line_number, breached in _breaches(lines, column, threshold):
        streak = streak + 1 if breached else 0
        if streak == count:
            return line_number
    return None


def find_recent_alert_line(
    lines: Iterable[str], column: int, threshold: Number, count: int, recent: int
) -> Optional[int]:
    """Variant 4: Return the 1-based number of the first line where at least `count` of the last `recent` readings are breaches, or None."""
    _check_settings(column, threshold, count)
    _check_positive("recent", recent)
    if recent < count:
        raise ValueError("recent must be at least count")
    # Store the reading numbers of the breaches only. At most `count` are ever held.
    breach_readings: deque[int] = deque()
    for reading, (line_number, breached) in enumerate(_breaches(lines, column, threshold)):
        if not breached:
            continue
        breach_readings.append(reading)
        # The last `recent` readings are reading - recent + 1 .. reading.
        while breach_readings[0] <= reading - recent:
            breach_readings.popleft()
        if len(breach_readings) == count:
            return line_number
    return None


def warning_text(column: int, threshold: Union[Number, str], count: int) -> str:
    """Return the warning message, without a line ending.

    A threshold given as text appears unchanged.
    """
    return f"WARNING: column {column} exceeded {threshold} at least {count} times"


def _read_settings(column_text: str, threshold_text: str, count_text: str) -> tuple[int, Decimal, int]:
    """Turn the three settings from text into values, or raise ValueError."""
    numbers = []
    for name, text in (("column", column_text), ("count", count_text)):
        if not _POSITIVE_INT.fullmatch(text) or int(text) < 1:
            raise ValueError(f"{name} must be a positive integer, got {text!r}")
        numbers.append(int(text))
    threshold = parse_number(threshold_text)
    if threshold is None:
        raise ValueError(f"threshold must be a finite number, got {threshold_text!r}")
    return numbers[0], threshold, numbers[1]


def main(
    argv: Optional[Sequence[str]] = None,
    stdin: Optional[TextIO] = None,
    stdout: Optional[TextIO] = None,
) -> int:
    """Return 0 after printing at most one warning, and exit with status 2 on bad settings."""
    if stdin is None:
        stdin = sys.stdin
        if hasattr(stdin, "reconfigure"):
            # One undecodable byte must not kill a monitor.
            stdin.reconfigure(errors="replace")
    stdout = sys.stdout if stdout is None else stdout

    parser = argparse.ArgumentParser(description="Warn when a column breaches a threshold repeatedly.")
    parser.add_argument("--column", "--col", help="1-based column number")
    parser.add_argument("--threshold", help="a reading must be strictly above this value")
    parser.add_argument("--count", help="number of breaches before the warning (default 1)")
    args = parser.parse_args(argv)

    lines = iter(stdin)
    if args.column is None and args.threshold is None and args.count is None:
        # Test form: the first line carries "column threshold count".
        settings = next(lines, "").split()
        if len(settings) != 3:
            parser.error("give --column and --threshold, or start stdin with: column threshold count")
    elif args.column is None or args.threshold is None:
        parser.error("--column and --threshold must be given together")
    else:
        settings = [args.column, args.threshold, "1" if args.count is None else args.count]

    try:
        column, threshold, count = _read_settings(*settings)
    except ValueError as error:
        parser.error(str(error))

    if find_alert_line(lines, column, threshold, count) is not None:
        # Flush so that a reader further down the pipe sees the warning at once.
        # settings[1] is the text the user typed. str(Decimal) turns 1e3 into 1E+3.
        print(warning_text(column, settings[1], count), file=stdout, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
