"""Message latency from send and receive logs (a104)."""

import csv
import io
import sys
from typing import Dict, Iterable, Iterator, List, NamedTuple, Optional, Tuple

HEADER = ("message_type", "id", "synchronized_timestamp")

MessageKey = Tuple[str, int]  # (message_type, message_id)


class LogRecord(NamedTuple):
    """One data row of a log."""

    message_type: str
    message_id: int
    timestamp: int


class Latency(NamedTuple):
    """Receive time minus send time for one message."""

    message_type: str
    message_id: int
    latency: int


class TypeSummary(NamedTuple):
    """Latency figures for one message type."""

    message_type: str
    count: int
    smallest: int
    largest: int
    percentile: int


def _parse_number(text: str, name: str) -> int:
    # str.isdigit also accepts digits such as superscript two, so compare
    # against the ten ASCII digits. This rejects signs as well.
    if not text or any(ch not in "0123456789" for ch in text):
        raise ValueError(f"bad {name} {text!r}")
    return int(text)


def _split_row(line: str) -> List[str]:
    # Each line is parsed alone, so one stray quote cannot swallow later rows.
    # skipinitialspace lets a quoted field follow ", " as in the example files.
    try:
        rows = list(
            csv.reader([line.rstrip("\r\n")], strict=True, skipinitialspace=True)
        )
    except csv.Error as error:
        raise ValueError(f"bad CSV ({error})") from error
    # Trim only spaces and tabs. Other characters belong to the field.
    return [field.strip(" \t") for field in rows[0]]


def read_log(lines: Iterable[str]) -> Iterator[LogRecord]:
    """Yield a LogRecord for each data row, in file order.

    Skip blank lines and an optional header. Raise ValueError for a broken row.
    """
    first_row = True
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            fields = _split_row(line)
            if first_row:
                first_row = False
                if tuple(fields) == HEADER:
                    continue
            if len(fields) != len(HEADER):
                raise ValueError(f"expected 3 fields, got {len(fields)}")
            message_type, raw_id, raw_time = fields
            if not message_type:
                raise ValueError("empty message type")
            record = LogRecord(
                message_type,
                _parse_number(raw_id, "id"),
                _parse_number(raw_time, "timestamp"),
            )
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
        yield record


def _output_key(key: MessageKey) -> Tuple[int, str]:
    """Order messages by numeric id, and then by type."""
    return key[1], key[0]


def _earliest_times(lines: Iterable[str]) -> Dict[MessageKey, int]:
    """Map each message to its earliest time, in order of first appearance."""
    earliest: Dict[MessageKey, int] = {}
    for message_type, message_id, timestamp in read_log(lines):
        key = (message_type, message_id)
        # Lowering a value keeps the key's original place in the dict.
        if key not in earliest or timestamp < earliest[key]:
            earliest[key] = timestamp
    return earliest


def message_latencies(
    send_lines: Iterable[str], receive_lines: Iterable[str]
) -> List[Latency]:
    """Return a Latency for every message that is in both logs.

    Use the earliest timestamp of a message in each log. Sort the results by id
    as a number, and then by message type.
    """
    sent = _earliest_times(send_lines)
    received: Dict[MessageKey, int] = {}
    for message_type, message_id, timestamp in read_log(receive_lines):
        key = (message_type, message_id)
        if key not in sent:
            continue  # It can never match, so do not store it.
        if key not in received or timestamp < received[key]:
            received[key] = timestamp
    return [
        Latency(key[0], key[1], received[key] - sent[key])
        for key in sorted(received, key=_output_key)
    ]


def format_latency(item: Latency) -> str:
    """Return 'message_type, id, latency' as one CSV line without a line ending."""
    buffer = io.StringIO()
    # Only the type can need quotes, because the other two fields are integers.
    csv.writer(buffer, lineterminator="").writerow([item.message_type])
    return f"{buffer.getvalue()}, {item.message_id}, {item.latency}"


