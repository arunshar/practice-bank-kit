"""p033: Parse access logs and report failure metrics."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Optional

_ASCII_DIGITS = frozenset("0123456789")
# [0-9] is used because \d also matches digits from other scripts.
_TIMESTAMP = re.compile(
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z"
)


def _is_ascii_number(text: str) -> bool:
    """Return True when text is non-empty and holds only 0 to 9."""
    return bool(text) and all(ch in _ASCII_DIGITS for ch in text)


@dataclass(frozen=True)
class LogEntry:
    """The four fields of one valid log line, with the status as an integer."""

    ip: str
    timestamp: str
    target: str
    status: int


@dataclass(frozen=True)
class FailureMetrics:
    """The counts for a group of valid log lines.

    Raise ValueError when a count is negative or when the 4xx and 5xx counts
    together are larger than total_requests.
    """

    total_requests: int = 0
    count_4xx: int = 0
    count_5xx: int = 0

    def __post_init__(self) -> None:
        if min(self.total_requests, self.count_4xx, self.count_5xx) < 0:
            raise ValueError("counts must not be negative")
        if self.count_4xx + self.count_5xx > self.total_requests:
            raise ValueError("failures cannot exceed total requests")

    @property
    def failure_percentage(self) -> str:
        """Return the failed share of requests in percent, with two decimals.

        An exact half of the last decimal rounds up. Return "0.00" when
        total_requests is 0.
        """
        if self.total_requests == 0:
            return "0.00"
        failed = self.count_4xx + self.count_5xx
        # Work in hundredths of a percent, so the rounding is exact.
        hundredths = (2 * failed * 10_000 + self.total_requests) // (
            2 * self.total_requests
        )
        return f"{hundredths // 100}.{hundredths % 100:02d}"


def _is_valid_ipv4(text: str) -> bool:
    """Return True when text is an IPv4 address that meets the problem's rules."""
    octets = text.split(".")
    if len(octets) != 4:
        return False
    for octet in octets:
        # The length check comes first, so int() never sees a huge number.
        if len(octet) > 3 or not _is_ascii_number(octet):
            return False
        if len(octet) > 1 and octet[0] == "0":
            return False
        if int(octet) > 255:
            return False
    return True


def _is_valid_timestamp(text: str) -> bool:
    """Return True when text is a real UTC moment in the YYYY-MM-DDTHH:MM:SSZ form."""
    match = _TIMESTAMP.fullmatch(text)  # the shape and the zero padding
    if match is None:
        return False
    try:
        datetime(*(int(part) for part in match.groups()))  # the calendar
    except ValueError:
        return False
    return True


def _is_valid_target(text: str) -> bool:
    """Return True when text is a URL or API path that meets the problem's rules."""
    return text.startswith("/") and not any(ch.isspace() for ch in text)


def _is_valid_status(text: str) -> bool:
    """Return True when text is a status code that meets the problem's rules."""
    return len(text) == 3 and _is_ascii_number(text) and 100 <= int(text) <= 599


def parse_log_line(line: str) -> Optional[LogEntry]:
    """Return the fields of one log line, or None when the line is invalid.

    The line must not carry its line ending.
    """
    # split(" ") keeps empty pieces, so a doubled or outer space changes the
    # number of fields. split() with no argument would hide it.
    fields = line.split(" ")
    if len(fields) != 4:
        return None
    ip, timestamp, target, status = fields
    if (
        _is_valid_ipv4(ip)
        and _is_valid_status(status)
        and _is_valid_target(target)
        and _is_valid_timestamp(timestamp)
    ):
        return LogEntry(ip, timestamp, target, int(status))
    return None


def summarize_logs(lines: Iterable[str]) -> FailureMetrics:
    """Return the metrics over the valid lines. Invalid lines are ignored."""
    total = count_4xx = count_5xx = 0
    for line in lines:
        entry = parse_log_line(line)
        if entry is None:
            continue
        total += 1
        if 400 <= entry.status <= 499:
            count_4xx += 1
        elif 500 <= entry.status <= 599:
            count_5xx += 1
    return FailureMetrics(total, count_4xx, count_5xx)


def merge_metrics(parts: Iterable[FailureMetrics]) -> FailureMetrics:
    """Return the metrics of all parts taken together. No parts gives all zeros."""
    total = count_4xx = count_5xx = 0
    for part in parts:
        total += part.total_requests
        count_4xx += part.count_4xx
        count_5xx += part.count_5xx
    return FailureMetrics(total, count_4xx, count_5xx)


def metrics_by_target(lines: Iterable[str]) -> Dict[str, FailureMetrics]:
    """Return one FailureMetrics per distinct url_or_api value among valid lines.

    Two values are the same only when their text is identical.
    """
    counts: Dict[str, List[int]] = {}
    for line in lines:
        entry = parse_log_line(line)
        if entry is None:
            continue
        row = counts.setdefault(entry.target, [0, 0, 0])
        row[0] += 1
        if 400 <= entry.status <= 499:
            row[1] += 1
        elif 500 <= entry.status <= 599:
            row[2] += 1
    return {target: FailureMetrics(*row) for target, row in counts.items()}


def solve(text: str) -> str:
    """Return the output line for a whole input text.

    The text holds n and then n log lines. A line ends with a newline or with
    the end of the text, and one carriage return just before that is dropped. Lines after the first n logs are ignored.
    Raise ValueError when n is not a positive whole number in ASCII digits, or
    when fewer than n log lines follow it.
    """
    # splitlines() would also break a line at characters such as a form feed.
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()  # the piece after the final newline is not a line
    lines = [line[:-1] if line.endswith("\r") else line for line in lines]
    if not lines or not _is_ascii_number(lines[0]) or int(lines[0]) < 1:
        raise ValueError("the first line must be a positive whole number")
    n = int(lines[0])
    if len(lines) - 1 < n:
        raise ValueError("the input has fewer log lines than n")
    result = summarize_logs(lines[1 : n + 1])
    return (
        f"{result.total_requests} {result.count_4xx} "
        f"{result.count_5xx} {result.failure_percentage}"
    )


if __name__ == "__main__":
    print(solve(sys.stdin.read()))
