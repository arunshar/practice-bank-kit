"""Global mode and median of numbers that are split across nodes with slow links.

Every function that takes a `node` is run by all nodes at the same time. Node 0 returns the
answer and every other node returns None. Values are signed 32-bit integers unless a function
says otherwise.
"""

from __future__ import annotations

import math
import struct
from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import accumulate
from typing import Any, Callable, Iterable, Mapping, Protocol, Sequence

READ_BYTES_PER_SECOND = 10
LINK_BYTES_PER_SECOND = 1
VALUE_BYTES = 4  # one little-endian signed integer in a shard
MIN_VALUE = -(2**31)
MAX_VALUE = 2**31 - 1


class Node(Protocol):
    """What one node offers. The test harness supplies the real object."""

    node_id: int
    node_count: int

    def read(self, n: int) -> bytes:
        """Return the next 1 to n bytes of the local shard, or b"" at the end."""
        ...

    def send(self, target: int, payload: bytes) -> None:
        """Queue payload for node target and return without waiting for it to be received."""
        ...

    def recv(self, source: int) -> bytes:
        """Block until the next payload from node source arrives, and return it."""
        ...

    def barrier(self) -> None:
        """Block until every node has called barrier."""
        ...


# --------------------------------------------------------------------------- cost model


def node_seconds(bytes_read: int, bytes_sent: int, bytes_received: int) -> float:
    """Return the seconds that one node is busy, by the cost model in the question.

    Raise ValueError when an argument is negative.
    """
    if min(bytes_read, bytes_sent, bytes_received) < 0:
        raise ValueError("byte counts must not be negative")
    return bytes_read / READ_BYTES_PER_SECOND + (bytes_sent + bytes_received) / LINK_BYTES_PER_SECOND


def predicted_mode_seconds(
    node_count: int, shard_bytes: int, distinct_values: int, entry_bytes: float
) -> tuple[float, float, float]:
    """Return the predicted finish times of three ways to find the mode, in seconds.

    The three are: copy all raw data to node 0, `first_mode`, and `global_mode`. Every node holds
    shard_bytes of data with distinct_values different values, and one (value, count) entry takes
    entry_bytes on the wire. Raise ValueError when node_count < 1 or another argument is negative.
    """
    if node_count < 1 or min(shard_bytes, distinct_values, entry_bytes) < 0:
        raise ValueError("node_count must be positive and sizes must not be negative")
    reading = shard_bytes / READ_BYTES_PER_SECOND
    table = distinct_values * entry_bytes
    others = node_count - 1
    copy_all = reading + others * shard_bytes / LINK_BYTES_PER_SECOND
    gather = reading + others * table / LINK_BYTES_PER_SECOND
    # Each node sends and receives (p - 1) / p of a table. The winners then climb a tree.
    depth = math.ceil(math.log2(node_count))
    shuffle = reading + (2 * others / node_count * table + depth * entry_bytes) / LINK_BYTES_PER_SECOND
    return copy_all, gather, shuffle


# --------------------------------------------------------------------------- wire format


def _put_varint(out: bytearray, number: int) -> None:
    """Append a non-negative integer, seven bits per byte, low bits first."""
    while number >= 0x80:
        out.append(number & 0x7F | 0x80)
        number >>= 7
    out.append(number)


def _pack_numbers(numbers: Iterable[int]) -> bytes:
    out = bytearray()
    for number in numbers:
        _put_varint(out, number)
    return bytes(out)


def _unpack_numbers(payload: bytes) -> list[int]:
    numbers, current, shift = [], 0, 0
    for byte in payload:
        current |= (byte & 0x7F) << shift
        if byte & 0x80:
            shift += 7
        else:
            numbers.append(current)
            current = shift = 0
    return numbers


def _pack_counts(entries: Iterable[tuple[int, int]]) -> bytes:
    """Sort entries by value and send gaps between values, because gaps are short numbers."""
    out, previous = bytearray(), MIN_VALUE
    for value, count in sorted(entries):
        _put_varint(out, value - previous)
        _put_varint(out, count)
        previous = value
    return bytes(out)