def print_latencies(send_lines: Iterable[str], receive_lines: Iterable[str]) -> None:
    """Print one formatted line for every message that is in both logs."""
    for item in message_latencies(send_lines, receive_lines):
        print(format_latency(item))


# Variant 1: unmatched messages.


def unmatched_messages(
    send_lines: Iterable[str], receive_lines: Iterable[str]
) -> Tuple[List[MessageKey], List[MessageKey]]:
    """Return (sent but never received, received but never sent).

    Each list holds (message_type, message_id) pairs without repeats, in order
    of first appearance in its own log.
    """
    sent = _earliest_times(send_lines)
    received = _earliest_times(receive_lines)
    return (
        [key for key in sent if key not in received],
        [key for key in received if key not in sent],
    )


# Variant 2: summary for each type.


def summarize_by_type(latencies: Iterable[Latency], percent: int) -> List[TypeSummary]:
    """Return one TypeSummary per message type, sorted by type.

    The percentile is the value at position ceil(percent * n / 100), counted
    from 1, among the n latencies of the type in increasing order. Raise
    ValueError unless percent is an int from 1 to 100.
    """
    if type(percent) is not int or not 1 <= percent <= 100:
        raise ValueError("percent must be an int from 1 to 100")
    groups: Dict[str, List[int]] = {}
    for item in latencies:
        groups.setdefault(item.message_type, []).append(item.latency)
    summaries = []
    for message_type in sorted(groups):
        values = sorted(groups[message_type])
        # Integer ceiling, which avoids floating-point rounding.
        position = (percent * len(values) + 99) // 100
        summaries.append(
            TypeSummary(
                message_type, len(values), values[0], values[-1], values[position - 1]
            )
        )
    return summaries


# Variant 3: logs that are sorted by (id, type) and too large for memory.


def _sorted_groups(lines: Iterable[str]) -> Iterator[Tuple[MessageKey, int]]:
    """Yield (key, earliest time) per message, and check the row order."""
    current: Optional[MessageKey] = None
    earliest = 0
    for message_type, message_id, timestamp in read_log(lines):
        key = (message_type, message_id)
        if current is None:
            current, earliest = key, timestamp
        elif key == current:
            earliest = min(earliest, timestamp)
        elif _output_key(key) > _output_key(current):
            yield current, earliest
            current, earliest = key, timestamp
        else:
            raise ValueError(f"log is not sorted: {key} comes after {current}")
    if current is not None:
        yield current, earliest


def iter_sorted_latencies(
    send_lines: Iterable[str], receive_lines: Iterable[str]
) -> Iterator[Latency]:
    """Yield a Latency for every message that is in both sorted logs.

    Both logs are sorted by id as a number and then by message type, and the
    results come out in that order. Do not hold a whole log in memory. Raise
    ValueError for a log that is out of order.
    """
    sends = _sorted_groups(send_lines)
    receives = _sorted_groups(receive_lines)
    send = next(sends, None)
    receive = next(receives, None)
    while send is not None and receive is not None:
        if _output_key(send[0]) < _output_key(receive[0]):
            send = next(sends, None)
        elif _output_key(receive[0]) < _output_key(send[0]):
            receive = next(receives, None)
        else:
            (message_type, message_id), sent_at = send
            yield Latency(message_type, message_id, receive[1] - sent_at)
            send = next(sends, None)
            receive = next(receives, None)
    # Read what is left so that broken or unsorted rows are still reported.
    for rest in (sends, receives):
        for _ in rest:
            pass


def main(argv: List[str]) -> int:
    """Print the latencies for the two file paths in argv and return 0."""
    if len(argv) != 2:
        print("usage: solution.py SEND_CSV RECEIVE_CSV", file=sys.stderr)
        return 2
    # utf-8-sig drops the byte order mark that some spreadsheet tools write.
    with open(argv[0], newline="", encoding="utf-8-sig") as send_file, open(
        argv[1], newline="", encoding="utf-8-sig"
    ) as receive_file:
        print_latencies(send_file, receive_file)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
