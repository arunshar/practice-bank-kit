"""Hex dump formatting, streaming and parsing.

Each row covers 16 bytes and has an 8-digit hex offset, the bytes as two-digit
hex values, and an ASCII preview. The parts are separated by two spaces.
"""

from __future__ import annotations

import string
import sys
from typing import Iterable, Iterator, Sequence

BYTES_PER_ROW = 16


def _check_bytes(values: Iterable[int]) -> None:
    """Raise ValueError unless every value is an integer from 0 to 255."""
    for value in values:
        if not isinstance(value, int) or value < 0 or value > 255:
            raise ValueError(f"invalid byte value: {value!r}")


def _preview(row: Sequence[int]) -> str:
    """Return the ASCII preview, with a period for each non-printable byte."""
    return "".join(chr(b) if 0x20 <= b <= 0x7E else "." for b in row)


def _format_row(offset: int, row: Sequence[int]) -> str:
    """Format a single row in the base layout."""
    hex_part = " ".join(f"{b:02x}" for b in row)
    return f"{offset:08x}  {hex_part}  {_preview(row)}"


def format_hexdump(data: Sequence[int]) -> list[str]:
    """Return the hex dump of data as a list of rows.

    Raise ValueError if a value is not an integer from 0 to 255.
    """
    _check_bytes(data)
    return [
        _format_row(offset, data[offset:offset + BYTES_PER_ROW])
        for offset in range(0, len(data), BYTES_PER_ROW)
    ]


def render_input(text: str) -> str:
    """Parse the input text (n, then n hex bytes) and return the dump text.

    Raise ValueError if the input text is malformed.
    """
    tokens = text.split()
    if not tokens or any(c not in string.digits for c in tokens[0]):
        raise ValueError("the first token must be a non-negative integer")
    count = int(tokens[0])
    byte_tokens = tokens[1:]
    if len(byte_tokens) != count:
        raise ValueError(f"expected {count} bytes, got {len(byte_tokens)}")

    data = []
    for token in byte_tokens:
        if len(token) != 2 or any(c not in string.hexdigits for c in token):
            raise ValueError(f"invalid hex byte: {token!r}")
        data.append(int(token, 16))
    return "\n".join(format_hexdump(data))


def format_hexdump_table(
    data: Sequence[int],
    bytes_per_row: int = BYTES_PER_ROW,
    group_size: int = 1,
    align: bool = False,
) -> list[str]:
    """Return the dump with a configurable row length and byte grouping.

    Bytes inside a group are written without spaces, and groups are separated
    by one space. With align=True, all previews start in the same column.
    Raise ValueError for a bad byte, or if a size option is below 1.
    """
    if bytes_per_row < 1 or group_size < 1:
        raise ValueError("bytes_per_row and group_size must be at least 1")
    _check_bytes(data)

    # Two digits per byte, plus one space between neighboring groups.
    full_width = 2 * bytes_per_row + bytes_per_row // group_size - 1

    rows = []
    for offset in range(0, len(data), bytes_per_row):
        row = data[offset:offset + bytes_per_row]
        groups = [
            "".join(f"{b:02x}" for b in row[i:i + group_size])
            for i in range(0, len(row), group_size)
        ]
        hex_part = " ".join(groups)
        if align:
            hex_part = hex_part.ljust(full_width)
        rows.append(f"{offset:08x}  {hex_part}  {_preview(row)}")
    return rows


def iter_hexdump(chunks: Iterable[Sequence[int]]) -> Iterator[str]:
    """Yield the dump rows for data that arrives in chunks of any size.

    Each full row is yielded as soon as its bytes are available. Memory use
    depends on the largest chunk and not on the total size of the data.
    Raise ValueError when a chunk holds a value that is not a byte.
    """
    pending: Sequence[int] = []
    offset = 0
    for chunk in chunks:
        _check_bytes(chunk)
        pending = [*pending, *chunk] if pending else chunk
        used = 0
        while len(pending) - used >= BYTES_PER_ROW:
            yield _format_row(offset, pending[used:used + BYTES_PER_ROW])
            used += BYTES_PER_ROW
            offset += BYTES_PER_ROW
        if used:
            pending = pending[used:]
    if pending:
        yield _format_row(offset, pending)


def parse_hexdump(lines: Sequence[str]) -> bytes:
    """Recover the original bytes from the rows of a base-format dump.

    Every row is formatted again and compared with its line, which validates
    the offset, the hex digits and the preview.
    Raise ValueError if the rows are not a valid dump.
    """
    values: list[int] = []
    for index, line in enumerate(lines):
        # The preview may contain double spaces, so split only twice.
        parts = line.split("  ", 2)
        if len(parts) != 3:
            raise ValueError(f"malformed row: {line!r}")
        row = [int(token, 16) for token in parts[1].split(" ")]
        _check_bytes(row)
        if len(row) > BYTES_PER_ROW:
            raise ValueError(f"too many bytes in row: {line!r}")
        if _format_row(index * BYTES_PER_ROW, row) != line:
            raise ValueError(f"inconsistent row: {line!r}")
        values.extend(row)
    return bytes(values)


def main() -> None:
    """Read the input from standard input and print the dump."""
    output = render_input(sys.stdin.read())
    if output:
        print(output)


if __name__ == "__main__":
    main()
