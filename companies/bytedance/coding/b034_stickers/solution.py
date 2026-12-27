"""b034: fewest stickers whose letters can build a target word.

fewest_stickers          base question, layered search over the missing letter counts
fewest_stickers_alt      the same answer from a table over subsets of target positions
fewest_stickers_limited  variant 1: each sticker type has a limited number of copies
cheapest_stickers        variant 2: each sticker type has a price
sticker_plan             follow-up 1: positions of one smallest set of stickers
useful_stickers          follow-up 2: sticker types that no other type makes redundant

Characters match exactly, so "A" and "a" differ, and any character is allowed.
Every function is iterative, so a long target cannot hit Python's recursion limit.
"""
from __future__ import annotations

import heapq
from collections import Counter
from collections.abc import Sequence

# One number per distinct target letter, always in the same letter order.
_Counts = tuple[int, ...]


def _check_words(stickers: Sequence[str], target: str) -> None:
    """Raise ValueError unless the input is a list of strings plus one string."""
    if not isinstance(target, str):
        raise ValueError(f"the target must be a string, got {target!r}")
    # A bare string is a sequence of one-letter strings, so it would pass silently.
    if isinstance(stickers, str):
        raise ValueError("stickers must be a list of strings, not one string")
    for sticker in stickers:
        if not isinstance(sticker, str):
            raise ValueError(f"each sticker must be a string, got {sticker!r}")


def _check_amounts(amounts: Sequence[int], expected: int, name: str) -> None:
    """Raise ValueError unless there is one non-negative integer per sticker."""
    if len(amounts) != expected:
        raise ValueError(f"need one entry in {name} per sticker")
    for amount in amounts:
        if type(amount) is not int or amount < 0:
            raise ValueError(f"{name} must hold non-negative integers, got {amount!r}")


def _count_letters(stickers: Sequence[str], target: str) -> tuple[_Counts, list[_Counts]]:
    """Return the target counts, and for each sticker its counts of the same letters.

    Letters outside the target are dropped, and a count above the target's is cut down.
    Letters held by the fewest stickers come first, which keeps the search narrow.
    """
    _check_words(stickers, target)
    need = Counter(target)
    held = [Counter(sticker) for sticker in stickers]
    letters = sorted(need, key=lambda ch: (sum(ch in counts for counts in held), ch))
    rows = [tuple(min(counts[ch], need[ch]) for ch in letters) for counts in held]
    return tuple(need[ch] for ch in letters), rows


def _can_build(need: _Counts, rows: Sequence[_Counts]) -> bool:
    """With unlimited copies, one holder per letter is all that the target needs."""
    return all(any(row[i] for row in rows) for i in range(len(need)))


def _first_missing(state: _Counts) -> int:
    return next(i for i, count in enumerate(state) if count)


def _apply(state: _Counts, row: _Counts) -> _Counts:
    """Return what is still missing after one more sticker."""
    return tuple(max(count - have, 0) for count, have in zip(state, row))


def fewest_stickers(stickers: Sequence[str], target: str) -> int:
    """Return the smallest number of stickers that builds the target, or -1."""
    need, rows = _count_letters(stickers, target)
    if not need:
        return 0
    if not _can_build(need, rows):
        return -1
    # holders[i] lists the distinct useful stickers that contain letter i.
    distinct = set(rows)
    holders = [[row for row in distinct if row[i]] for i in range(len(need))]

    used = 0
    frontier = {need}
    seen = {need}
    while frontier:
        used += 1
        following: set[_Counts] = set()
        for state in frontier:
            # Some sticker must supply this letter, and order does not matter,
            # so it is safe to place that sticker now and to skip all others.
            for row in holders[_first_missing(state)]:
                left = _apply(state, row)
                if not any(left):
                    return used
                if left not in seen:
                    seen.add(left)
                    following.add(left)
        frontier = following
    raise AssertionError("a buildable target must be reached")


