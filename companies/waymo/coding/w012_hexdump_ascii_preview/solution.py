"""Hex dump with ASCII preview: reference solution for w012."""

from __future__ import annotations

import sys
from typing import Iterable, Iterator, Sequence

BYTES_PER_ROW = 16

_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
_DECIMAL_DIGITS = frozenset("0123456789")


def _check_bytes(values: Iterable[int]) -> None:
    """Raise ValueError unless every value is an integer from 0 to 255."""
    for value in values:
        if not isinstance(value, int) or not 0 <= value <= 0xFF:
            raise ValueError(f"not a byte value: {value!r}")


def _preview(row: Sequence[int]) -> str:
    """Show printable ASCII bytes as themselves and all other bytes as a period."""
    return "".join(chr(b) if 0x20 <= b <= 0x7E else "." for b in row)


def _format_row(offset: int, row: Sequence[int]) -> str:
    """Format one row of already checked bytes in the base layout."""
    hex_part = " ".join(f"{b:02x}" for b in row)
    return f"{offset:08x}  {hex_part}  {_preview(row)}"


def format_hexdump(data: Sequence[int]) -> list[str]:
    """Return the rows of the hex dump of data, without newline characters.

    Raise ValueError if a value is not an integer from 0 to 255.
    """
    _check_bytes(data)
    return [
        _format_row(offset, data[offset:offset + BYTES_PER_ROW])
        for offset in range(0, len(data), BYTES_PER_ROW)
    ]


def render_input(text: str) -> str:
    """Return the output text for the input text (n, then n two-digit hex bytes).

    Rows are joined by newlines, with none after the last row.
    Raise ValueError if the input text is malformed.
    """
    tokens = text.split()
    # str.isdigit would accept non-ASCII digits, so compare with the ten digits.
    if not tokens or not set(tokens[0]) <= _DECIMAL_DIGITS:
        raise ValueError("the input must start with a non-negative integer n")
    count, byte_tokens = int(tokens[0]), tokens[1:]
    if len(byte_tokens) != count:
        raise ValueError(f"expected {count} bytes, found {len(byte_tokens)}")
    for token in byte_tokens:
        # int(token, 16) alone would also accept "+f", "f" and "0x1".
        if len(token) != 2 or not set(token) <= _HEX_DIGITS:
            raise ValueError(f"not a two-digit hex byte: {token!r}")
    return "\n".join(format_hexdump([int(token, 16) for token in byte_tokens]))


def format_hexdump_table(
    data: Sequence[int],
    bytes_per_row: int = BYTES_PER_ROW,
    group_size: int = 1,
    align: bool = False,
) -> list[str]:
    """Return the dump rows with a chosen row length and byte grouping.

    A space separates groups of group_size bytes, and nothing separates the
    bytes inside a group. If align is true, the preview of every row starts in
    the column where the preview of a full row starts.
    Raise ValueError for a bad byte, or if bytes_per_row or group_size is below 1.
    """
    if bytes_per_row < 1 or group_size < 1:
        raise ValueError("bytes_per_row and group_size must be at least 1")
    _check_bytes(data)

    # A full row has two digits per byte and one space between groups.
    groups_in_full_row = (bytes_per_row + group_size - 1) // group_size
    width = 2 * bytes_per_row + groups_in_full_row - 1 if align else 0

    rows = []
    for offset in range(0, len(data), bytes_per_row):
        row = data[offset:offset + bytes_per_row]
        groups = (
            "".join(f"{b:02x}" for b in row[start:start + group_size])
            for start in range(0, len(row), group_size)
        )
        rows.append(f"{offset:08x}  {' '.join(groups):<{width}}  {_preview(row)}")
    return rows


def iter_hexdump(chunks: Iterable[Sequence[int]]) -> Iterator[str]:
    """Return an iterator over the dump rows of all chunks joined together.

    The rows equal those of format_hexdump on the joined bytes. Chunks may have
    any length, including zero. Yield each full row before reading a later chunk.
    Raise ValueError when a chunk holds a value that is not a byte.
    """
    pending = bytearray()  # Bytes that have been read but not yet printed.
    offset = 0
    for chunk in chunks:
        _check_bytes(chunk)
        pending.extend(chunk)
        full = len(pending) - len(pending) % BYTES_PER_ROW
        for start in range(0, full, BYTES_PER_ROW):
            yield _format_row(offset + start, pending[start:start + BYTES_PER_ROW])
        # Delete once per chunk, so a large chunk is not shifted row by row.
        del pending[:full]
        offset += full
    if pending:
        yield _format_row(offset, pending)


def parse_hexdump(lines: Sequence[str]) -> bytes:
    """Return the bytes whose format_hexdump rows are exactly the given lines.

    Raise ValueError if no byte sequence has these rows.
    """
    values: list[int] = []
    for line in lines:
        # Split at the first two gaps only: the preview may contain spaces.
        parts = line.split("  ", 2)
        if len(parts) != 3:
            raise ValueError(f"not a dump row: {line!r}")
        values.extend(int(token, 16) for token in parts[1].split(" "))
    # Formatting again checks offsets, row lengths, letter case and previews.
    if format_hexdump(values) != list(lines):
        raise ValueError("the rows are not a valid dump")
    return bytes(values)


def main() -> None:
    """Read the input from standard input and print the dump."""
    output = render_input(sys.stdin.read())
    if output:
        print(output)


if __name__ == "__main__":
    main()
