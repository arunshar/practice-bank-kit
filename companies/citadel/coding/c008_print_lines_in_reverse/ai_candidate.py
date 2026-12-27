"""Print the lines of a file from last to first, and print its last n lines.

All functions work on raw bytes, treat only the newline byte as a line
separator, and end every printed line with exactly one newline.
"""

import mmap
import os
import sys
from typing import BinaryIO

DEFAULT_BUFFER_SIZE = 1 << 20

NEWLINE = b"\n"


def print_reversed_simple(path: str, out: BinaryIO) -> None:
    """Write the lines of the file to out, last line first.

    This version reads the whole file into memory.
    """
    with open(path, "rb") as source:
        data = source.read()
    if not data:
        return
    lines = data.removesuffix(NEWLINE).split(NEWLINE)
    for line in reversed(lines):
        out.write(line + NEWLINE)


def print_reversed(
    path: str, out: BinaryIO, buffer_size: int = DEFAULT_BUFFER_SIZE
) -> None:
    """Write the lines of the file to out, last line first.

    The file is read backwards in blocks of at most buffer_size bytes, so the
    whole file is never loaded. Raise ValueError when buffer_size is below 1.
    """
    _check_buffer_size(buffer_size)
    with open(path, "rb", buffering=0) as source:
        size = source.seek(0, os.SEEK_END)
        if size == 0:
            return
        block_end = _content_end(source, size)
        tail = b""
        while block_end > 0:
            block_start = max(0, block_end - buffer_size)
            block = _read_at(source, block_start, block_end - block_start) + tail
            cut = len(block)
            while (newline := block.rfind(NEWLINE, 0, cut)) != -1:
                out.write(block[newline + 1:cut])
                out.write(NEWLINE)
                cut = newline
            tail = block[:cut]
            block_end = block_start
        # The first line of the file has no newline before it.
        out.write(tail)
        out.write(NEWLINE)


def print_reversed_alternative(path: str, out: BinaryIO) -> None:
    """Write the same output as print_reversed by mapping the file.

    The kernel pages the data in on demand, so there are no blocks to manage.
    """
    with open(path, "rb") as source:
        # An empty file cannot be mapped.
        if os.fstat(source.fileno()).st_size == 0:
            return
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as mapped:
            with memoryview(mapped) as view:
                end = len(mapped)
                if mapped[end - 1:end] == NEWLINE:
                    end -= 1
                while end > 0:
                    newline = mapped.rfind(NEWLINE, 0, end)
                    with view[newline + 1:end] as line:
                        out.write(line)
                    out.write(NEWLINE)
                    end = newline


def print_last_lines(
    path: str, n: int, out: BinaryIO, buffer_size: int = DEFAULT_BUFFER_SIZE
) -> None:
    """Write the last n lines of the file to out, in their original order.

    The file is scanned backwards to find the first wanted line and is then
    copied forwards from there, so the front of a large file is never read.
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
        source.seek(_start_of_last_lines(source, content_end, n, buffer_size))
        while piece := source.read(buffer_size):
            out.write(piece)
        if content_end == size:
            out.write(NEWLINE)


def _check_buffer_size(buffer_size: int) -> None:
    if buffer_size < 1:
        raise ValueError("buffer_size must be at least 1")


def _read_at(source: BinaryIO, offset: int, length: int) -> bytes:
    """Read exactly length bytes starting at offset."""
    source.seek(offset)
    pieces = []
    while length > 0:
        piece = source.read(length)
        if not piece:
            raise EOFError("the file became shorter while it was being read")
        pieces.append(piece)
        length -= len(piece)
    return b"".join(pieces)


def _content_end(source: BinaryIO, size: int) -> int:
    """Return the offset where the last line ends, without its newline."""
    return size - 1 if _read_at(source, size - 1, 1) == NEWLINE else size


def _start_of_last_lines(
    source: BinaryIO, content_end: int, n: int, buffer_size: int
) -> int:
    """Return the offset where the last n lines start (n is at least 1)."""
    remaining = n
    block_end = content_end
    while block_end > 0:
        block_start = max(0, block_end - buffer_size)
        block = _read_at(source, block_start, block_end - block_start)
        cut = len(block)
        while (newline := block.rfind(NEWLINE, 0, cut)) != -1:
            remaining -= 1
            if remaining == 0:
                return block_start + newline + 1
            cut = newline
        block_end = block_start
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: ai_candidate.py FILE")
    print_reversed(sys.argv[1], sys.stdout.buffer)