def fewest_stickers_alt(stickers: Sequence[str], target: str) -> int:
    """Alternative: Return the same answer as fewest_stickers.

    Bit i of a mask says that target position i is filled. The table has 2**n entries,
    so this version is only for short targets.
    """
    _check_words(stickers, target)
    size = 1 << len(target)
    best: list[int | None] = [None] * size
    best[0] = 0
    held = [Counter(sticker) for sticker in stickers]
    for mask in range(size):
        used = best[mask]
        if used is None:
            continue
        for counts in held:
            available = dict(counts)
            filled = mask
            for i, ch in enumerate(target):
                if not mask >> i & 1 and available.get(ch, 0) > 0:
                    available[ch] -= 1
                    filled |= 1 << i
            # A useful sticker only adds bits, so filled > mask and the scan order is safe.
            old = best[filled]
            if old is None or used + 1 < old:
                best[filled] = used + 1
    answer = best[size - 1]
    return -1 if answer is None else answer


def fewest_stickers_limited(
    stickers: Sequence[str], copies: Sequence[int], target: str
) -> int:
    """Variant 1: Return the fewest stickers when type i has only copies[i] copies, or -1."""
    need, rows = _count_letters(stickers, target)
    _check_amounts(copies, len(rows), "copies")
    # best maps the missing counts to the fewest stickers used so far.
    best = {need: 0}
    for row, available in zip(rows, copies):
        # More copies than this cannot help, because each letter they hold is covered.
        useful = max((-(-n // have) for n, have in zip(need, row) if have), default=0)
        for _ in range(min(available, useful)):
            # Each pass reads a snapshot, so it places at most one copy.
            for state, used in list(best.items()):
                left = _apply(state, row)
                if left not in best or used + 1 < best[left]:
                    best[left] = used + 1
    return best.get((0,) * len(need), -1)


def cheapest_stickers(stickers: Sequence[str], prices: Sequence[int], target: str) -> int:
    """Variant 2: Return the lowest total price that builds the target, or -1."""
    need, rows = _count_letters(stickers, target)
    _check_amounts(prices, len(rows), "prices")
    if not _can_build(need, rows):
        return -1
    price_of: dict[_Counts, int] = {}
    for row, price in zip(rows, prices):
        price_of[row] = min(price, price_of.get(row, price))
    holders = [[item for item in price_of.items() if item[0][i]] for i in range(len(need))]

    best = {need: 0}
    heap = [(0, need)]
    while heap:
        spent, state = heapq.heappop(heap)
        if not any(state):
            return spent
        if spent > best[state]:
            continue  # A cheaper way to this state was already expanded.
        for row, price in holders[_first_missing(state)]:
            left = _apply(state, row)
            total = spent + price
            if left not in best or total < best[left]:
                best[left] = total
                heapq.heappush(heap, (total, left))
    raise AssertionError("a buildable target must be reached")


def sticker_plan(stickers: Sequence[str], target: str) -> list[int] | None:
    """Follow-up 1: Return the positions of one smallest set of stickers, or None.

    A position appears once per copy used, and the positions are in increasing order.
    """
    need, rows = _count_letters(stickers, target)
    if not _can_build(need, rows):
        return None
    done = (0,) * len(need)
    # came_from[state] is the earlier state and the sticker position that led here.
    came_from: dict[_Counts, tuple[_Counts, int]] = {}
    seen = {need}
    frontier = [need]
    while done not in seen:
        following: list[_Counts] = []
        for state in frontier:
            letter = _first_missing(state)
            for position, row in enumerate(rows):
                if row[letter]:
                    left = _apply(state, row)
                    if left not in seen:
                        seen.add(left)
                        came_from[left] = (state, position)
                        following.append(left)
        frontier = following
    plan: list[int] = []
    state = done
    while state != need:
        state, position = came_from[state]
        plan.append(position)
    return sorted(plan)


def useful_stickers(stickers: Sequence[str], target: str) -> list[int]:
    """Follow-up 2: Return the positions of the sticker types worth keeping.

    A type is dropped when it has no target letter, or when another type holds at least
    as many of every target letter. Among equal types the first position stays.
    """
    _, rows = _count_letters(stickers, target)

    def beats(j: int, i: int) -> bool:
        covers = all(a >= b for a, b in zip(rows[j], rows[i]))
        return j != i and covers and (rows[j] != rows[i] or j < i)

    positions = range(len(rows))
    return [i for i in positions if any(rows[i]) and not any(beats(j, i) for j in positions)]
