"""Pack (prompt, answer) token pairs into fixed-length training rows."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

Pair = Tuple[Sequence[int], Sequence[int]]


@dataclass
class PackedRow:
    """One training row. Every list except pair_indices has seq_len entries."""

    input_ids: List[int]
    loss_mask: List[int]
    position_ids: List[int]
    segment_ids: List[int]
    pair_indices: List[int]
    fill: int


@dataclass
class PackedBatch:
    """The rows, the indices of pairs that are too long, and unplaced pairs."""

    rows: List[PackedRow]
    dropped: List[int] = field(default_factory=list)
    leftover: List[int] = field(default_factory=list)


# ---------------------------------------------------------------- validation


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_positive(name: str, value: int) -> None:
    if not _is_int(value) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _check_ids(name: str, ids: Sequence[int]) -> None:
    for token in ids:
        if not _is_int(token) or token < 0:
            raise ValueError(f"{name} must hold integers of 0 or more")


def _check_pair(prompt: Sequence[int], answer: Sequence[int]) -> None:
    _check_ids("prompt", prompt)
    _check_ids("answer", answer)
    if len(answer) == 0:
        raise ValueError("answer must hold at least one token")


# ------------------------------------------------------------------ planning


class _RoomTree:
    """Max tree over the free room of rows 0..n-1, all empty at the start."""

    def __init__(self, n: int, seq_len: int) -> None:
        self.size = 1
        while self.size < n:
            self.size *= 2
        self.room = [seq_len] * (2 * self.size)

    def place(self, length: int) -> int:
        """Put length tokens in the lowest row with room and return the row."""
        node = 1
        while node < self.size:
            node *= 2  # Try the left half first, because it has lower rows.
            if self.room[node] < length:
                node += 1
        row = node - self.size
        self.room[node] -= length
        node //= 2
        while node:
            self.room[node] = max(self.room[2 * node], self.room[2 * node + 1])
            node //= 2
        return row


def _plan_lowest_row(order: List[int], lengths: List[int], seq_len: int) -> List[List[int]]:
    """Plan 1. n rows are enough for n pairs, so a row with room exists."""
    if not order:
        return []
    tree = _RoomTree(len(order), seq_len)
    plan: List[List[int]] = []
    for index in order:
        row = tree.place(lengths[index])
        if row == len(plan):
            plan.append([])
        plan[row].append(index)
    return plan


def _plan_emptiest_row(
    order: List[int], lengths: List[int], seq_len: int, num_rows: int
) -> Tuple[List[List[int]], List[int]]:
    """Plan 2. Also returns the pairs that did not fit in the emptiest row."""
    plan: List[List[int]] = [[] for _ in range(num_rows)]
    heap = [(0, row) for row in range(num_rows)]  # (fill, row) is a valid heap.
    unplaced: List[int] = []
    for index in order:
        fill, row = heap[0]
        if fill + lengths[index] > seq_len:
            unplaced.append(index)  # The emptiest row has the most room.
            continue
        plan[row].append(index)
        heapq.heapreplace(heap, (fill + lengths[index], row))
    return plan, unplaced


def _gap(plan: List[List[int]], lengths: List[int]) -> int:
    fills = [sum(lengths[i] for i in row) for row in plan]
    return max(fills) - min(fills)


def _prepare(
    pairs: Sequence[Pair], seq_len: int, pad_id: int
) -> Tuple[List[int], List[int], List[int]]:
    """Validate, then return (lengths, usable indices longest first, dropped)."""
    _check_positive("seq_len", seq_len)
    _check_ids("pad_id", [pad_id])
    lengths = []
    for prompt, answer in pairs:
        _check_pair(prompt, answer)
        lengths.append(len(prompt) + len(answer))
    dropped = [i for i, n in enumerate(lengths) if n > seq_len]
    usable = [i for i, n in enumerate(lengths) if n <= seq_len]
    usable.sort(key=lambda i: -lengths[i])  # Stable, so ties keep input order.
    return lengths, usable, dropped


def _build_row(members: List[Tuple[int, Pair]], seq_len: int, pad_id: int) -> PackedRow:
    """Write the tokens and the per-token fields of one row."""
    ids: List[int] = []
    mask: List[int] = []
    positions: List[int] = []
    segments: List[int] = []
    for segment, (_, (prompt, answer)) in enumerate(members, start=1):
        length = len(prompt) + len(answer)
        ids.extend(prompt)
        ids.extend(answer)
        mask.extend([0] * len(prompt) + [1] * len(answer))
        positions.extend(range(length))
        segments.extend([segment] * length)
    fill = len(ids)
    padding = seq_len - fill
    return PackedRow(
        input_ids=ids + [pad_id] * padding,
        loss_mask=mask + [0] * padding,
        position_ids=positions + [0] * padding,
        segment_ids=segments + [0] * padding,
        pair_indices=[index for index, _ in members],
        fill=fill,
    )


def _build_rows(
    plan: List[List[int]], pairs: Sequence[Pair], seq_len: int, pad_id: int
) -> List[PackedRow]:
    return [_build_row([(i, pairs[i]) for i in row], seq_len, pad_id) for row in plan]


# ---------------------------------------------------------------- public API


def pack_pairs(pairs: Sequence[Pair], seq_len: int, pad_id: int = 0) -> PackedBatch:
    """Return the packed rows chosen by the five placement rules in the question.

    Pairs longer than seq_len are listed in dropped. Raise ValueError for bad
    input, which includes an empty answer.
    """
    lengths, order, dropped = _prepare(pairs, seq_len, pad_id)
    plan = _plan_lowest_row(order, lengths, seq_len)
    if plan:
        even, unplaced = _plan_emptiest_row(order, lengths, seq_len, len(plan))
        if not unplaced and _gap(even, lengths) < _gap(plan, lengths):
            plan = even
    return PackedBatch(_build_rows(plan, pairs, seq_len, pad_id), dropped)


def pack_into_rows(
    pairs: Sequence[Pair], seq_len: int, num_rows: int, pad_id: int = 0
) -> PackedBatch:
    """Return exactly num_rows rows, filled by the rule of Variant 1.

    Pairs longer than seq_len are listed in dropped. Other pairs that found no
    room are listed in leftover. Raise ValueError for bad input.
    """
    _check_positive("num_rows", num_rows)
    lengths, order, dropped = _prepare(pairs, seq_len, pad_id)
    plan, unplaced = _plan_emptiest_row(order, lengths, seq_len, num_rows)
    rows = _build_rows(plan, pairs, seq_len, pad_id)
    return PackedBatch(rows, dropped, sorted(unplaced))


def trim_prompt(
    prompt: Sequence[int], answer: Sequence[int], seq_len: int
) -> Optional[Tuple[List[int], List[int]]]:
    """Return (prompt, answer) cut to seq_len tokens, or None if not allowed.

    The answer stays whole and the end of the prompt is kept. A prompt that had
    tokens must keep at least one. Raise ValueError for bad input.
    """
    _check_positive("seq_len", seq_len)
    _check_pair(prompt, answer)
    room = seq_len - len(answer)
    if room < 0 or (room == 0 and len(prompt) > 0):
        return None
    # The start is clamped, so a short prompt is kept whole.
    start = max(0, len(prompt) - room)
    return list(prompt[start:]), list(answer)


def next_token_targets(row: PackedRow, ignore_id: int = -100) -> List[int]:
    """Return the training target of each position, or ignore_id for no target.

    Position t gets the token at t + 1 if that token is an answer token of the
    same pair.
    """
    n = len(row.input_ids)
    targets = [ignore_id] * n
    for t in range(n - 1):
        same_pair = row.segment_ids[t] == row.segment_ids[t + 1]
        if row.loss_mask[t + 1] == 1 and same_pair:
            targets[t] = row.input_ids[t + 1]
    return targets


def attention_allowed(segment_ids: Sequence[int]) -> List[List[bool]]:
    """Return a table whose entry [i][j] says if position i may look at j.

    Segment id 0 marks padding. Raise ValueError for a negative segment id.
    """
    _check_ids("segment_ids", segment_ids)
    n = len(segment_ids)
    return [
        [
            i == j or (j < i and segment_ids[i] != 0 and segment_ids[i] == segment_ids[j])
            for j in range(n)
        ]
        for i in range(n)
    ]


class StreamPacker:
    """Pack a stream of pairs while at most max_open rows are unfinished.

    The list dropped holds the indices of pairs longer than seq_len.
    """

    def __init__(self, seq_len: int, max_open: int, pad_id: int = 0) -> None:
        """Start with no open rows. Raise ValueError for bad input."""
        _check_positive("seq_len", seq_len)
        _check_positive("max_open", max_open)
        _check_ids("pad_id", [pad_id])
        self.dropped: List[int] = []
        self._seq_len = seq_len
        self._max_open = max_open
        self._pad_id = pad_id
        self._next_index = 0
        # Each open row is [fill, members]. The list stays in opening order.
        self._open: List[list] = []

    def add(self, prompt: Sequence[int], answer: Sequence[int]) -> List[PackedRow]:
        """Take one pair and return the rows that this call finished, in order."""
        _check_pair(prompt, answer)
        index = self._next_index
        self._next_index += 1
        length = len(prompt) + len(answer)
        if length > self._seq_len:
            self.dropped.append(index)
            return []
        finished: List[PackedRow] = []
        fitting = [r for r in self._open if r[0] + length <= self._seq_len]
        if fitting:
            target = max(fitting, key=lambda r: r[0])  # max keeps the first tie.
        else:
            if len(self._open) == self._max_open:
                finished.append(self._finish(max(self._open, key=lambda r: r[0])))
            target = [0, []]
            self._open.append(target)
        target[0] += length
        # Copy the tokens, so a caller may reuse its buffers.
        target[1].append((index, (list(prompt), list(answer))))
        if target[0] == self._seq_len:
            finished.append(self._finish(target))
        return finished

    def flush(self) -> List[PackedRow]:
        """Finish all open rows and return them in the order they were opened."""
        rows = [_build_row(r[1], self._seq_len, self._pad_id) for r in self._open]
        self._open = []
        return rows

    def _finish(self, row: list) -> PackedRow:
        self._open = [r for r in self._open if r is not row]
        return _build_row(row[1], self._seq_len, self._pad_id)
