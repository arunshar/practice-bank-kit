"""Sort data that is split across nodes, with little network traffic and similar shard sizes.

Every function that takes a `node` is run by all nodes at the same time, each with its own data.
"""

from __future__ import annotations

import heapq
import os
import tempfile
from bisect import bisect_left, bisect_right
from itertools import islice
from typing import Any, Callable, Iterable, Iterator, Protocol, Sequence


class Node(Protocol):
    """What one node offers. The test harness supplies the real object."""

    node_id: int
    node_count: int

    def send(self, target: int, payload: list) -> None:
        """Queue a list for another node and return without waiting for the receiver."""
        ...

    def recv(self, source: int) -> list:
        """Block until the next list from node source arrives, and return it."""
        ...


# A larger number gives more even shards and more sample traffic. See solution.md for the bound.
_SAMPLES_PER_SPLIT = 4
# Every open run needs its own read buffer, so both numbers count against the memory limit.
_MAX_OPEN_FILES = 16
_FILE_BUFFER_BYTES = 8192


# --------------------------------------------------------------------------- helpers


def _identity(value: Any) -> Any:
    return value


def _check_keys(keys: Iterable[Any]) -> None:
    for key in keys:
        if key != key:  # only NaN differs from itself
            raise ValueError("NaN cannot be sorted")


def _gather(node: Node, payload: list) -> list[list] | None:
    """Node 0 gets one payload per node, in node order. Every other node gets None."""
    if node.node_id:
        node.send(0, payload)
        return None
    return [payload] + [node.recv(source) for source in range(1, node.node_count)]


def _broadcast(node: Node, payload: list | None) -> list:
    """Every node gets the payload of node 0."""
    if node.node_id:
        return node.recv(0)
    assert payload is not None
    for target in range(1, node.node_count):
        node.send(target, payload)
    return payload


def _exchange(node: Node, parts: list[list]) -> list[list]:
    """Send parts[t] to every node t, and return what each node sent here, in node order."""
    me, p = node.node_id, node.node_count
    received: list[list] = [[] for _ in range(p)]
    received[me] = parts[me]  # local data does not use the network
    for step in range(1, p):  # in each step a node sends to one node and hears from one node
        target, source = (me + step) % p, (me - step) % p
        node.send(target, parts[target])
        received[source] = node.recv(source)
    return received


def _even_starts(total: int, p: int) -> list[int]:
    """p + 1 boundaries that cut `total` items into p parts, with the larger parts first."""
    base, extra = divmod(total, p)
    return [k * base + min(k, extra) for k in range(p + 1)]


# --------------------------------------------------------------------------- simple version


def gather_sort(node: Node, values: Sequence[Any]) -> list[Any]:
    """Return this node's final shard, after node 0 collects and sorts all the data.

    The shards are sorted and in node order. Their sizes differ by at most one, and the first
    nodes get the extra values. Raise ValueError when a value is NaN.
    """
    _check_keys(values)
    shards = _gather(node, list(values))
    if shards is None:
        return node.recv(0)
    everything = sorted(value for shard in shards for value in shard)
    starts = _even_starts(len(everything), node.node_count)
    for target in range(1, node.node_count):
        node.send(target, everything[starts[target] : starts[target + 1]])
    return everything[: starts[1]]


# --------------------------------------------------------------------------- main solution


def distributed_sort(node: Node, values: Sequence[Any]) -> list[Any]:
    """Return this node's final shard, without collecting the data on one node.

    The shards are sorted and in node order. No shard holds more than 1.5 * N / p + 1 values, for
    N values on p nodes. Raise ValueError when a value is NaN.
    """
    return sort_records(node, values, _identity)


# --------------------------------------------------------------------------- variants


def exact_sort(node: Node, values: Sequence[Any]) -> list[Any]:
    """Return this node's final shard when the sizes must differ by at most one.

    The shards are sorted and in node order, and the first nodes get the extra values. Raise
    ValueError when a value is NaN.
    """
    shard = distributed_sort(node, values)
    p = node.node_count
    sizes = _gather(node, [len(shard)])
    table = _broadcast(node, None if sizes is None else [size for [size] in sizes])

    # The shard covers global ranks first .. first + len(shard) - 1. Each rank has a known home.
    first = sum(table[: node.node_id])
    starts = [min(max(s - first, 0), len(shard)) for s in _even_starts(sum(table), p)]
    parts = [shard[starts[k] : starts[k + 1]] for k in range(p)]
    # Lower nodes held smaller values, so joining in node order is already sorted.
    return [value for part in _exchange(node, parts) for value in part]


