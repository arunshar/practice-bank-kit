"""s078: three numbers that sum to zero, with three practice variants."""

from __future__ import annotations


def three_sum(nums: list[int]) -> list[tuple[int, int, int]]:
    """Return every distinct triple of values, from three positions, that sums to 0.

    Values inside a triple ascend, and the triples ascend. The input is unchanged.
    """
    values = sorted(nums)
    n = len(values)
    found: list[tuple[int, int, int]] = []

    for first in range(n - 2):
        smallest = values[first]
        if smallest > 0:
            break  # Three positive values cannot sum to zero.
        if first > 0 and smallest == values[first - 1]:
            continue  # This smallest value was already handled.

        low, high = first + 1, n - 1
        while low < high:
            total = smallest + values[low] + values[high]
            if total < 0:
                low += 1
            elif total > 0:
                high -= 1
            else:
                found.append((smallest, values[low], values[high]))
                low += 1
                high -= 1
                # Step past copies of the middle value just used. A repeated
                # middle value would force the same largest value again.
                while low < high and values[low] == values[low - 1]:
                    low += 1
    return found


def three_sum_closest(nums: list[int], target: int) -> int:
    """Return the sum of three values at different positions nearest to target.

    When two sums are equally near, return the smaller sum.
    Raise ValueError when nums has fewer than three values.
    """
    if len(nums) < 3:
        raise ValueError("nums must hold at least three values")
    values = sorted(nums)
    n = len(values)
    best = values[0] + values[1] + values[2]

    for first in range(n - 2):
        low, high = first + 1, n - 1
        while low < high:
            total = values[first] + values[low] + values[high]
            # The pair (distance, sum) encodes the tie rule.
            if (abs(total - target), total) < (abs(best - target), best):
                best = total
            if total < target:
                low += 1
            elif total > target:
                high -= 1
            else:
                return target  # No sum can be nearer than an exact match.
    return best


def count_zero_triples(nums: list[int]) -> int:
    """Return the number of ways to choose three positions whose values sum to 0."""
    values = sorted(nums)
    n = len(values)
    count = 0

    for first in range(n - 2):  # Repeated first values count separately here.
        if values[first] > 0:
            break
        need = -values[first]
        low, high = first + 1, n - 1
        while low < high:
            pair = values[low] + values[high]
            if pair < need:
                low += 1
            elif pair > need:
                high -= 1
            elif values[low] == values[high]:
                # Everything from low to high is equal, so any two of them work.
                size = high - low + 1
                count += size * (size - 1) // 2
                break
            else:
                low_value, high_value = values[low], values[high]
                low_copies = high_copies = 0
                while values[low] == low_value:
                    low_copies += 1
                    low += 1
                while values[high] == high_value:
                    high_copies += 1
                    high -= 1
                count += low_copies * high_copies
    return count


def k_sum(nums: list[int], k: int, target: int) -> list[tuple[int, ...]]:
    """Return every distinct set of k values, from k positions, that sums to target.

    Values inside a tuple ascend, and the tuples ascend. Return [] when k is
    larger than the list. Raise ValueError when k is below 1.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    values = sorted(nums)
    n = len(values)
    if k > n:
        return []
    if k == 1:
        return [(target,)] if target in values else []

    found: list[tuple[int, ...]] = []
    # Each entry is (start position, values still to choose, remaining sum, chosen).
    # An explicit stack avoids Python's recursion limit when k is large.
    stack: list[tuple[int, int, int, tuple[int, ...]]] = [(0, k, target, ())]
    while stack:
        start, left, rest, chosen = stack.pop()
        if n - start < left:
            continue
        # The remaining values lie between values[start] and values[-1].
        if values[start] * left > rest or values[-1] * left < rest:
            continue

        if left == 2:
            low, high = start, n - 1
            while low < high:
                pair = values[low] + values[high]
                if pair < rest:
                    low += 1
                elif pair > rest:
                    high -= 1
                else:
                    found.append(chosen + (values[low], values[high]))
                    low += 1
                    high -= 1
                    while low < high and values[low] == values[low - 1]:
                        low += 1
            continue

        # Push the largest value first, so that the smallest one is popped first
        # and the answers come out in ascending order.
        for i in range(n - left, start - 1, -1):
            if i > start and values[i] == values[i - 1]:
                continue
            stack.append((i + 1, left - 1, rest - values[i], chosen + (values[i],)))
    return found


if __name__ == "__main__":
    print(three_sum([-5, 2, 3, 0, -2, 2, 5, -3]))