def _unpack_counts(payload: bytes) -> list[tuple[int, int]]:
    numbers = _unpack_numbers(payload)
    values = accumulate(numbers[0::2], initial=MIN_VALUE)
    next(values)  # drop the starting point
    return list(zip(values, numbers[1::2]))


# --------------------------------------------------------------------------- tree collectives


def _reduce(node: Node, payload: bytes, combine: Callable[[bytes, bytes], bytes]) -> bytes | None:
    """Combine one payload per node along a binomial tree. Node 0 gets the result."""
    step = 1
    while step < node.node_count:
        if node.node_id & step:
            node.send(node.node_id - step, payload)
            return None
        if node.node_id + step < node.node_count:
            payload = combine(payload, node.recv(node.node_id + step))
        step *= 2
    return payload


def _broadcast(node: Node, payload: bytes | None) -> bytes:
    """Copy node 0's payload to every node along the same tree."""
    step = 1
    while step < node.node_count and not node.node_id & step:
        step *= 2
    if node.node_id:
        payload = node.recv(node.node_id - step)
    assert payload is not None
    step //= 2
    while step:
        if node.node_id + step < node.node_count:
            node.send(node.node_id + step, payload)
        step //= 2
    return payload


def _add_vectors(left: bytes, right: bytes) -> bytes:
    return _pack_numbers(a + b for a, b in zip(_unpack_numbers(left), _unpack_numbers(right)))


# --------------------------------------------------------------------------- local work


def read_counts(node: Node, chunk_bytes: int = 1 << 16) -> dict[int, int]:
    """Read the node's whole shard and return {value: how often it occurs in this shard}.

    One read may return fewer bytes than requested and may end in the middle of a value.
    Raise ValueError when chunk_bytes < 1 or when the shard ends in the middle of a value.
    """
    if chunk_bytes < 1:
        raise ValueError("chunk_bytes must be positive")
    counts: Counter[int] = Counter()
    leftover = b""
    while chunk := node.read(chunk_bytes):
        leftover += chunk
        usable = len(leftover) - len(leftover) % VALUE_BYTES
        counts.update(struct.unpack(f"<{usable // VALUE_BYTES}i", leftover[:usable]))
        leftover = leftover[usable:]
    if leftover:
        raise ValueError("the shard ends in the middle of a value")
    return dict(counts)


def _check_counts(counts: Mapping[int, int]) -> None:
    for value, count in counts.items():
        if not MIN_VALUE <= value <= MAX_VALUE:
            raise ValueError(f"value {value} does not fit in 32 bits")
        if count < 1:
            raise ValueError(f"count {count} of value {value} is not positive")


def _best(entries: Iterable[tuple[int, int]]) -> tuple[int, int] | None:
    """The (value, count) with the highest count, and the smallest value on a tie."""
    return min(entries, key=lambda entry: (-entry[1], entry[0]), default=None)


# --------------------------------------------------------------------------- mode


def first_mode(node: Node, counts: Mapping[int, int]) -> int | None:
    """Return the global mode on node 0, after every node sends its full counts to node 0.

    `counts` maps each value in this node's shard to its local count. The smallest value wins a
    tie. Node 0 returns None when there is no data at all, and other nodes always return None.
    Raise ValueError when a value does not fit in 32 bits or a count is below 1.
    """
    _check_counts(counts)
    if node.node_id:
        node.send(0, _pack_counts(counts.items()))
        return None
    total = Counter(counts)
    for source in range(1, node.node_count):
        for value, count in _unpack_counts(node.recv(source)):
            total[value] += count
    best = _best(total.items())
    return None if best is None else best[0]


def _mix(value: int, salt: int) -> int:
    """Scramble 32 bits, so that patterns in the values do not overload one node or bucket."""
    x = (value ^ salt) & 0xFFFFFFFF
    x = x * 0x9E3779B1 & 0xFFFFFFFF
    x ^= x >> 15
    x = x * 0x85EBCA77 & 0xFFFFFFFF
    return x ^ x >> 13


def _better_entry(left: bytes, right: bytes) -> bytes:
    best = _best(_unpack_counts(left) + _unpack_counts(right))
    return b"" if best is None else _pack_counts([best])


