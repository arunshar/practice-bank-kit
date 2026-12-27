"""o029: a set of integers that keeps every snapshot readable.

SnapshotSet            add, remove, snapshot, contains, size, members, iterate
run_operations         the text form of the problem, one operation at a time
run_operations_batch   the text form when the whole input is known in advance
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterator

INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1

_ASCII_DIGITS = frozenset("0123456789")
# Operation name -> number of integer arguments.
_ARGUMENTS = {"ADD": 1, "REMOVE": 1, "SNAP": 0, "CONTAINS": 2, "SIZE": 1}


def _check_value(x: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if not isinstance(x, int) or isinstance(x, bool) or not INT32_MIN <= x <= INT32_MAX:
        raise ValueError(f"value must be a signed 32-bit integer: {x!r}")


def _check_snapshot_id(sid: int, count: int) -> None:
    # Without this check, a negative id would silently read from the end of a list.
    if not isinstance(sid, int) or isinstance(sid, bool) or not 0 <= sid < count:
        raise ValueError(f"no such snapshot: {sid!r}")


class SnapshotSet:
    """A set of signed 32-bit integers whose past snapshots stay readable."""

    def __init__(self) -> None:
        # value -> strictly increasing snapshot ids at which membership flips.
        # A value starts absent, so the 1st, 3rd, 5th... flips are adds, and the value is
        # present in snapshot sid exactly when an odd number of flips are <= sid.
        self._flips: dict[int, list[int]] = {}
        # Every value ever added, in order of first add, and how much of that list
        # existed at each snapshot. Only members() and iterate() need these two.
        self._values: list[int] = []
        self._values_at: list[int] = []
        self._size = 0
        self._size_at: list[int] = []  # one entry per snapshot, so its length is the next id

    def _flip(self, flips: list[int]) -> None:
        """Record that membership changes now, for the next snapshot onward."""
        next_id = len(self._size_at)
        if flips and flips[-1] == next_id:
            flips.pop()  # two changes with no snapshot between them cancel out
        else:
            flips.append(next_id)

    def add(self, x: int) -> None:
        """Insert x into the current set. Do nothing when x is present."""
        _check_value(x)
        flips = self._flips.get(x)
        if flips is None:
            flips = self._flips[x] = []
            self._values.append(x)
        if len(flips) % 2 == 0:  # an even count means that x is absent now
            self._flip(flips)
            self._size += 1

    def remove(self, x: int) -> None:
        """Delete x from the current set. Do nothing when x is absent."""
        _check_value(x)
        flips = self._flips.get(x)
        if flips is not None and len(flips) % 2 == 1:
            self._flip(flips)
            self._size -= 1

    def snapshot(self) -> int:
        """Return the id of a new snapshot of the current set."""
        self._size_at.append(self._size)
        self._values_at.append(len(self._values))
        return len(self._size_at) - 1

    def contains(self, sid: int, x: int) -> bool:
        """Return whether x was in snapshot sid."""
        _check_snapshot_id(sid, len(self._size_at))
        _check_value(x)
        return self._present(sid, x)

    def _present(self, sid: int, x: int) -> bool:
        return bisect_right(self._flips.get(x, ()), sid) % 2 == 1

    def size(self, sid: int) -> int:
        """Return the number of elements in snapshot sid."""
        _check_snapshot_id(sid, len(self._size_at))
        return self._size_at[sid]

    def members(self, sid: int) -> list[int]:
        """Return the elements of snapshot sid from smallest to largest."""
        return sorted(self.iterate(sid))

    def iterate(self, sid: int) -> Iterator[int]:
        """Return an iterator over snapshot sid that later changes to the set do not affect."""
        # The check lives outside the generator so that a bad id fails at the call,
        # and not at the first next().
        _check_snapshot_id(sid, len(self._size_at))
        return self._walk(sid)

    def _walk(self, sid: int) -> Iterator[int]:
        # _values only grows at its end, so these positions stay valid while the set changes.
        for i in range(self._values_at[sid]):
            x = self._values[i]
            if self._present(sid, x):
                yield x


# ---------- text form ----------

def _parse_int(text: str) -> int:
    digits = text[1:] if text.startswith("-") else text
    if not digits or not _ASCII_DIGITS.issuperset(digits):
        raise ValueError(f"not an integer: {text!r}")
    return int(text)


def _parse(text: str) -> list[tuple[str, list[int]]]:
    """Return the operations as (name, integer arguments)."""
    if not text.isascii():
        raise ValueError("the input must be plain ASCII text")
    # splitlines() would also break a line at characters such as a form feed.
    lines = text.rstrip().split("\n")
    if not lines[0].strip():
        raise ValueError("the first line must hold the number of operations")
    if _parse_int(lines[0].strip()) != len(lines) - 1:
        raise ValueError("the first line does not match the number of operations")
    operations = []
    for line in lines[1:]:
        parts = line.split()
        if not parts or _ARGUMENTS.get(parts[0]) != len(parts) - 1:
            raise ValueError(f"bad operation: {line!r}")
        operations.append((parts[0], [_parse_int(p) for p in parts[1:]]))
    return operations


def run_operations(text: str) -> str:
    """Return the output lines for the given input text, joined by newlines."""
    current = SnapshotSet()
    out: list[str] = []
    for name, args in _parse(text):
        if name == "ADD":
            current.add(args[0])
        elif name == "REMOVE":
            current.remove(args[0])
        elif name == "SNAP":
            out.append(str(current.snapshot()))
        elif name == "CONTAINS":
            out.append("true" if current.contains(args[0], args[1]) else "false")
        else:
            out.append(str(current.size(args[0])))
    return "\n".join(out)


def run_operations_batch(text: str) -> str:
    """Return the same text as run_operations, with the whole input known in advance."""
    operations = _parse(text)

    # Pass 1: file each query under the snapshot that it asks about.
    out: list[str] = []
    queries: list[list[tuple[int, int | None]]] = []  # per snapshot: (output slot, x or None)
    for name, args in operations:
        if name in ("ADD", "REMOVE"):
            _check_value(args[0])
        elif name == "SNAP":
            out.append(str(len(queries)))
            queries.append([])
        else:
            _check_snapshot_id(args[0], len(queries))
            x = None
            if name == "CONTAINS":
                x = args[1]
                _check_value(x)
            queries[args[0]].append((len(out), x))
            out.append("")  # filled in pass 2

    # Pass 2: replay the changes on one plain set and answer at each snapshot.
    current: set[int] = set()
    sid = 0
    for name, args in operations:
        if name == "ADD":
            current.add(args[0])
        elif name == "REMOVE":
            current.discard(args[0])
        elif name == "SNAP":
            for slot, x in queries[sid]:
                if x is None:
                    out[slot] = str(len(current))
                else:
                    out[slot] = "true" if x in current else "false"
            sid += 1
    return "\n".join(out)
