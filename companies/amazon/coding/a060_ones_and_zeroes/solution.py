"""a060: the largest selection of 0/1 strings that fits two budgets."""

from __future__ import annotations

from collections.abc import Sequence

MAX_V1_STRINGS = 20
MAX_V2_STRINGS = 500


def _validated_costs(strs: Sequence[str], m: int, n: int) -> list[tuple[int, int]]:
    """Check the input and return (zeros, ones) for every string."""
    for name, budget in (("m", m), ("n", n)):
        # bool is a subclass of int, so it needs its own check.
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
            raise ValueError(f"{name} must be an integer of at least 0")
    if isinstance(strs, (str, bytes)):
        raise ValueError("strs must be a list of strings, not one string")
    costs = []
    for index, text in enumerate(strs):
        if not isinstance(text, str):
            raise ValueError(f"entry {index} is not a string")
        zeros, ones = text.count("0"), text.count("1")
        if zeros + ones != len(text):
            raise ValueError(f"entry {index} has a character other than 0 and 1")
        costs.append((zeros, ones))
    return costs


def _clamped_budgets(
    costs: list[tuple[int, int]], m: int, n: int
) -> tuple[int, int]:
    """A budget above the total supply of its character acts like that total."""
    return min(m, sum(z for z, _ in costs)), min(n, sum(o for _, o in costs))


def largest_subset_size(strs: Sequence[str], m: int, n: int) -> int:
    """Return the most strings that use at most m zeros and n ones in total.

    Each position in strs counts at most once. Raise ValueError for a
    negative or non-integer budget, or for an entry that is not a 0/1 string.
    """
    costs = _validated_costs(strs, m, n)
    m, n = _clamped_budgets(costs, m, n)

    # best[z][o] = most strings, among those processed so far, that fit in
    # z zeros and o ones.
    best = [[0] * (n + 1) for _ in range(m + 1)]
    for zeros, ones in costs:
        # Go from large budgets to small ones, so that every cell read here
        # still describes the strings before this one.
        for z in range(m, zeros - 1, -1):
            row, source = best[z], best[z - zeros]
            for o in range(n, ones - 1, -1):
                candidate = source[o - ones] + 1
                if candidate > row[o]:
                    row[o] = candidate
    return best[m][n]


def largest_subset_size_v1(strs: Sequence[str], m: int, n: int) -> int:
    """Return the same number as largest_subset_size, for a short list.

    Raise ValueError when strs has more than MAX_V1_STRINGS entries, and for
    the same invalid input as largest_subset_size.
    """
    costs = _validated_costs(strs, m, n)
    if len(costs) > MAX_V1_STRINGS:
        raise ValueError(f"v1 accepts at most {MAX_V1_STRINGS} strings")

    def explore(index: int, zeros_left: int, ones_left: int) -> int:
        if index == len(costs):
            return 0
        result = explore(index + 1, zeros_left, ones_left)  # leave it out
        zeros, ones = costs[index]
        if zeros <= zeros_left and ones <= ones_left:  # pick it
            result = max(
                result,
                1 + explore(index + 1, zeros_left - zeros, ones_left - ones),
            )
        return result

    return explore(0, m, n)


def largest_subset_size_v2(strs: Sequence[str], m: int, n: int) -> int:
    """Return the same number as largest_subset_size, for a medium list.

    Raise ValueError when strs has more than MAX_V2_STRINGS entries, and for
    the same invalid input as largest_subset_size.
    """
    costs = _validated_costs(strs, m, n)
    # The recursion is one level deep per string, and Python stops near 1000.
    if len(costs) > MAX_V2_STRINGS:
        raise ValueError(f"v2 accepts at most {MAX_V2_STRINGS} strings")
    m, n = _clamped_budgets(costs, m, n)

    # A dict adds one stack frame per level. lru_cache counts two before Python 3.12.
    memo: dict[tuple[int, int, int], int] = {}

    def explore(index: int, zeros_left: int, ones_left: int) -> int:
        if index == len(costs):
            return 0
        state = (index, zeros_left, ones_left)
        if state in memo:
            return memo[state]
        result = explore(index + 1, zeros_left, ones_left)
        zeros, ones = costs[index]
        if zeros <= zeros_left and ones <= ones_left:
            result = max(
                result,
                1 + explore(index + 1, zeros_left - zeros, ones_left - ones),
            )
        memo[state] = result
        return result

    return explore(0, m, n)


def largest_subset(strs: Sequence[str], m: int, n: int) -> list[int]:
    """Return the indices of one largest selection, in increasing order.

    The selected strings use at most m zeros and n ones in total. Any largest
    selection is acceptable. Raise ValueError for the same invalid input as
    largest_subset_size.
    """
    costs = _validated_costs(strs, m, n)
    m, n = _clamped_budgets(costs, m, n)
    width = n + 1

    best = [[0] * width for _ in range(m + 1)]
    picked_tables: list[bytearray] = []
    for zeros, ones in costs:
        # picked[z * width + o] is 1 when this string improved cell (z, o).
        picked = bytearray((m + 1) * width)
        for z in range(m, zeros - 1, -1):
            row, source = best[z], best[z - zeros]
            for o in range(n, ones - 1, -1):
                candidate = source[o - ones] + 1
                if candidate > row[o]:
                    row[o] = candidate
                    picked[z * width + o] = 1
        picked_tables.append(picked)

    # Walk back from the full budgets, from the last string to the first.
    chosen = []
    z, o = m, n
    for index in range(len(costs) - 1, -1, -1):
        if picked_tables[index][z * width + o]:
            chosen.append(index)
            z -= costs[index][0]
            o -= costs[index][1]
    chosen.reverse()
    return chosen


def largest_count_with_reuse(strs: Sequence[str], m: int, n: int) -> int:
    """Return the most picks within m zeros and n ones when strings may repeat.

    Every string may be picked any number of times. Raise ValueError when strs
    holds an empty string, because the count then has no limit, and for the
    same invalid input as largest_subset_size.
    """
    # Repeated entries add nothing here, so distinct costs are enough. The
    # budgets are not clamped, because copies have no fixed total supply.
    costs = set(_validated_costs(strs, m, n))
    if (0, 0) in costs:
        raise ValueError("an empty string could be picked without limit")
    best = [[0] * (n + 1) for _ in range(m + 1)]
    for zeros, ones in costs:
        # Small budgets come first, so a cell may already include this string.
        for z in range(zeros, m + 1):
            row, source = best[z], best[z - zeros]
            for o in range(ones, n + 1):
                candidate = source[o - ones] + 1
                if candidate > row[o]:
                    row[o] = candidate
    return best[m][n]