def global_mode(node: Node, counts: Mapping[int, int]) -> int | None:
    """Return the global mode on node 0, with less network time than `first_mode` on large inputs.

    The arguments, the tie rule, the None results and the errors are the same as in `first_mode`.
    """
    _check_counts(counts)
    return _mode_by_owner(node, counts, lambda value: _mix(value, 0) % node.node_count)


def _mode_by_owner(
    node: Node, counts: Mapping[int, int], owner_of: Callable[[int], int]
) -> int | None:
    """Send every entry to the owner of its value, and let the owners' winners compete."""
    me, p = node.node_id, node.node_count
    parts: list[list[tuple[int, int]]] = [[] for _ in range(p)]
    for value, count in counts.items():
        parts[owner_of(value)].append((value, count))

    # Every value has one owner. After the exchange the owner holds its complete global count.
    owned = Counter(dict(parts[me]))
    for step in range(1, p):  # in each step every node sends once and receives once
        target, source = (me + step) % p, (me - step) % p
        node.send(target, _pack_counts(parts[target]))
        for value, count in _unpack_counts(node.recv(source)):
            owned[value] += count

    # Counts are complete, so one winner per owner is enough.
    best = _best(owned.items())
    winner = _reduce(node, b"" if best is None else _pack_counts([best]), _better_entry)
    return _unpack_counts(winner)[0][0] if winner else None


# --------------------------------------------------------------------------- median

_LEFT, _RIGHT, _GATHER = b"\0", b"\1", b"\2"


def _narrow(
    node: Node, keys: Sequence[int], before: Sequence[int], max_width: int, gather_budget: int
) -> tuple[int, int] | None:
    """Shrink a range that holds the lower median until hi - lo <= max_width.

    `keys` are this node's sorted distinct non-negative integers, and before[i] is the number of
    local elements with a key smaller than keys[i] (with one extra item for the total).
    Node 0 returns (lo, hi), or None when there is no data.
    """

    def merge_stats(left: bytes, right: bytes) -> bytes:
        a, b = _unpack_numbers(left), _unpack_numbers(right)
        if not a or not b:
            return left or right
        return _pack_numbers((a[0] + b[0], min(a[1], b[1]), max(a[2], b[2])))

    stats = _reduce(node, _pack_numbers((before[-1], keys[0], keys[-1])) if keys else b"", merge_stats)
    total = rank = 0
    if stats:
        total, lowest, highest = _unpack_numbers(stats)
        rank = (total + 1) // 2  # 1-based rank of the lower median
        stats = _pack_numbers((lowest, highest))
    limits = _unpack_numbers(_broadcast(node, stats))
    if not limits:
        return None
    lo, hi = limits

    # Every node keeps the same lo and hi, so the guess itself never travels.
    while hi - lo > max_width:
        key_bytes = ((hi - lo).bit_length() + 7) // 8
        if gather_budget:
            gather = node.node_id == 0 and total * key_bytes <= gather_budget
            if _broadcast(node, _GATHER if gather else _LEFT) == _GATHER:
                found = _gather_and_pick(node, keys, before, lo, hi, key_bytes, rank)
                return None if found is None else (found, found)
        mid = (lo + hi) // 2
        here = before[bisect_right(keys, mid)] - before[bisect_left(keys, lo)]
        reply = _reduce(node, _pack_numbers((here,)), _add_vectors)
        verdict = None
        if reply is not None:
            in_left = _unpack_numbers(reply)[0]
            if in_left >= rank:
                verdict, total = _LEFT, in_left
            else:
                verdict, total, rank = _RIGHT, total - in_left, rank - in_left
        if _broadcast(node, verdict) == _LEFT:
            hi = mid
        else:
            lo = mid + 1
    return (lo, hi) if node.node_id == 0 else None


def _gather_and_pick(
    node: Node, keys: Sequence[int], before: Sequence[int], lo: int, hi: int, key_bytes: int, rank: int
) -> int | None:
    """Send every element in [lo, hi] to node 0, which returns the one with the given rank."""
    first, last = bisect_left(keys, lo), bisect_right(keys, hi)
    survivors = [keys[i] - lo for i in range(first, last) for _ in range(before[i + 1] - before[i])]
    if node.node_id:
        node.send(0, b"".join(x.to_bytes(key_bytes, "little") for x in survivors))
        return None
    for source in range(1, node.node_count):
        payload = node.recv(source)
        survivors += (
            int.from_bytes(payload[i : i + key_bytes], "little")
            for i in range(0, len(payload), key_bytes)
        )
    return lo + sorted(survivors)[rank - 1]


