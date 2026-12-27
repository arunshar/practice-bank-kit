"""The oracle searches every split into straights and every way to trim group sizes, on small arrays."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211


def oracle_unique(nums):
    sizes = [nums.count(v) for v in set(nums)]
    return len(sizes) == len(set(sizes))


def oracle_min_deletions(nums):
    values = sorted(set(nums))
    counts = [nums.count(v) for v in values]
    best = len(nums)
    # Try every number of kept copies for every value, and keep the cheapest valid choice.
    for keep in itertools.product(*(range(c + 1) for c in counts)):
        kept = [x for x in keep if x > 0]
        if len(kept) == len(set(kept)):
            best = min(best, len(nums) - sum(keep))
    return best


def _remove_run(state, start, length):
    rest = list(state)
    for v in range(start, start + length):
        if v not in rest:
            return None
        rest.remove(v)
    return tuple(rest)


def oracle_all_splits(nums, k):
    """Return every split of nums into straights of exactly k values, each as a sorted tuple of groups."""
    memo = {}

    def go(state):
        if not state:
            return {()}
        if state in memo:
            return memo[state]
        found = set()
        for start in set(state):
            rest = _remove_run(state, start, k)
            if rest is None:
                continue
            run = tuple(range(start, start + k))
            for split in go(rest):
                found.add(tuple(sorted(split + (run,))))
        memo[state] = found
        return found

    return go(tuple(sorted(nums)))


def oracle_fixed(nums, k):
    return bool(oracle_all_splits(nums, k))


def oracle_any_length(nums, min_len=2):
    if not nums:
        return True
    return any(oracle_fixed(nums, length) for length in range(max(min_len, 1), len(nums) + 1))


def oracle_min_length(nums, m):
    memo = {}

    def go(state):
        if not state:
            return True
        if state in memo:
            return memo[state]
        ok = False
        for start in set(state):
            length = 1
            while not ok:
                rest = _remove_run(state, start, length)
                if rest is None:
                    break
                if length >= m and go(rest):
                    ok = True
                length += 1
            if ok:
                break
        memo[state] = ok
        return ok

    return go(tuple(sorted(nums)))


def _random_nums(rng):
    mode = rng.random()
    if mode < 0.4:
        return [rng.randint(-3, 4) for _ in range(rng.randint(0, 9))]
    # Build the array from straights so that true answers are common, then maybe perturb it.
    nums = []
    fixed = rng.randint(1, 4)
    for _ in range(rng.randint(0, 3)):
        length = fixed if mode < 0.7 else rng.randint(1, 4)
        start = rng.randint(-3, 3)
        if len(nums) + length > 10:
            break
        nums.extend(range(start, start + length))
    roll = rng.random()
    if roll < 0.2 and nums:
        nums.pop(rng.randrange(len(nums)))
    elif roll < 0.4:
        nums.append(rng.randint(-3, 6))
    rng.shuffle(nums)
    return nums


class PartitionDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def compare(nums, k, m, min_len):
            nonlocal checked
            case = (nums, k, m, min_len)
            if solution.has_unique_group_sizes(list(nums)) != oracle_unique(nums):
                self.fail(f"unique sizes seed {SEED} {nums!r}")
            if solution.min_deletions_for_unique_sizes(list(nums)) != oracle_min_deletions(nums):
                self.fail(f"min deletions seed {SEED} {nums!r}")
            splits = oracle_all_splits(nums, k)
            if solution.can_split_into_straights(list(nums), k) != bool(splits):
                self.fail(f"fixed k seed {SEED} {(nums, k)!r}")
            groups = solution.split_into_straights(list(nums), k)
            if not splits:
                if groups != []:
                    self.fail(f"split groups seed {SEED} {(nums, k)!r} got {groups!r}")
            else:
                as_tuple = tuple(tuple(g) for g in groups)
                if as_tuple not in splits or list(groups) != sorted(groups):
                    self.fail(f"split groups seed {SEED} {(nums, k)!r} got {groups!r}")
            if min_len == 2:
                got_any = solution.can_split_equal_straights_any_length(list(nums))
            else:
                got_any = solution.can_split_equal_straights_any_length(list(nums), min_len)
            if got_any != oracle_any_length(nums, min_len):
                self.fail(f"any length seed {SEED} {case!r}")
            if solution.can_split_min_length(list(nums), m) != oracle_min_length(nums, m):
                self.fail(f"min length seed {SEED} {case!r}")
            checked += 6

        pos = [1, 2, 2, 3, 3, 4, 4, 5, 5, 6]
        neg = [4, 5, 6, 7, 7, 8, 9]
        big = 10**12
        samples = [
            [],
            [7],
            [5, 5, 5, 5],
            [1, 1, 2, 2],
            [1, 2, 3],
            [1, 2, 3, 4, 2, 3, 3, 4, 4, 4],
            [10**18, -10**18, -10**18],
            [-5, -5, 7],
            [0, 0, 0, 1, 1, 2],
            pos,
            neg,
            [1, 1, 2, 2, 3],
            [1, 2, 4, 5],
            [1, 3],
            [1, 1, 2, 2, 3, 4],
            [1, 1, 2, 2, 3, 3],
            [1, 2, 3, 3, 4, 5],
            [1, 2, 3, 4, 4, 5],
            [1, 2, 2, 3],
            [big, big + 1, -big, -big + 1],
            [-big - 1, -big, big, big + 1],
            [10**9 - 1, 10**9, 10**9 + 1, -(10**9), -(10**9) + 1, -(10**9) + 2],
            [-2, -1, -1, 0, 0, 1],
        ]
        for nums in samples:
            for k in range(1, min(len(nums), 6) + 2):
                for m in (1, 2, 3, 4):
                    compare(nums, k, m, 1 + (k + m) % 4)
        with self.assertRaises(ValueError):
            solution.can_split_into_straights([1], 0)
        checked += 1

        edge_checks = checked
        while checked - edge_checks < 500:
            nums = _random_nums(rng)
            k = rng.randint(1, 4)
            m = rng.randint(1, 4)
            min_len = rng.choice([2, 2, 2, 1, 3, 4])
            compare(nums, k, m, min_len)


if __name__ == "__main__":
    unittest.main()
