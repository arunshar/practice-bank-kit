"""Reference solution for k002: choose transactions for a block by fee and size."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cmp_to_key
from typing import Optional, Sequence


@dataclass(frozen=True)
class Transaction:
    """One pending transaction.

    tx_id is a non-empty string. fee is an integer of at least 0, and size is
    an integer of at least 1. parent_id names the transaction that must also be
    in the block, or it is None when there is no such transaction.
    """

    tx_id: str
    fee: int
    size: int
    parent_id: Optional[str] = None


def fill_block(transactions: Sequence[Transaction], capacity: int) -> list[str]:
    """Return the ids that enter the block, in the order they are added.

    The block takes the transaction with the highest fee per unit of size
    first. A tie goes to the smaller size, and then to the smaller id. A
    transaction that does not fit in the room left is skipped, and the block
    goes on to the next one. No transaction may name a parent here.

    Raise ValueError for invalid input.
    """
    _validate(transactions, capacity)
    if any(tx.parent_id is not None for tx in transactions):
        raise ValueError("fill_block accepts only transactions without a parent")

    # A rate never changes here, so one sort fixes the whole order.
    ordered = sorted(
        transactions,
        key=cmp_to_key(
            lambda a, b: _compare((a.fee, a.size, a.tx_id), (b.fee, b.size, b.tx_id))
        ),
    )
    chosen: list[str] = []
    room = capacity
    for tx in ordered:
        if tx.size <= room:
            chosen.append(tx.tx_id)
            room -= tx.size
    return chosen


def fill_block_with_parents(
    transactions: Sequence[Transaction], capacity: int
) -> list[str]:
    """Return the ids that enter the block, in the order they are added.

    The package of a transaction is the transaction itself plus every ancestor
    that is not in the block yet. Each step adds the package with the highest
    total fee per unit of total size among the packages that fit in the room
    left. A tie goes to the smaller total size, and then to the smaller id of
    the transaction that the package belongs to. Inside a package, a parent
    comes before its child. The steps stop when no package fits.

    Raise ValueError for invalid input, an unknown parent or a parent cycle.
    """
    _validate(transactions, capacity)
    pending = _parents_first(transactions)
    by_id = {tx.tx_id: tx for tx in transactions}
    in_block: set[str] = set()
    chosen: list[str] = []
    room = capacity

    while True:
        # package[id] = (fee, size) of the transaction and its missing ancestors.
        package: dict[str, tuple[int, int]] = {}
        still_pending: list[Transaction] = []
        best: Optional[tuple[int, int, str]] = None
        for tx in pending:
            if tx.tx_id in in_block:
                continue
            fee, size = tx.fee, tx.size
            if tx.parent_id is not None and tx.parent_id not in in_block:
                if tx.parent_id not in package:
                    continue  # The parent's package is too big, so this one is too.
                parent_fee, parent_size = package[tx.parent_id]
                fee += parent_fee
                size += parent_size
            if size > room:
                continue  # It can never fit later, so it leaves the pending list.
            package[tx.tx_id] = (fee, size)
            still_pending.append(tx)
            candidate = (fee, size, tx.tx_id)
            if best is None or _compare(candidate, best) < 0:
                best = candidate
        if best is None:
            return chosen

        # Climb from the winner to its highest missing ancestor, then reverse.
        climb: list[str] = []
        current: Optional[str] = best[2]
        while current is not None and current not in in_block:
            climb.append(current)
            current = by_id[current].parent_id
        climb.reverse()
        chosen.extend(climb)
        in_block.update(climb)
        room -= best[1]
        pending = still_pending


def best_possible_fee(transactions: Sequence[Transaction], capacity: int) -> int:
    """Return the largest total fee that any valid block can collect.

    A block is valid when its total size is at most capacity and it holds the
    parent of every transaction in it that names one.

    Raise ValueError for invalid input, an unknown parent or a parent cycle.
    """
    _validate(transactions, capacity)
    order = _parents_first(transactions)
    count = len(order)
    limit = min(capacity, sum(tx.size for tx in order))

    # after_subtree[i] is the first position after i and all its descendants.
    position = {tx.tx_id: i for i, tx in enumerate(order)}
    after_subtree = [i + 1 for i in range(count)]
    for i in range(count - 1, -1, -1):
        parent_id = order[i].parent_id
        if parent_id is not None:
            p = position[parent_id]
            after_subtree[p] = max(after_subtree[p], after_subtree[i])

    # best[i][c] is the best fee from positions i onward with room c, when the
    # parent of position i has already been settled.
    best: list[list[int]] = [[] for _ in range(count)] + [[0] * (limit + 1)]
    for i in range(count - 1, -1, -1):
        fee, size = order[i].fee, order[i].size
        take_next = best[i + 1]
        row = best[after_subtree[i]][:]  # Leaving i out drops its descendants.
        for c in range(size, limit + 1):
            with_it = fee + take_next[c - size]
            if with_it > row[c]:
                row[c] = with_it
        best[i] = row
    return best[0][limit]


def parse_transactions(text: str) -> list[Transaction]:
    """Return the transactions described by text, in line order.

    Each line holds an id, a fee, a size and an optional parent id, separated
    by spaces or tabs. Blank lines are ignored. Fees and sizes use only the
    ASCII digits 0 to 9. Raise ValueError for a malformed line. Checks that
    need the whole pool, such as an unknown parent, happen later.
    """
    result: list[Transaction] = []
    # str.split() and str.splitlines() also cut at other Unicode separators.
    for number, line in enumerate(re.split(r"\r?\n", text), start=1):
        line = line.strip(" \t")
        if not line:
            continue
        fields = re.split(r"[ \t]+", line)
        if len(fields) not in (3, 4):
            raise ValueError(f"line {number}: expected 3 or 4 fields")
        for field in fields[1:3]:
            if any(ch not in "0123456789" for ch in field):
                raise ValueError(f"line {number}: {field!r} is not a whole number")
        parent_id = fields[3] if len(fields) == 4 else None
        result.append(Transaction(fields[0], int(fields[1]), int(fields[2]), parent_id))
    return result


def _compare(a: tuple[int, int, str], b: tuple[int, int, str]) -> int:
    """Compare two (fee, size, id) triples. A negative result puts a first."""
    # a.fee / a.size > b.fee / b.size exactly when a.fee * b.size > b.fee * a.size,
    # because both sizes are positive. Integers avoid any rounding.
    left, right = a[0] * b[1], b[0] * a[1]
    if left != right:
        return -1 if left > right else 1
    if a[1:] == b[1:]:
        return 0
    return -1 if a[1:] < b[1:] else 1


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate(transactions: Sequence[Transaction], capacity: int) -> None:
    if not _is_int(capacity) or capacity < 0:
        raise ValueError("capacity must be an integer of at least 0")
    seen: set[str] = set()
    for tx in transactions:
        if not isinstance(tx.tx_id, str) or not tx.tx_id:
            raise ValueError("a transaction id must be a non-empty string")
        if tx.tx_id in seen:
            raise ValueError(f"duplicate transaction id {tx.tx_id!r}")
        seen.add(tx.tx_id)
        if not _is_int(tx.fee) or tx.fee < 0:
            raise ValueError(f"{tx.tx_id!r}: fee must be an integer of at least 0")
        if not _is_int(tx.size) or tx.size < 1:
            raise ValueError(f"{tx.tx_id!r}: size must be an integer of at least 1")
        if tx.parent_id is not None and not isinstance(tx.parent_id, str):
            raise ValueError(f"{tx.tx_id!r}: parent_id must be a string or None")


def _parents_first(transactions: Sequence[Transaction]) -> list[Transaction]:
    """Return a depth-first order in which each subtree is one contiguous run."""
    children: dict[str, list[Transaction]] = {tx.tx_id: [] for tx in transactions}
    roots: list[Transaction] = []
    for tx in transactions:
        if tx.parent_id is None:
            roots.append(tx)
        elif tx.parent_id in children:
            children[tx.parent_id].append(tx)
        else:
            raise ValueError(f"{tx.tx_id!r} names an unknown parent {tx.parent_id!r}")
    order: list[Transaction] = []
    stack = roots[::-1]  # An explicit stack handles very long chains.
    while stack:
        tx = stack.pop()
        order.append(tx)
        stack.extend(reversed(children[tx.tx_id]))
    if len(order) != len(transactions):
        raise ValueError("the parent links contain a cycle")
    return order