def _sorted_with_ranks(counts: Mapping[int, int]) -> tuple[list[int], list[int]]:
    keys = sorted(counts)
    return keys, list(accumulate((counts[key] for key in keys), initial=0))


def global_median(node: Node, counts: Mapping[int, int]) -> int | None:
    """Return the global median on node 0: the element of rank ceil(N / 2) in sorted order.

    `counts` maps each value in this node's shard to its local count. Node 0 returns None when
    there is no data, and other nodes return None. Errors are the same as in `first_mode`.
    """
    found = median_interval(node, counts, 0)
    return None if found is None else found[0]


def mode_and_median(node: Node) -> tuple[int, int] | None:
    """Read the shard once and return (global mode, global median) on node 0.

    Node 0 returns None when there is no data, and other nodes return None.
    """
    counts = read_counts(node)
    mode = global_mode(node, counts)
    median = global_median(node, counts)
    return None if mode is None or median is None else (mode, median)


# --------------------------------------------------------------------------- variants


def mode_with_plain_recv(
    worker_id: int,
    worker_num: int,
    values: Iterable[int],
    send: Callable[[int, Any], None],
    recv: Callable[[], Any],
) -> int | None:
    """Return the global mode on worker 0 and None on the others, in the smaller harness.

    `send(worker_id, data)` queues any Python object. `recv()` blocks and returns the next object
    from any sender, without saying who sent it. There is no barrier. Objects from one sender
    keep their order, and objects from different senders can arrive in any order. The smallest
    value wins a tie. Worker 0 returns None when there is no data. Raise ValueError when
    worker_num < 1 or worker_id is outside 0 to worker_num - 1.
    """
    if worker_num < 1 or not 0 <= worker_id < worker_num:
        raise ValueError("worker_id must be in the range 0 to worker_num - 1")
    parts: list[list[tuple[int, int]]] = [[] for _ in range(worker_num)]
    for value, count in Counter(values).items():
        parts[value % worker_num].append((value, count))
    for target in range(worker_num):
        if target != worker_id:
            send(target, ("part", parts[target]))  # an empty part still says "I am done"

    owned = Counter(dict(parts[worker_id]))
    winners: list[tuple[int, int]] = []
    parts_left = worker_num - 1
    winners_left = worker_num - 1 if worker_id == 0 else 0

    def take_one() -> None:
        # A fast worker's winner can reach worker 0 before a slow worker's part does.
        nonlocal parts_left, winners_left
        kind, entries = recv()
        if kind == "part":
            parts_left -= 1
            for value, count in entries:
                owned[value] += count
        else:
            winners_left -= 1
            winners.extend(entries)

    while parts_left:
        take_one()
    best = _best(owned.items())
    mine = [] if best is None else [best]
    if worker_id:
        send(0, ("winner", mine))
        return None
    while winners_left:
        take_one()
    overall = _best(winners + mine)
    return None if overall is None else overall[0]


