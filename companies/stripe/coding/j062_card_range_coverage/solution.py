"""j062: cover every card number of a BIN with branded ranges."""

from bisect import bisect_right

OFFSET_DIGITS = 10
BIN_DIGITS = 6
LAST_OFFSET = 10**OFFSET_DIGITS - 1

_ASCII_DIGITS = frozenset("0123456789")

_Range = tuple[int, int, str]


def _is_digits(text: str) -> bool:
    """Return True for a non-empty string made only of the ten ASCII digits."""
    return bool(text) and all(ch in _ASCII_DIGITS for ch in text)


def _number(text: str, width: int, what: str) -> int:
    if len(text) != width or not _is_digits(text):
        raise ValueError(f"{what} must be exactly {width} digits: {text!r}")
    return int(text)


def _parse(record: str) -> _Range:
    fields = [field.strip() for field in record.split(",")]
    if len(fields) != 3 or not fields[2]:
        raise ValueError(f"expected start,end,brand: {record!r}")
    start = _number(fields[0], OFFSET_DIGITS, "start")
    end = _number(fields[1], OFFSET_DIGITS, "end")
    if start > end:
        raise ValueError(f"start is after end: {record!r}")
    return start, end, fields[2]


def _covered(records: list[str]) -> list[_Range]:
    """Return the stretched ranges as offsets, ordered by start."""
    ranges = sorted(_parse(record) for record in records)
    if not ranges:
        raise ValueError("at least one range is needed")
    for (_, end, _), (next_start, _, _) in zip(ranges, ranges[1:]):
        if next_start <= end:
            raise ValueError(f"ranges overlap at offset {next_start}")

    # The first range begins at 0. Each range stops just before the next one.
    starts = [0] + [start for start, _, _ in ranges[1:]]
    ends = [start - 1 for start in starts[1:]] + [LAST_OFFSET]
    return [(s, e, brand) for s, e, (_, _, brand) in zip(starts, ends, ranges)]


def _line(bin_code: str, start: int, end: int, brand: str) -> str:
    return (
        f"{bin_code}{start:0{OFFSET_DIGITS}d},"
        f"{bin_code}{end:0{OFFSET_DIGITS}d},{brand}"
    )


def cover_bin(bin_code: str, records: list[str]) -> list[str]:
    """Return lines "full_start,full_end,brand" that cover the whole BIN.

    bin_code is 6 digits. Each record is "start,end,brand" with 10-digit,
    inclusive offsets. The lines are ordered by start. Bad input raises
    ValueError.
    """
    _number(bin_code, BIN_DIGITS, "BIN")
    return [_line(bin_code, *item) for item in _covered(records)]


def solve(text: str) -> str:
    """Return the output text for an input of BIN, N, then N range lines."""
    lines = [line.strip() for line in text.strip().splitlines()]
    if len(lines) < 2 or not _is_digits(lines[1]):
        raise ValueError("expected a BIN line and a count line")
    records = lines[2:]
    if int(lines[1]) != len(records):
        raise ValueError("the count does not match the number of ranges")
    return "\n".join(cover_bin(lines[0], records))


def join_same_brand(lines: list[str]) -> list[str]:
    """Return output lines with touching neighbors of one brand written as one.

    lines must be ordered by start, as cover_bin returns them.
    """
    joined: list[list[str]] = []
    for line in lines:
        start, end, brand = line.split(",")
        previous = joined[-1] if joined else None
        if previous and previous[2] == brand and int(previous[1]) + 1 == int(start):
            previous[1] = end
        else:
            joined.append([start, end, brand])
    return [",".join(parts) for parts in joined]


class CardTable:
    """Answer brand queries for the card numbers of one BIN."""

    def __init__(self, bin_code: str, records: list[str]) -> None:
        """Take the same arguments as cover_bin."""
        _number(bin_code, BIN_DIGITS, "BIN")
        ranges = _covered(records)
        self._bin = bin_code
        self._starts = [start for start, _, _ in ranges]
        self._brands = [brand for _, _, brand in ranges]

    def brand_of(self, card_number: str) -> str:
        """Return the brand of a 16-digit card number of this BIN.

        A malformed number or a number of another BIN raises ValueError.
        """
        _number(card_number, BIN_DIGITS + OFFSET_DIGITS, "card number")
        if card_number[:BIN_DIGITS] != self._bin:
            raise ValueError("the card number belongs to another BIN")
        offset = int(card_number[BIN_DIGITS:])
        return self._brands[bisect_right(self._starts, offset) - 1]
