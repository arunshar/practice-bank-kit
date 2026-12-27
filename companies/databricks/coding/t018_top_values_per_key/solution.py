"""t018: the K largest values for each key, computed as a MapReduce job."""

import heapq
import sqlite3
import zlib
from collections import defaultdict
from itertools import chain
from typing import Any, Dict, Iterable, List, Sequence, Set, Tuple, Union

Number = Union[int, float]
Record = Tuple[str, Number]
ScoredItem = Tuple[Number, str]


# ---------- input checks ----------

def _check_count(name: str, value: int, smallest: int) -> None:
    """Raise ValueError unless value is a plain integer >= smallest."""
    if type(value) is not int or value < smallest:  # type() rejects bool
        raise ValueError(f"{name} must be an integer of at least {smallest}")


def _check_number(value: Any) -> None:
    """Raise ValueError unless value is an int or a float with a clear order."""
    if type(value) not in (int, float) or value != value:  # NaN != NaN
        raise ValueError(f"not a comparable number: {value!r}")


def _check_fields(record: Any, size: int) -> None:
    """Raise ValueError unless record has size fields and a string key."""
    if not isinstance(record, (tuple, list)) or len(record) != size:
        raise ValueError(f"a record needs {size} fields: {record!r}")
    if not isinstance(record[0], str):
        raise ValueError(f"a key must be a string: {record[0]!r}")


def _offer(heap: List[Any], entry: Any, k: int) -> None:
    """Add entry to a min-heap that holds the k largest entries so far."""
    if len(heap) < k:
        heapq.heappush(heap, entry)
    elif entry > heap[0]:  # heap[0] is the weakest entry still kept
        heapq.heapreplace(heap, entry)


# ---------- base problem ----------

def map_split(records: Iterable[Record], k: int) -> List[Record]:
    """Return the (key, value) records that one split sends to the reducers.

    Leave out every record that the final answer cannot need, whatever the
    other splits hold. Equal values are separate records. Any order is fine.
    records may be an iterator that can be read only once.
    Raise ValueError for a k below 1 or a bad record.
    """
    _check_count("k", k, 1)
    heaps: Dict[str, List[Number]] = defaultdict(list)
    for record in records:
        _check_fields(record, 2)
        key, value = record
        _check_number(value)
        _offer(heaps[key], value, k)
    return [(key, value) for key, heap in heaps.items() for value in heap]


def partition_for(key: str, num_reducers: int) -> int:
    """Return the number of the reducer that owns key, from 0 upward.

    The result is below num_reducers. The same arguments give the same result
    in every process and on every machine.
    Raise ValueError for a key that is not a string or num_reducers below 1.
    """
    _check_count("num_reducers", num_reducers, 1)
    if not isinstance(key, str):
        raise ValueError(f"a key must be a string: {key!r}")
    # The built-in hash() of a string changes from one process to the next.
    return zlib.crc32(key.encode("utf-8", "surrogatepass")) % num_reducers


def reduce_key(values: Iterable[Number], k: int) -> List[Number]:
    """Return the k largest values, from largest to smallest.

    Equal values take separate places. Return all values when there are
    fewer than k. values may be in any order and may be read only once.
    Raise ValueError for a k below 1 or a bad value.
    """
    _check_count("k", k, 1)
    heap: List[Number] = []
    for value in values:
        _check_number(value)
        _offer(heap, value, k)
    return sorted(heap, reverse=True)


def top_k_per_key(
    splits: Iterable[Iterable[Record]], k: int, num_reducers: int = 1
) -> Dict[str, List[Number]]:
    """Return each key's k largest values over all splits, largest first.

    Equal values take separate places. A key with fewer than k values gets all
    of them. num_reducers does not change the answer.
    Raise ValueError for k or num_reducers below 1, or a bad record.
    """
    _check_count("k", k, 1)
    _check_count("num_reducers", num_reducers, 1)

    # Shuffle: reducer r receives inboxes[r], grouped by key.
    inboxes: List[Dict[str, List[Number]]] = [
        defaultdict(list) for _ in range(num_reducers)
    ]
    for records in splits:  # each pass is one independent map task
        for key, value in map_split(records, k):
            inboxes[partition_for(key, num_reducers)][key].append(value)

    answer: Dict[str, List[Number]] = {}
    for inbox in inboxes:  # each pass is one independent reduce task
        for key, values in inbox.items():
            answer[key] = reduce_key(values, k)
    return answer


# ---------- variant 1: distinct values ----------

class _DistinctTop:
    """Holds the k largest different values offered so far."""

    __slots__ = ("heap", "kept")

    def __init__(self) -> None:
        self.heap: List[Number] = []
        self.kept: Set[Number] = set()  # always the same values as heap

    def offer(self, value: Number, k: int) -> None:
        """Add value unless it is a repeat or too small."""
        if value in self.kept:
            return
        if len(self.heap) < k:
            heapq.heappush(self.heap, value)
            self.kept.add(value)
        elif value > self.heap[0]:
            # The removed value can never re-enter, so this only bounds memory.
            self.kept.remove(heapq.heapreplace(self.heap, value))
            self.kept.add(value)


