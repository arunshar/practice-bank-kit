"""Copy every window, remove its largest and smallest values one occurrence at a time, and average the rest exactly."""
from __future__ import annotations

import random
import unittest

SEED = 20261211
BIG = 10 ** 9


def oracle_trimmed(nums, w, drop_large, drop_small=0):
    out = []
    for s in range(len(nums) - w + 1):
        win = list(nums[s:s + w])
        for _ in range(drop_large):
            win.remove(max(win))
        for _ in range(drop_small):
            win.remove(min(win))
        out.append(sum(win) / len(win))
    return out


def oracle_format(avgs):
    return " ".join("%.6f" % a for a in avgs)


def oracle_stream(nums, w, k):
    seen = []
    out = []
    for x in nums:
        seen.append(x)
        if len(seen) < w:
            out.append(None)
        else:
            out.append(oracle_trimmed(seen[-w:], w, k)[0])
    return out


def base_valid(n, w, k):
    return 0 <= k < w <= n


class WindowAverageDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same_averages(got, want):
            """Match value by value, and require a float wherever the oracle has a number.

            The contract returns floats, so an int or a Fraction that happens to
            compare equal to the right mean still counts as a mismatch.
            """
            got = list(got)
            if len(got) != len(want):
                return False
            for g, e in zip(got, want):
                if e is None:
                    if g is not None:
                        return False
                elif not isinstance(g, float) or g != e:
                    return False
            return True

        def check_valid(nums, w, k, j):
            nonlocal checked
            case = (list(nums), w, k, j)
            want = oracle_trimmed(nums, w, k)
            if not same_averages(solution.sliding_avg_drop_k_largest(nums, w, k), want):
                self.fail(f"offline seed {SEED} {case!r}")
            if not same_averages(solution.sliding_avg_drop_k_largest_heaps(nums, w, k), want):
                self.fail(f"heaps seed {SEED} {case!r}")
            stream = solution.StreamingDropKAverage(w, k)
            got_stream = [stream.push(x) for x in nums]
            if not same_averages(got_stream, oracle_stream(nums, w, k)):
                self.fail(f"stream seed {SEED} {case!r}")
            want_t = oracle_trimmed(nums, w, k, j)
            if not same_averages(solution.sliding_trimmed_mean(nums, w, k, j), want_t):
                self.fail(f"trimmed seed {SEED} {case!r}")
            if j == 0 and not same_averages(solution.sliding_trimmed_mean(nums, w, k), want):
                self.fail(f"trimmed default seed {SEED} {case!r}")
            if solution.format_averages(want_t) != oracle_format(want_t):
                self.fail(f"format seed {SEED} {want_t!r}")
            text = f"{len(nums)} {w} {k}\n{' '.join(map(str, nums))}"
            text += rng.choice(["", "\n"])
            if solution.solve_io(text) != oracle_format(want):
                self.fail(f"solve_io seed {SEED} {text!r}")
            checked += 7

        def check_invalid(nums, w, k):
            nonlocal checked
            case = (list(nums), w, k)
            with self.assertRaises(ValueError, msg=f"offline seed {SEED} {case!r}"):
                solution.sliding_avg_drop_k_largest(nums, w, k)
            with self.assertRaises(ValueError, msg=f"heaps seed {SEED} {case!r}"):
                solution.sliding_avg_drop_k_largest_heaps(nums, w, k)
            with self.assertRaises(ValueError, msg=f"trimmed seed {SEED} {case!r}"):
                solution.sliding_trimmed_mean(nums, w, k, 0)
            checked += 3
            if not (0 <= k < w):
                with self.assertRaises(ValueError, msg=f"stream seed {SEED} {(w, k)!r}"):
                    solution.StreamingDropKAverage(w, k)
                checked += 1

        samples = [
            ([1, 5, 2, 4, 3], 3, 1, 0),
            ([1, 5, 2, 4, 3], 5, 1, 1),
            ([7], 1, 0, 0),
            ([-7], 1, 0, 0),
            ([3, -1, 4, 1, 5, 9, 2, 6], 3, 0, 0),
            ([5, 3, 8, 1, 9, 2], 3, 2, 0),
            ([4, 4, 1, 9, 0], 5, 2, 1),
            ([2] * 10, 4, 2, 1),
            ([9, 9, 1], 3, 1, 0),
            ([9, 9, 1, 9, 9, 9, 1], 3, 1, 1),
            ([5, 5, 5, 1, 5, 5, 9, 5, 5, 1], 6, 3, 2),
            ([BIG, -BIG, BIG, BIG, -BIG, 0, BIG - 1], 4, 1, 2),
            ([BIG] * 7, 7, 3, 3),
            ([-BIG] * 5, 3, 0, 2),
            ([BIG, BIG - 1, -BIG, -BIG + 1, 1, -1], 6, 2, 3),
            ([BIG] * 50, 50, 3, 0),
            ((3, 1, 2, 1, 3), 2, 1, 0),
        ]
        for nums, w, k, j in samples:
            check_valid(nums, w, k, j)
        for nums, w, k in [
            ([1, 2], 2, 2),
            ([1, 2], 3, 0),
            ([], 1, 0),
            ([], 0, 0),
            ([1, 2, 3], 0, 0),
            ([1, 2, 3], 2, -1),
            ([1, 2, 3], -1, -1),
            ([4], 1, 1),
        ]:
            check_invalid(nums, w, k)
        for nums, w, k, j in [([1, 2, 3], 3, 1, 2), ([1, 2, 3], 3, 0, 3), ([5, 5], 2, 1, 1)]:
            with self.assertRaises(ValueError, msg=f"trimmed seed {SEED} {(nums, w, k, j)!r}"):
                solution.sliding_trimmed_mean(nums, w, k, j)
            checked += 1

        pools = [
            lambda: rng.randint(-3, 3),
            lambda: rng.randint(0, 1),
            lambda: rng.randint(-BIG, BIG),
            lambda: rng.choice([-BIG, -BIG + 1, 0, BIG - 1, BIG]),
        ]
        # The fixed samples above already make about 150 comparisons, so the loop
        # also runs at least 600 random rounds. Without that floor only about 50
        # random windows would be compared.
        rounds = 0
        while checked < 500 or rounds < 600:
            rounds += 1
            n = rng.randint(1, 10)
            draw = rng.choice(pools)
            nums = [draw() for _ in range(n)]
            if rng.random() < 0.15:
                nums = tuple(nums)
            if rng.random() < 0.15:
                w = rng.randint(-1, n + 2)
                k = rng.randint(-2, max(w, 0) + 1)
                if not base_valid(n, w, k):
                    check_invalid(nums, w, k)
                    continue
                j = 0
            else:
                w = rng.randint(1, n)
                k = rng.randint(0, w - 1)
                j = rng.randint(0, w - 1 - k)
                if rng.random() < 0.1:
                    bad_j = rng.randint(w - k, w + 1)
                    with self.assertRaises(ValueError, msg=f"trimmed seed {SEED} {(nums, w, k, bad_j)!r}"):
                        solution.sliding_trimmed_mean(nums, w, k, bad_j)
                    checked += 1
            check_valid(nums, w, k, j)


if __name__ == "__main__":
    unittest.main()
