"""g142: Find every bad pair of items with few calls to a yes/no test, plus variants.

run_test(subset) returns True when the subset holds no bad pair. All functions
here call it only with frozensets, and the pair functions never pass fewer than
two items.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Sequence

Item = Hashable
Pair = tuple[Item, Item]
RunTest = Callable[[frozenset[Item]], bool]


def _distinct(items: Iterable[Item]) -> list[Item]:
    order = list(items)
    if len(set(order)) != len(order):
        raise ValueError("items must be distinct")
    return order


def find_bad_pairs(items: Sequence[Item], run_test: RunTest) -> list[Pair]:
    """Return every bad pair (a, b), where a comes before b in items.

    The pairs are listed by the position of a, then of b. Raise ValueError when
    an item is repeated.
    """
    order = _distinct(items)
    partners: list[set[int]] = [set() for _ in order]  # Known bad pairs, by position.

    def passes(positions: list[int]) -> bool:
        return run_test(frozenset(order[i] for i in positions))

    def split_into_clean_groups(block: list[int]) -> list[list[int]]:
        """Group a block whose inner bad pairs are all known, with no bad pair in a group."""
        group_of: dict[int, int] = {}
        groups: list[list[int]] = []
        for i in block:
            taken = {group_of[j] for j in partners[i] if j in group_of}
            k = next(k for k in range(len(groups) + 1) if k not in taken)
            if k == len(groups):
                groups.append([])
            groups[k].append(i)
            group_of[i] = k
        return groups

    def search_between(left: list[int], right: list[int]) -> None:
        """Record every bad pair between two clean groups that fail when combined."""
        todo = [(left, right)]
        while todo:
            big, small = todo.pop()
            if len(big) < len(small):
                big, small = small, big
            if len(big) == 1:
                a, b = big[0], small[0]
                partners[a].add(b)
                partners[b].add(a)
                continue
            half = len(big) // 2
            first, second = big[:half], big[half:]
            first_passes = passes(first + small)
            if not first_passes:
                todo.append((first, small))
            # When the first half passes, the failure must come from the second half.
            if first_passes or not passes(second + small):
                todo.append((second, small))

    def search_inside(block: list[int]) -> None:
        """Record every bad pair inside the block."""
        if len(block) < 2 or passes(block):
            return
        half = len(block) // 2
        left, right = block[:half], block[half:]
        search_inside(left)
        search_inside(right)
        left_groups = split_into_clean_groups(left)
        right_groups = split_into_clean_groups(right)
        # With one group on each side, this union is the block, which already failed.
        known_to_fail = len(left_groups) == len(right_groups) == 1
        for a in left_groups:
            for b in right_groups:
                if known_to_fail or not passes(a + b):
                    search_between(a, b)

    search_inside(list(range(len(order))))
    return [(order[i], order[j]) for i, js in enumerate(partners) for j in sorted(js) if i < j]


def find_one_bad_pair(items: Sequence[Item], run_test: RunTest) -> Pair | None:
    """Return one bad pair (a, b), where a comes before b in items, or None.

    Raise ValueError when an item is repeated.
    """
    order = _distinct(items)
    if len(order) < 2 or run_test(frozenset(order)):
        return None

    def shortest_failing_prefix(low: int, high: int, extra: list[Item]) -> int:
        while low < high:
            mid = (low + high) // 2
            if run_test(frozenset(order[:mid] + extra)):
                low = mid + 1
            else:
                high = mid
        return low

    end = shortest_failing_prefix(2, len(order), [])
    b = order[end - 1]  # Without b this prefix passes, so b is in a bad pair here.
    return order[shortest_failing_prefix(1, end - 1, [b]) - 1], b


def find_disjoint_bad_pairs(items: Sequence[Item], run_test: RunTest) -> list[Pair]:
    """Return every bad pair when no item is in two bad pairs, in the order found.

    Raise ValueError when an item is repeated.
    """
    left = _distinct(items)
    pairs: list[Pair] = []
    while (pair := find_one_bad_pair(left, run_test)) is not None:
        pairs.append(pair)
        left = [item for item in left if item not in pair]
    return pairs


def find_bad_items_two_stage(
    items: Sequence[Item], pool_size: int, run_test: RunTest
) -> list[Item]:
    """Return every bad item when single items are bad, testing pools and then their members.

    Here run_test(subset) returns True when the subset holds no bad item. Raise
    ValueError when an item is repeated or pool_size is below 1.
    """
    order = _distinct(items)
    if pool_size < 1:
        raise ValueError("pool_size must be at least 1")
    bad: list[Item] = []
    for start in range(0, len(order), pool_size):
        pool = order[start : start + pool_size]
        if run_test(frozenset(pool)):
            continue
        if len(pool) == 1:
            bad += pool
        else:
            bad += [item for item in pool if not run_test(frozenset([item]))]
    return bad