def skewed_mode(node: Node, counts: Mapping[int, int], summary_size: int = 256) -> int | None:
    """Return the global mode on node 0, with little network time when a few values dominate.

    The arguments, the tie rule, the None results and the errors are the same as in `first_mode`.
    summary_size may change the cost but not the answer, and all nodes pass the same one.
    Raise ValueError when summary_size < 1.
    """
    if summary_size < 1:
        raise ValueError("summary_size must be positive")
    _check_counts(counts)

    # 1. Bucket totals are upper bounds: no value occurs more often than its whole bucket.
    histogram = [0] * summary_size
    for value, count in counts.items():
        histogram[_mix(value, 1) % summary_size] += count
    totals = _reduce(node, _pack_numbers(histogram), _add_vectors)

    # 2. Exact counts of each node's local winner give a lower bound on the best count.
    local = _best(counts.items())
    named = _reduce(
        node,
        b"" if local is None else _pack_counts([(local[0], 1)]),
        lambda a, b: _pack_counts(dict(_unpack_counts(a) + _unpack_counts(b)).items()),
    )
    candidates = [value for value, _ in _unpack_counts(_broadcast(node, named))]
    exact = _reduce(node, _pack_numbers(counts.get(v, 0) for v in candidates), _add_vectors)

    # 3. A bucket below the lower bound cannot hold the mode. Equal buckets stay, for ties.
    mask = None
    if node.node_id == 0:
        assert totals is not None and exact is not None
        floor = max(_unpack_numbers(exact), default=1)
        bits = sum(1 << i for i, total in enumerate(_unpack_numbers(totals)) if total >= floor)
        mask = bits.to_bytes((summary_size + 7) // 8, "little")
    alive = int.from_bytes(_broadcast(node, mask), "little")

    # 4. Only entries in surviving buckets travel.
    return global_mode(
        node, {v: c for v, c in counts.items() if alive >> _mix(v, 1) % summary_size & 1}
    )


def uneven_mode(node: Node, counts: Mapping[int, int]) -> int | None:
    """Return the global mode on node 0, with less network time when one node holds most data.

    The arguments, the tie rule, the None results and the errors are the same as in `first_mode`.
    """
    _check_counts(counts)
    p = node.node_count
    sizes = _reduce(
        node, _pack_numbers(len(counts) if i == node.node_id else 0 for i in range(p)), _add_vectors
    )
    choice = None
    if sizes is not None:
        table = _unpack_numbers(sizes)
        total, largest = sum(table), max(table)
        # Busy entries on the busiest node: even owners, or the largest node owning everything.
        even = max(size * (p - 1) + (total - size) for size in table) / p
        choice = _pack_numbers((table.index(largest) if total - largest < even else p,))
    owner = _unpack_numbers(_broadcast(node, choice))[0]
    if owner == p:
        return global_mode(node, counts)
    return _mode_by_owner(node, counts, lambda value: owner)


def median_interval(
    node: Node, counts: Mapping[int, int], max_width: int
) -> tuple[int, int] | None:
    """Return (lo, hi) on node 0 with lo <= global median <= hi and hi - lo <= max_width.

    A larger max_width must not cost more network time. Node 0 returns None when there is no
    data, and other nodes return None. The median is the element of rank ceil(N / 2) in sorted
    order. Raise ValueError when max_width < 0 or when counts is invalid as in `first_mode`.
    """
    if max_width < 0:
        raise ValueError("max_width must not be negative")
    _check_counts(counts)
    keys, before = _sorted_with_ranks({v - MIN_VALUE: c for v, c in counts.items()})
    found = _narrow(node, keys, before, max_width, 0)
    return None if found is None else (found[0] + MIN_VALUE, found[1] + MIN_VALUE)


def _float_to_key(value: float) -> int:
    """Map a float to an unsigned 64-bit integer that sorts in the same order."""
    if math.isnan(value):
        raise ValueError("NaN has no place in a sorted order")
    bits = int.from_bytes(struct.pack(">d", value + 0.0), "big")  # -0.0 + 0.0 is 0.0
    return bits ^ (2**64 - 1) if bits >> 63 else bits | 1 << 63


def _key_to_float(key: int) -> float:
    bits = key ^ 1 << 63 if key >> 63 else key ^ (2**64 - 1)
    return struct.unpack(">d", bits.to_bytes(8, "big"))[0]


def float_median(node: Node, values: Iterable[float], element_budget: int = 0) -> float | None:
    """Return the exact global median of 64-bit floats on node 0, by the rank rule in question.md.

    `values` holds this node's floats. element_budget is the largest number of payload bytes that
    may ever be spent on sending data elements themselves, summed over all nodes, and 0 forbids
    it. Totals and control messages do not count. All nodes pass the same budget. Infinities are
    allowed and -0.0 counts as 0.0. Node 0 returns None when there is no data, and other nodes
    return None. Raise ValueError for NaN or a negative budget.
    """
    if element_budget < 0:
        raise ValueError("element_budget must not be negative")
    keys, before = _sorted_with_ranks(Counter(map(_float_to_key, values)))
    found = _narrow(node, keys, before, 0, element_budget)
    return None if found is None else _key_to_float(found[0])
