"""Subset search for nested envelopes and strict LIS."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _chain(items, fits):
    n = len(items)
    best = 0

    def walk(used, last, length):
        nonlocal best
        if length > best:
            best = length
        for i in range(n):
            if used & (1 << i):
                continue
            if last is None or fits(last, items[i]):
                walk(used | (1 << i), items[i], length + 1)

    walk(0, None, 0)
    return best


def oracle_lis(nums):
    n = len(nums)
    best = 0

    def walk(start, last, length):
        nonlocal best
        if length > best:
            best = length
        for i in range(start, n):
            if last is None or nums[i] > last:
                walk(i + 1, nums[i], length + 1)

    walk(0, None, 0)
    return best


def oracle_envelopes(envelopes, strict=True):
    items = [(int(w), int(h)) for w, h in envelopes]
    if strict:
        return _chain(items, lambda a, b: a[0] < b[0] and a[1] < b[1])
    return _chain(items, lambda a, b: a[0] <= b[0] and a[1] <= b[1])


class EnvelopesDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        while checked < 500:
            nums = [rng.randint(-3, 8) for _ in range(rng.randint(0, 7))]
            if solution.length_of_lis(nums) != oracle_lis(nums):
                self.fail(f"lis seed {SEED} {nums}")
            env = [(rng.randint(1, 8), rng.randint(1, 8)) for _ in range(rng.randint(0, 6))]
            if solution.max_envelopes(env) != oracle_envelopes(env, True):
                self.fail(f"envelopes seed {SEED} {env}")
            if solution.max_envelopes_non_strict(env) != oracle_envelopes(env, False):
                self.fail(f"non_strict seed {SEED} {env}")
            rotated = [(min(w, h), max(w, h)) for w, h in env]
            if solution.max_envelopes_rotatable(env) != oracle_envelopes(rotated, True):
                self.fail(f"rotatable seed {SEED} {env}")
            chain = solution.max_envelopes_chain(env)
            if len(chain) != solution.max_envelopes(env):
                self.fail(f"chain length seed {SEED} {env} {chain}")
            for a, b in zip(chain, chain[1:]):
                if not (a[0] < b[0] and a[1] < b[1]):
                    self.fail(f"chain order seed {SEED} {env} {chain}")
            checked += 4


if __name__ == "__main__":
    unittest.main()