def sort_records(node: Node, records: Sequence[Any], key: Callable[[Any], Any]) -> list[Any]:
    """Return this node's final shard of records, sorted by key(record).

    Records with equal keys keep their starting order: first by node, then by position. The size
    limit is the one of `distributed_sort`. Raise ValueError when a key is NaN.
    """
    _check_keys(map(key, records))
    me, p = node.node_id, node.node_count

    # 1. Sort locally. The triple (key, node, position) is now a unique name for each record, and
    #    it orders equal keys too. That is why a run of equal keys can be cut anywhere.
    local = sorted(records, key=key)
    if p == 1:
        return local
    keys = [key(record) for record in local]

    # 2. Agree on how far apart the samples are. Every node uses the same stride.
    sizes = _gather(node, [len(local)])
    stride = None
    if sizes is not None:
        total = sum(size for [size] in sizes)
        stride = [max(1, total // (_SAMPLES_PER_SPLIT * p * p))]
    [stride] = _broadcast(node, stride)

    # 3. Each sample closes a block of `stride` local records, so it stands for that many records.
    samples = _gather(node, [(keys[i], me, i) for i in range(stride - 1, len(keys), stride)])
    splitters = None
    if samples is not None:
        ordered = sorted(sample for part in samples for sample in part)
        # Splitter k is the last sample that belongs to nodes 0..k-1. None means "nothing yet".
        ends = [k * len(ordered) // p for k in range(1, p)]
        splitters = [ordered[end - 1] if end else None for end in ends]
    splitters = _broadcast(node, splitters)

    # 4. Cut the local shard after every record that is at or below each splitter.
    cuts = [0] + [_records_up_to(keys, me, splitter) for splitter in splitters] + [len(local)]
    parts = [local[cuts[k] : cuts[k + 1]] for k in range(p)]

    # 5. Move each record once, then merge p sorted runs. The merge keeps node order on ties.
    return list(heapq.merge(*_exchange(node, parts), key=key))


def _records_up_to(keys: list[Any], me: int, splitter: tuple[Any, int, int] | None) -> int:
    """How many local records have a triple (key, node, position) at or below the splitter."""
    if splitter is None:
        return 0
    split_key, split_node, split_position = splitter
    if me < split_node:
        return bisect_right(keys, split_key)  # equal keys on earlier nodes come first
    if me > split_node:
        return bisect_left(keys, split_key)  # equal keys on later nodes come after
    return split_position + 1


def is_globally_sorted(node: Node, shard: Sequence[Any]) -> bool:
    """Return True on every node when the shards are sorted and in node order, else False.

    Empty shards may appear anywhere and do not break the order.
    """
    in_order = all(not shard[i + 1] < shard[i] for i in range(len(shard) - 1))
    ends = [shard[0], shard[-1]] if len(shard) else []
    reports = _gather(node, [in_order, *ends])
    verdict = None
    if reports is not None:
        good = all(report[0] for report in reports)
        edges = [report[1:] for report in reports if len(report) > 1]  # skip empty shards
        good = good and all(not b[0] < a[1] for a, b in zip(edges, edges[1:]))
        verdict = [good]
    return _broadcast(node, verdict)[0]


def external_sort(
    values: Iterable[int], memory_items: int, folder: str | None = None
) -> Iterator[int]:
    """Return an iterator over the integers in sorted order, using little memory.

    About memory_items integers are in memory at a time. Temporary files go inside `folder`, or
    the system default, and they are gone when the iterator is finished or closed. Raise
    ValueError when memory_items < 2, and while iterating when a value is not an integer.
    """
    if memory_items < 2:
        raise ValueError("memory_items must be at least 2")
    return _external_sort(values, memory_items, folder)


def _external_sort(values: Iterable[int], memory_items: int, folder: str | None) -> Iterator[int]:
    fan_in = min(memory_items, _MAX_OPEN_FILES)
    with tempfile.TemporaryDirectory(dir=folder) as work:
        # Write sorted runs that each fit in memory.
        runs: list[str] = []
        source = iter(values)
        while chunk := list(islice(source, memory_items)):
            if not all(isinstance(value, int) for value in chunk):
                raise ValueError("values must be integers")
            chunk.sort()
            runs.append(_write_run(chunk, work, f"run-{len(runs)}"))

        # Merge in passes until one last merge can open every run at once.
        level = 0
        while len(runs) > fan_in:
            level += 1
            merged = []
            for i in range(0, len(runs), fan_in):
                group = runs[i : i + fan_in]
                merged.append(_write_run(_merge_runs(group), work, f"pass-{level}-{i}"))
                for path in group:
                    os.remove(path)
            runs = merged
        yield from _merge_runs(runs)


def _write_run(values: Iterable[int], work: str, name: str) -> str:
    # Python limits the length of decimal text for huge integers, but not of hexadecimal text.
    path = os.path.join(work, name)
    with open(path, "w", _FILE_BUFFER_BYTES, encoding="ascii") as file:
        file.writelines(f"{value:x}\n" for value in values)
    return path


def _parse(line: str) -> int:
    return int(line, 16)


def _merge_runs(paths: list[str]) -> Iterator[int]:
    files = []
    try:
        for path in paths:
            files.append(open(path, "r", _FILE_BUFFER_BYTES, encoding="ascii"))
        yield from heapq.merge(*(map(_parse, file) for file in files))
    finally:
        for file in files:
            file.close()
