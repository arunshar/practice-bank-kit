"""Block building from a pool of pending transactions.

`fill_block` and `fill_block_with_parents` follow the house rule of the highest fee per
unit of size, without and with parent links. `best_possible_fee` solves the exact problem
with a knapsack table, and `parse_transactions` reads a pool from text.

All functions validate their input and raise ValueError when it is not usable.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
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


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_input(transactions: Sequence[Transaction], capacity: int) -> None:
    """Raise ValueError unless the capacity and every transaction are well formed."""
    if not _is_int(capacity) or capacity < 0:
        raise ValueError(f"capacity must be an integer of at least 0, got {capacity!r}")
    seen: set[str] = set()
    for tx in transactions:
        if not isinstance(tx.tx_id, str) or not tx.tx_id:
            raise ValueError(f"transaction id must be a non-empty string, got {tx.tx_id!r}")
        if tx.tx_id in seen:
            raise ValueError(f"duplicate transaction id {tx.tx_id!r}")
        seen.add(tx.tx_id)
        if not _is_int(tx.fee) or tx.fee < 0:
            raise ValueError(f"{tx.tx_id!r}: fee must be an integer of at least 0")
        if not _is_int(tx.size) or tx.size < 1:
            raise ValueError(f"{tx.tx_id!r}: size must be an integer of at least 1")
        if tx.parent_id is not None and not isinstance(tx.parent_id, str):
            raise ValueError(f"{tx.tx_id!r}: parent_id must be a string or None")


def _rank_key(fee: int, size: int, tx_id: str):
    """Sort key: highest rate first, then the smaller size, then the smaller id."""
    return (-fee / size, size, tx_id)


def _topological_order(transactions: Sequence[Transaction]) -> list[Transaction]:
    """Return the pool in depth-first order, so each subtree is one contiguous run."""
    children: dict[str, list[Transaction]] = {tx.tx_id: [] for tx in transactions}
    stack: list[Transaction] = []
    for tx in transactions:
        if tx.parent_id is None:
            stack.append(tx)
        elif tx.parent_id in children:
            children[tx.parent_id].append(tx)
        else:
            raise ValueError(f"{tx.tx_id!r} names an unknown parent {tx.parent_id!r}")

    order: list[Transaction] = []
    while stack:
        tx = stack.pop()
        order.append(tx)
        stack.extend(children[tx.tx_id])
    if len(order) != len(transactions):
        raise ValueError("the parent links contain a cycle")
    return order


def fill_block(transactions: Sequence[Transaction], capacity: int) -> list[str]:
    """Return the ids that enter the block, in the order they are added.

    Transactions are taken by fee per unit of size. One that does not fit in the
    room left is skipped. Runs in O(n log n) time.
    """
    _check_input(transactions, capacity)
    if any(tx.parent_id for tx in transactions):
        raise ValueError("fill_block does not support parents, use fill_block_with_parents")

    chosen: list[str] = []
    room = capacity
    for tx in sorted(transactions, key=lambda t: _rank_key(t.fee, t.size, t.tx_id)):
        if tx.size <= room:
            chosen.append(tx.tx_id)
            room -= tx.size
    return chosen


def fill_block_with_parents(
    transactions: Sequence[Transaction], capacity: int
) -> list[str]:
    """Return the ids that enter the block, in the order they are added.

    Each step adds the package (a transaction plus its missing ancestors) with the
    highest total fee per unit of total size among those that fit. Parents always
    come before their children. Runs in O(n * k) time for k added packages.
    """
    _check_input(transactions, capacity)
    pending = _topological_order(transactions)
    by_id = {tx.tx_id: tx for tx in transactions}
    packages: dict[str, tuple[int, int]] = {}
    in_block: set[str] = set()
    chosen: list[str] = []
    room = capacity

    while True:
        candidates: list[Transaction] = []
        for tx in pending:
            if tx.tx_id in in_block:
                continue
            if tx.tx_id not in packages:
                fee, size = tx.fee, tx.size
                if tx.parent_id is not None and tx.parent_id not in in_block:
                    if tx.parent_id not in packages:
                        continue
                    parent_fee, parent_size = packages[tx.parent_id]
                    fee += parent_fee
                    size += parent_size
                if size > room:
                    continue
                packages[tx.tx_id] = (fee, size)
            if packages[tx.tx_id][1] <= room:
                candidates.append(tx)
        if not candidates:
            return chosen

        best = min(candidates, key=lambda t: _rank_key(*packages[t.tx_id], t.tx_id))
        chain: list[str] = []
        current: Optional[str] = best.tx_id
        while current is not None and current not in in_block:
            chain.append(current)
            current = by_id[current].parent_id
        chosen.extend(reversed(chain))
        in_block.update(chain)
        room -= packages[best.tx_id][1]
        pending = candidates


def best_possible_fee(transactions: Sequence[Transaction], capacity: int) -> int:
    """Return the largest total fee that any valid block can collect.

    This is a 0/1 knapsack over the depth-first order. Taking a transaction moves on
    to the next position, and leaving it out jumps past all its descendants.
    """
    _check_input(transactions, capacity)
    order = _topological_order(transactions)
    n = len(order)
    limit = min(capacity, sum(tx.size for tx in order))

    index = {tx.tx_id: i for i, tx in enumerate(order)}
    subtree_end = list(range(1, n + 1))
    for i in reversed(range(n)):
        parent_id = order[i].parent_id
        if parent_id is not None:
            p = index[parent_id]
            subtree_end[p] = max(subtree_end[p], subtree_end[i])

    table: list[list[int]] = [[] for _ in range(n)]
    table.append([0] * (limit + 1))
    for i in reversed(range(n)):
        tx = order[i]
        taken, skipped = table[i + 1], table[subtree_end[i]]
        row = skipped[:]
        for room in range(tx.size, limit + 1):
            row[room] = max(row[room], tx.fee + taken[room - tx.size])
        table[i] = row
    return table[0][limit]


def parse_transactions(text: str) -> list[Transaction]:
    """Parse one transaction per line: id, fee, size and an optional parent id.

    Fields are separated by spaces or tabs, and blank lines are ignored.
    """
    result: list[Transaction] = []
    for number, raw in enumerate(re.split(r"\r?\n", text), start=1):
        line = raw.strip(" \t")
        if not line:
            continue
        fields = re.split(r"[ \t]+", line)
        if len(fields) not in (3, 4):
            raise ValueError(f"line {number}: expected 3 or 4 fields, got {len(fields)}")
        tx_id, fee, size = fields[:3]
        for value in (fee, size):
            if not re.fullmatch(r"[0-9]+", value):
                raise ValueError(f"line {number}: {value!r} is not a whole number")
        parent_id = fields[3] if len(fields) == 4 else None
        result.append(Transaction(tx_id, int(fee), int(size), parent_id))
    return result
