"""Streaming encoder and decoder for 32-bit integers with two kinds of run."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Iterator, List, NamedTuple, Optional, Sequence, Tuple, Union

GROUP_SIZE = 8
INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1

# Private constants of the byte format, which question.md defines.
_RLE_TAG = 0x80
_NEGATIVE_FLAG = 0x40


def _check_value(value: int) -> None:
    """Raise ValueError unless value is a signed 32-bit integer."""
    if type(value) is not int or not INT32_MIN <= value <= INT32_MAX:
        raise ValueError(f"not a signed 32-bit integer: {value!r}")


def _check_min_rle_size(size: int) -> None:
    if type(size) is not int or size < 1:
        raise ValueError(f"the minimum RLE size must be a positive integer: {size!r}")


@dataclass(frozen=True)
class RLERun:
    """One value repeated count times. Raise ValueError if count is below 1."""

    value: int
    count: int

    def __post_init__(self) -> None:
        _check_value(self.value)
        if type(self.count) is not int or self.count < 1:
            raise ValueError(f"count must be a positive integer: {self.count!r}")

    def encode(self) -> str:
        """Return the text form, for example "RLE[7, 9]"."""
        return f"RLE[{self.value}, {self.count}]"


@dataclass(frozen=True)
class BPRun:
    """A group of 1 to 8 values. Raise ValueError for any other size."""

    values: Tuple[int, ...]

    def __post_init__(self) -> None:
        # Copy into a tuple, so a caller cannot change the run later.
        object.__setattr__(self, "values", tuple(self.values))
        if not 1 <= len(self.values) <= GROUP_SIZE:
            raise ValueError(f"a BP run holds 1 to {GROUP_SIZE} values")
        for value in self.values:
            _check_value(value)

    def encode(self) -> str:
        """Return the text form, for example "BP[1, 2, 3]"."""
        return "BP[" + ", ".join(map(str, self.values)) + "]"


Run = Union[RLERun, BPRun]


class Encoder:
    """Encoder that receives values in order and returns the runs at the end."""

    # Pending values are always: _head repeated _head_count times, then _tail.
    # When _tail is not empty, three facts hold:
    #   1. _tail[0] differs from _head, so the head cannot grow any more.
    #   2. The head is too short for RLE, so the pending values must become BP.
    #   3. Fewer than GROUP_SIZE values are pending.

    def __init__(self, min_rle_size: int = GROUP_SIZE) -> None:
        """Raise ValueError if min_rle_size is not a positive integer."""
        _check_min_rle_size(min_rle_size)
        self._min_rle_size = min_rle_size
        self._runs: List[Run] = []
        self._head = 0
        self._head_count = 0
        self._tail: List[int] = []
        self._finished = False

    def append(self, value: int, count: int = 1) -> None:
        """Add count copies of value to the end of the stream.

        A count of 0 changes nothing. Raise ValueError for a negative count or
        a value outside the signed 32-bit range. Raise RuntimeError after
        finish().
        """
        if self._finished:
            raise RuntimeError("append() was called after finish()")
        _check_value(value)
        if type(count) is not int or count < 0:
            raise ValueError(f"count must be a non-negative integer: {count!r}")
        if count == 0:
            return

        if not self._tail:
            # Case 1: the pending values are all equal, or there are none.
            if self._head_count == 0 or value == self._head:
                self._head = value
                self._head_count += count
                return
            # Case 2: a different value ends a long enough run.
            if self._head_count >= self._min_rle_size:
                self._runs.append(RLERun(self._head, self._head_count))
                self._head, self._head_count = value, count
                return
            # Case 3: the run is too short. Full groups of the head value exist
            # only when min_rle_size is larger than GROUP_SIZE.
            full_groups, self._head_count = divmod(self._head_count, GROUP_SIZE)
            for _ in range(full_groups):
                self._runs.append(BPRun((self._head,) * GROUP_SIZE))
            if self._head_count == 0:
                self._head, self._head_count = value, count
                return

        # The pending values must become a BP group, so fill it up.
        room = GROUP_SIZE - self._head_count - len(self._tail)
        taken = min(room, count)
        self._tail.extend([value] * taken)
        if taken == room:
            self._flush_group()
            # The copies that did not fit start a fresh candidate run.
            self._head, self._head_count = value, count - taken

    def finish(self) -> List[Run]:
        """End the stream and return all runs in order.

        A second call returns an equal list.
        """
        if not self._finished:
            self._finished = True
            if self._tail:
                self._flush_group()
            elif self._head_count:
                self._runs.append(RLERun(self._head, self._head_count))
                self._head_count = 0
        return list(self._runs)

    def _flush_group(self) -> None:
        """Emit every pending value as one BP run and clear the state."""
        self._runs.append(BPRun((self._head,) * self._head_count + tuple(self._tail)))
        self._head_count = 0
        self._tail = []


def encode_batch(values: Sequence[int], min_rle_size: int = GROUP_SIZE) -> List[Run]:
    """Return the runs for a complete list of values.

    Raise ValueError for a value outside the signed 32-bit range or for a
    min_rle_size that is not a positive integer.
    """
    _check_min_rle_size(min_rle_size)
    for value in values:
        _check_value(value)
    runs: List[Run] = []
    n = len(values)
    start = 0
    equal_end = 0  # values[start:equal_end] are equal, once refreshed below
    while start < n:
        # Keep equal_end while start is still inside the same stretch. A fresh
        # scan after every BP group would be quadratic for a large minimum.
        if equal_end <= start:
            equal_end = start
        while equal_end < n and values[equal_end] == values[start]:
            equal_end += 1
        count = equal_end - start
        if count >= min_rle_size or equal_end == n:
            runs.append(RLERun(values[start], count))
            start = equal_end
        else:
            group = values[start : start + GROUP_SIZE]
            runs.append(BPRun(tuple(group)))
            start += len(group)
    return runs


def decode(runs: Iterable[Run]) -> List[int]:
    """Return the original list of values."""
    output: List[int] = []
    for run in runs:
        if isinstance(run, RLERun):
            output.extend([run.value] * run.count)
        elif isinstance(run, BPRun):
            output.extend(run.values)
        else:
            raise ValueError(f"unknown run: {run!r}")
    return output


class DecodingIterator:
    """Iterator over the original values that never builds the whole list.

    has_next() tells whether another value exists and does not consume it.
    next() raises StopIteration when no value is left.
    """

    def __init__(self, runs: Iterable[Run]) -> None:
        self._source = iter(runs)
        self._run: Optional[Run] = None
        self._used = 0  # how many values of the current run were returned

    def has_next(self) -> bool:
        """Return True if at least one more value exists."""
        if self._run is None:
            self._run = next(self._source, None)
            self._used = 0
            if self._run is not None and not isinstance(self._run, (RLERun, BPRun)):
                raise ValueError(f"unknown run: {self._run!r}")
        return self._run is not None

    def __iter__(self) -> Iterator[int]:
        return self

    def __next__(self) -> int:
        if not self.has_next():
            raise StopIteration
        run = self._run
        if isinstance(run, RLERun):
            value, size = run.value, run.count
        else:
            value, size = run.values[self._used], len(run.values)
        self._used += 1
        if self._used == size:
            self._run = None
        return value


class PackedGroup(NamedTuple):
    """The bit-packed form of one group of values."""

    bit_width: int
    has_negative: bool
    count: int
    data: bytes


def pack_group(values: Sequence[int]) -> PackedGroup:
    """Return 1 to 8 values in as few bits per value as the format allows.

    Raise ValueError for a wrong group size or a value outside the range.
    """
    values = BPRun(tuple(values)).values  # reuse the validation
    has_negative = min(values) < 0
    if has_negative:
        # Map 0, -1, 1, -2, 2 to 0, 1, 2, 3, 4, so small magnitudes stay small.
        codes = [2 * v if v >= 0 else -2 * v - 1 for v in values]
    else:
        codes = list(values)
    width = max(codes).bit_length()
    bits = 0
    for index, code in enumerate(codes):
        bits |= code << (index * width)  # value 0 sits in the lowest bits
    size = (len(codes) * width + 7) // 8
    return PackedGroup(width, has_negative, len(codes), bits.to_bytes(size, "little"))


def unpack_group(packed: PackedGroup) -> List[int]:
    """Return the values that pack_group received.

    Raise ValueError when the fields do not fit together.
    """
    width, has_negative, count, data = packed
    if not 0 <= width <= 32 or not 1 <= count <= GROUP_SIZE:
        raise ValueError("bad bit width or bad count")
    if len(data) != (count * width + 7) // 8:
        raise ValueError("the data length does not match the width and count")
    bits = int.from_bytes(data, "little")
    mask = (1 << width) - 1
    values = []
    for index in range(count):
        code = (bits >> (index * width)) & mask
        if has_negative:
            code = code // 2 if code % 2 == 0 else -(code + 1) // 2
        _check_value(code)
        values.append(code)
    return values


def serialize(runs: Iterable[Run]) -> bytes:
    """Return the byte form of the runs, in the format that question.md defines."""
    out = bytearray()
    for run in runs:
        if isinstance(run, RLERun):
            out.append(_RLE_TAG)
            count = run.count
            while count >= 0x80:
                out.append(count & 0x7F | 0x80)
                count >>= 7
            out.append(count)
            out += run.value.to_bytes(4, "little", signed=True)
        elif isinstance(run, BPRun):
            packed = pack_group(run.values)
            out.append(packed.bit_width | (_NEGATIVE_FLAG if packed.has_negative else 0))
            out.append(packed.count)
            out += packed.data
        else:
            raise ValueError(f"unknown run: {run!r}")
    return bytes(out)


def deserialize(data: bytes) -> List[Run]:
    """Return the runs stored in data. Raise ValueError when data is malformed."""
    runs: List[Run] = []
    position = 0

    def take(size: int) -> bytes:
        nonlocal position
        chunk = data[position : position + size]
        if len(chunk) != size:
            raise ValueError("the data ends inside a run")
        position += size
        return chunk

    while position < len(data):
        tag = take(1)[0]
        if tag == _RLE_TAG:
            count = shift = 0
            while True:
                byte = take(1)[0]
                count |= (byte & 0x7F) << shift
                shift += 7
                if byte < 0x80:
                    break
            runs.append(RLERun(int.from_bytes(take(4), "little", signed=True), count))
        elif tag & _RLE_TAG:
            raise ValueError(f"unknown tag: {tag}")
        else:
            width = tag & 0x3F
            count = take(1)[0]
            if width > 32 or not 1 <= count <= GROUP_SIZE:
                raise ValueError("bad bit width or bad count")
            body = take((count * width + 7) // 8)
            group = PackedGroup(width, bool(tag & _NEGATIVE_FLAG), count, body)
            runs.append(BPRun(tuple(unpack_group(group))))
    return runs


def compression_ratio(runs: Iterable[Run]) -> float:
    """Return original bytes divided by encoded bytes.

    The original size is 4 bytes per value, and the encoded size is the length
    of serialize(runs). Return 1.0 when there are no runs.
    """
    runs = list(runs)  # it is read twice below, so a generator needs a copy
    if not runs:
        return 1.0
    total = sum(r.count if isinstance(r, RLERun) else len(r.values) for r in runs)
    return 4 * total / len(serialize(runs))
