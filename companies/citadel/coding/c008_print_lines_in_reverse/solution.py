"""c008: print the lines of a file from last to first, and the last n lines."""

import mmap
import os
import sys
from typing import BinaryIO

DEFAULT_BUFFER_SIZE = 1 << 20

_NEWLINE = b"\n"


def print_reversed_simple(path: str, out: BinaryIO) -> None:
    """Write the lines of the file to out, last line first.

    Every written line ends with one newline byte. Memory is not limited.
    """
    with open(path, "rb") as source:
        lines = source.read().split(_NEWLINE)
    # The piece after the final newline is empty and is not a line. This also
    # turns the single empty piece of an empty file into "no lines".
    if lines[-1] == b"":
        lines.pop()
    for line in reversed(lines):
        out.write(line)
        out.write(_NEWLINE)


def print_reversed(
    path: str, out: BinaryIO, buffer_size: int = DEFAULT_BUFFER_SIZE
) -> None:
    """Write the lines of the file to out, last line first.

    Every written line ends with one newline byte. Memory use may depend on
    buffer_size only, and no read asks for more than buffer_size bytes.
    Raise ValueError when buffer_size is below 1.
    """
    _check_buffer_size(buffer_size)
    # buffering=0 gives the raw file, so each read below is one system call.
    with open(path, "rb", buffering=0) as source:
        size = source.seek(0, os.SEEK_END)
        if size == 0:
            return
        # line_end is the offset just past the content of the current line.
        line_end = _content_end(source, size)
        block_start = line_end
        while block_start > 0:
            block_end = block_start
            block_start = max(0, block_end - buffer_size)
            block = _read_at(source, block_start, block_end - block_start)
            cut = len(block)
            while (found := block.rfind(_NEWLINE, 0, cut)) != -1:
                _write_line(source, out, block, block_start, found + 1,
                            line_end, buffer_size)
                line_end = block_start + found
                cut = found
            if block_start == 0:
                # The first line has no newline before it, so flush it here.
                _write_line(source, out, block, 0, 0, line_end, buffer_size)
                return
        # Only the file "\n" gets here: it holds one empty line.
        out.write(_NEWLINE)


def print_reversed_alternative(path: str, out: BinaryIO) -> None:
    """Write the same output as print_reversed, with another file access method.

    Every written line ends with one newline byte.
    """
    with open(path, "rb") as source:
        # An empty file cannot be mapped, and it has nothing to print.
        if os.fstat(source.fileno()).st_size == 0:
            return
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
            with memoryview(mapped) as view:
                line_end = len(mapped)
                if mapped[line_end - 1] == _NEWLINE[0]:
                    line_end -= 1
                while True:
                    # rfind returns -1 when no newline is left, and then the
                    # line starts at offset 0.
                    newline = mapped.rfind(_NEWLINE, 0, line_end)
                    with view[newline + 1:line_end] as line:
                        out.write(line)
                    out.write(_NEWLINE)
                    if newline == -1:
                        return
                    line_end = newline


def print_last_lines(
    path: str, n: int, out: BinaryIO, buffer_size: int = DEFAULT_BUFFER_SIZE
) -> None:
    """Write the last n lines of the file to out, in their original order.

    Every written line ends with one newline byte. Write the whole file when it
    has n lines or fewer. Memory use may depend on buffer_size only, and no read
    asks for more than buffer_size bytes.
    Raise ValueError when n is negative or buffer_size is below 1.
    """
    if n < 0:
        raise ValueError("n must not be negative")
    _check_buffer_size(buffer_size)
    with open(path, "rb", buffering=0) as source:
        size = source.seek(0, os.SEEK_END)
        if size == 0 or n == 0:
            return
        content_end = _content_end(source, size)
        start = _start_of_last_lines(source, content_end, n, buffer_size)
        _copy_range(source, out, start, content_end, buffer_size)
        out.write(_NEWLINE)


def _check_buffer_size(buffer_size: int) -> None:
    if buffer_size < 1:
        raise ValueError("buffer_size must be at least 1")


def _read_at(source: BinaryIO, offset: int, length: int) -> bytes:
    """Read exactly length bytes that start at offset."""
    source.seek(offset)
    data = source.read(length)
    # A raw read may return fewer bytes than requested, so finish the job.
    while len(data) < length:
        more = source.read(length - len(data))
        if not more:
            raise EOFError("the file became shorter while it was being read")
        data += more
    return data


def _content_end(source: BinaryIO, size: int) -> int:
    """Return the end of the last line, without its newline if it has one."""
    return size - 1 if _read_at(source, size - 1, 1) == _NEWLINE else size


def _copy_range(
    source: BinaryIO, out: BinaryIO, start: int, end: int, buffer_size: int
) -> None:
    """Copy the file bytes [start, end) to out in bounded pieces."""
    while start < end:
        piece = _read_at(source, start, min(buffer_size, end - start))
        out.write(piece)
        start += len(piece)


def _write_line(
    source: BinaryIO, out: BinaryIO, block: bytes, block_start: int,
    first: int, line_end: int, buffer_size: int,
) -> None:
    """Write the line that starts at block[first] and ends at offset line_end."""
    block_end = block_start + len(block)
    last = min(line_end, block_end) - block_start
    out.write(block[first:last])
    # A line that runs past this block has a tail that was scanned earlier and
    # dropped. Read that tail again, which keeps memory bounded.
    _copy_range(source, out, block_end, line_end, buffer_size)
    out.write(_NEWLINE)


def _start_of_last_lines(
    source: BinaryIO, content_end: int, n: int, buffer_size: int
) -> int:
    """Return the offset where the last n lines start (n is at least 1)."""
    remaining = n
    block_end = content_end
    while block_end > 0:
        block_start = max(0, block_end - buffer_size)
        block = _read_at(source, block_start, block_end - block_start)
        in_block = block.count(_NEWLINE)
        if in_block >= remaining:
            position = len(block)
            for _ in range(remaining):
                position = block.rfind(_NEWLINE, 0, position)
            return block_start + position + 1
        remaining -= in_block
        block_end = block_start
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: solution.py FILE")
    print_reversed(sys.argv[1], sys.stdout.buffer)