def top_k_distinct_per_key(
    splits: Iterable[Iterable[Record]], k: int
) -> Dict[str, List[Number]]:
    """Return each key's k largest different values, largest first.

    A value counts once per key, even when several splits hold it.
    A key with fewer than k different values gets all of them.
    Raise ValueError for a k below 1 or a bad record.
    """
    _check_count("k", k, 1)
    reducers: Dict[str, _DistinctTop] = defaultdict(_DistinctTop)
    for records in splits:
        local: Dict[str, _DistinctTop] = defaultdict(_DistinctTop)
        for record in records:
            _check_fields(record, 2)
            key, value = record
            _check_number(value)
            # Repeats must go before the cut to k. See the pitfalls in solution.md.
            local[key].offer(value, k)
        for key, top in local.items():
            for value in top.heap:
                reducers[key].offer(value, k)
    return {key: sorted(top.heap, reverse=True) for key, top in reducers.items()}


# ---------- variant 2: whole records with a tie rule ----------

class _ReversedText:
    """A string whose order is reversed, so a smaller string ranks higher."""

    __slots__ = ("text",)

    def __init__(self, text: str) -> None:
        self.text = text

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _ReversedText) and self.text == other.text

    def __lt__(self, other: "_ReversedText") -> bool:
        return other.text < self.text


def top_k_items_per_key(
    splits: Iterable[Iterable[Tuple[str, Number, str]]], k: int
) -> Dict[str, List[ScoredItem]]:
    """Return each key's k best (score, item) pairs, best first.

    Each input record is (key, score, item). A higher score is better. When
    scores are equal, the item that comes first in string order is better.
    Repeated records count separately.
    Raise ValueError for a k below 1 or a bad record.
    """
    _check_count("k", k, 1)
    reducers: Dict[str, List[Any]] = defaultdict(list)
    for records in splits:
        local: Dict[str, List[Any]] = defaultdict(list)
        for record in records:
            _check_fields(record, 3)
            key, score, item = record
            _check_number(score)
            if not isinstance(item, str):
                raise ValueError(f"an item must be a string: {item!r}")
            _offer(local[key], (score, _ReversedText(item)), k)
        for key, heap in local.items():
            for entry in heap:
                _offer(reducers[key], entry, k)
    return {
        key: [(score, item.text) for score, item in sorted(heap, reverse=True)]
        for key, heap in reducers.items()
    }


# ---------- variant 3: a limit on inputs per merge task ----------

def top_k_in_rounds(
    splits: Iterable[Iterable[Record]], k: int, fan_in: int
) -> Tuple[Dict[str, List[Number]], int]:
    """Return (answer, rounds) when a merge task reads at most fan_in inputs.

    answer is the same as in top_k_per_key. Every split gives one input, even
    an empty split. In each round, every task merges up to fan_in inputs into
    one, and as few tasks as possible run. rounds is the number of rounds
    until at most one input is left.
    Raise ValueError for k below 1, fan_in below 2, or a bad record.
    """
    _check_count("k", k, 1)
    _check_count("fan_in", fan_in, 2)
    level = [_group(map_split(records, k)) for records in splits]
    rounds = 0
    while len(level) > 1:
        level = [
            _merge(level[start:start + fan_in], k)
            for start in range(0, len(level), fan_in)
        ]
        rounds += 1
    # The last pass only orders the values when a single split had no merge.
    return (_merge(level, k), rounds)


def _group(records: Iterable[Record]) -> Dict[str, List[Number]]:
    grouped: Dict[str, List[Number]] = defaultdict(list)
    for key, value in records:
        grouped[key].append(value)
    return grouped


def _merge(
    parts: Sequence[Dict[str, List[Number]]], k: int
) -> Dict[str, List[Number]]:
    keys = set(chain.from_iterable(parts))
    return {
        key: reduce_key(
            chain.from_iterable(part.get(key, ()) for part in parts), k
        )
        for key in keys
    }


# ---------- variant 4: SQL ----------

_TOP_K_QUERY = """
SELECT k, v
FROM (
    SELECT k, v,
           ROW_NUMBER() OVER (PARTITION BY k ORDER BY v DESC) AS place
    FROM records
) AS ranked
WHERE place <= ?
ORDER BY k, place
"""


def top_k_with_sql(records: Iterable[Record], k: int) -> Dict[str, List[Number]]:
    """Return each key's k largest values, computed by one SQL query.

    The rules are those of top_k_per_key for a single split. Integers must
    also fit in 64 signed bits.
    Raise ValueError for a k below 1 or a bad record.
    """
    _check_count("k", k, 1)
    rows = []
    for record in records:
        _check_fields(record, 2)
        key, value = record
        _check_number(value)
        if type(value) is int and not -(2 ** 63) <= value < 2 ** 63:
            raise ValueError(f"integer does not fit in 64 bits: {value}")
        rows.append((key, value))
    k = min(k, 2 ** 63 - 1)  # the bound parameter has the same 64-bit limit

    connection = sqlite3.connect(":memory:")
    try:
        # v has no declared type, so integers and floats keep their own type.
        connection.execute("CREATE TABLE records (k TEXT NOT NULL, v NOT NULL)")
        connection.executemany("INSERT INTO records VALUES (?, ?)", rows)
        answer: Dict[str, List[Number]] = defaultdict(list)
        for key, value in connection.execute(_TOP_K_QUERY, (k,)):
            answer[key].append(value)
        return dict(answer)
    finally:
        connection.close()
