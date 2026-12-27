"""Runs the snippet text from question.md, walks the weights one at a time, sums slices directly, and replays the bug finder with plain loops."""
from __future__ import annotations

import itertools
import math
import random
import unittest
from pathlib import Path
from types import SimpleNamespace

SEED = 20261211
TARGET = 10000

# A class that is not the builtin ValueError but has the same class name.
# The bug finder contract says exceptions agree exactly when their class names match.
SameNameValueError = type("ValueError", (Exception,), {})
ERRORS = (ValueError, KeyError, IndexError, ZeroDivisionError, SameNameValueError)


def load_snippet():
    """Run the snippet code block from question.md and return its namespace."""
    text = Path(__file__).with_name("question.md").read_text(encoding="utf-8")
    for block in text.split("```python\n")[1:]:
        code = block.split("\n```", 1)[0]
        if "def pick(" in code and "def pick_random(" in code:
            namespace = {}
            exec(compile(code, "question.md snippet", "exec"), namespace)
            return namespace
    raise AssertionError("question.md has no snippet code block")


def scan_snippet_pick(weights, r):
    """Scan left to right to find what the snippet returns when no weight is negative.

    The running sums never go down, so the snippet lands on the first index whose
    running sum is at least r, or on the last index when no running sum reaches r.
    """
    if not weights:
        return 0
    running = 0
    for i, w in enumerate(weights):
        running += w
        if running >= r:
            return i
    return len(weights) - 1


def snippet_pick_random(snippet, weights, rng):
    """Run the snippet's pick_random with its random module swapped for a seeded source."""
    snippet["random"] = SimpleNamespace(randint=rng.randint)
    return snippet["pick_random"](weights)


def check_weights(weights):
    if len(weights) == 0:
        raise ValueError("empty weights")
    if any(w < 0 for w in weights):
        raise ValueError("negative weight")
    if sum(weights) == 0:
        raise ValueError("zero total")


def oracle_build_prefix(weights):
    check_weights(weights)
    return list(itertools.accumulate(weights))


def oracle_pick(weights, r):
    """Walk the weights, taking each one away from r until r falls inside a block."""
    check_weights(weights)
    if not 0 <= r < sum(weights):
        raise ValueError("r out of range")
    left = r
    for i, w in enumerate(weights):
        if left < w:
            return i
        left -= w
    raise AssertionError("unreachable")


def oracle_exact_distribution(weights):
    check_weights(weights)
    total = sum(weights)
    return [w / total for w in weights]


def oracle_buggy_distribution(snippet, weights):
    """Count the snippet's answer for every r that randint(0, total) can draw."""
    total = sum(weights)
    counts = [0] * len(weights)
    for r in range(total + 1):
        counts[snippet["pick"](weights, r)] += 1
    return [c / (total + 1) for c in counts]


def python_prefix(nums, k):
    """Return the value a length-n running-sum list holds at Python index k, where negative k wraps."""
    n = len(nums)
    if not -n <= k < n:
        raise IndexError("prefix index out of range")
    if k < 0:
        k += n
    return sum(nums[:k + 1])


def oracle_buggy_range_sum(nums, left, right):
    """Compute what the described snippet returns: prefix[right] - prefix[left - 1] on a length-n prefix list."""
    return python_prefix(nums, right) - python_prefix(nums, left - 1)


def oracle_range_sum(nums, left, right):
    if not 0 <= left <= right < len(nums):
        raise ValueError("bad bounds")
    return sum(nums[left:right + 1])


def oracle_outcome(fn, args):
    try:
        return ("ok", fn(*args))
    except Exception as exc:
        return ("raise", type(exc).__name__)


def oracle_all_disagreements(candidate, reference, inputs):
    hits = []
    for args in inputs:
        got = oracle_outcome(candidate, args)
        want = oracle_outcome(reference, args)
        if got != want:
            hits.append((args, got, want))
    return hits


def oracle_first_disagreement(candidate, reference, inputs):
    hits = oracle_all_disagreements(candidate, reference, inputs)
    return hits[0] if hits else None


def table_function(table):
    """Build a pure function that looks its answer up in a table of outcomes."""

    def fn(*args):
        kind, value = table[args]
        if kind == "raise":
            raise value(f"failed on {args!r}")
        return value

    return fn


def run(fn, *args):
    """Return ("ok", value) or ("raise", exception class) for one call."""
    try:
        return ("ok", fn(*args))
    except Exception as exc:
        return ("raise", type(exc))


def same_floats(a, b):
    return (
        isinstance(a, list)
        and len(a) == len(b)
        and all(math.isclose(x, y, rel_tol=1e-12, abs_tol=1e-15) for x, y in zip(a, b))
    )


class SnippetReviewDifferential(unittest.TestCase):
    def setUp(self):
        self.snippet = load_snippet()
        self.checked = 0

    def same(self, name, got, want, inp):
        self.checked += 1
        if got != want:
            self.fail(f"{name} seed {SEED} {inp!r}: got {got!r}, want {want!r}")

    # ----- weighted pick family -----

    def check_pick_family(self, weights, rs, rng_seed, draws=4):
        snippet = self.snippet
        nonneg = all(w >= 0 for w in weights)
        small = nonneg and sum(weights) <= 40
        for r in rs:
            want = snippet["pick"](list(weights), r)
            self.same("buggy_pick", run(self.solution.buggy_pick, list(weights), r), ("ok", want), (weights, r))
            if nonneg:
                self.same("buggy_pick scan", run(self.solution.buggy_pick, list(weights), r),
                          ("ok", scan_snippet_pick(weights, r)), (weights, r))
            self.same("pick", run(self.solution.pick, list(weights), r), run(oracle_pick, weights, r), (weights, r))
        self.same("build_prefix", run(self.solution.build_prefix, list(weights)),
                  run(oracle_build_prefix, weights), weights)

        valid = run(check_weights, weights)[0] == "ok"
        made = run(self.solution.WeightedPicker, list(weights), random.Random(rng_seed))
        if not valid:
            got = made if made[0] == "raise" else ("ok", "a picker was built")
            self.same("WeightedPicker invalid", got, ("raise", ValueError), weights)
        else:
            self.same("WeightedPicker build", made[0], "ok", (weights, made))
            picker = made[1]
            self.same("WeightedPicker.total", run(lambda: picker.total), ("ok", sum(weights)), weights)
            for r in rs:
                self.same("WeightedPicker.pick_with", run(picker.pick_with, r), run(oracle_pick, weights, r),
                          (weights, r))
            # Both sides draw from the same seeded source, and each pick takes one randrange(total) draw.
            oracle_rng = random.Random(rng_seed)
            want = [oracle_pick(weights, oracle_rng.randrange(sum(weights))) for _ in range(draws)]
            got = run(lambda: [picker.pick_random() for _ in range(draws)])
            self.same("WeightedPicker.pick_random", got, ("ok", want), (weights, rng_seed))

        if small:
            got = run(self.solution.exact_distribution, list(weights))
            want = run(oracle_exact_distribution, weights)
            ok = got[0] == want[0] and (same_floats(got[1], want[1]) if want[0] == "ok" else got[1] is want[1])
            self.same("exact_distribution", ok, True, (weights, got, want))
            if weights:
                got = run(self.solution.buggy_pick_distribution, list(weights))
                want = oracle_buggy_distribution(snippet, weights)
                self.same("buggy_pick_distribution", got[0] == "ok" and same_floats(got[1], want), True,
                          (weights, got, want))
        if nonneg:
            rng_a = random.Random(rng_seed)
            rng_b = random.Random(rng_seed)
            got = run(lambda: [self.solution.buggy_pick_random(list(weights), rng_a) for _ in range(draws)])
            want = [snippet_pick_random(snippet, list(weights), rng_b) for _ in range(draws)]
            self.same("buggy_pick_random", got, ("ok", want), (weights, rng_seed))

    def check_picker_property(self, weights, draws):
        """With no injected source, every pick must be an index whose weight is positive."""
        made = run(self.solution.WeightedPicker, list(weights))
        self.same("WeightedPicker default build", made[0], "ok", weights)
        picks = run(lambda: [made[1].pick_random() for _ in range(draws)])
        ok = picks[0] == "ok" and all(
            isinstance(i, int) and 0 <= i < len(weights) and weights[i] > 0 for i in picks[1]
        )
        self.same("WeightedPicker default pick", ok, True, (weights, picks))

    # ----- range sum family -----

    def check_range_family(self, nums, pairs):
        for left, right in pairs:
            inp = (nums, left, right)
            self.same("buggy_range_sum", run(self.solution.buggy_range_sum, list(nums), left, right),
                      run(oracle_buggy_range_sum, nums, left, right), inp)
            self.same("range_sum", run(self.solution.range_sum, list(nums), left, right),
                      run(oracle_range_sum, nums, left, right), inp)
        made = run(self.solution.RangeSum, list(nums))
        self.same("RangeSum build", made[0], "ok", nums)
        for left, right in pairs:
            self.same("RangeSum.query", run(made[1].query, left, right),
                      run(oracle_range_sum, nums, left, right), (nums, left, right))

    # ----- bug finder family -----

    def check_finder(self, inputs, cand_table, ref_table):
        cand = table_function(cand_table)
        ref = table_function(ref_table)
        for args in inputs[:3]:
            self.same("outcome", run(self.solution.outcome, cand, args), ("ok", oracle_outcome(cand, args)), args)
        want_first = oracle_first_disagreement(cand, ref, inputs)
        want_all = oracle_all_disagreements(cand, ref, inputs)
        shown = (inputs, cand_table, ref_table)
        self.same("first_disagreement", run(self.solution.first_disagreement, cand, ref, list(inputs)),
                  ("ok", want_first), shown)
        self.same("first_disagreement iterator",
                  run(self.solution.first_disagreement, cand, ref, iter(list(inputs))), ("ok", want_first), shown)
        self.same("all_disagreements", run(self.solution.all_disagreements, cand, ref, iter(list(inputs))),
                  ("ok", want_all), shown)

    def random_outcome(self, rng):
        if rng.random() < 0.35:
            return ("raise", rng.choice(ERRORS))
        return ("ok", rng.choice([None, -1, 0, 1, 2, (0, 1), "a"]))

    def random_finder_case(self, rng):
        keys = sorted({tuple(rng.randint(-2, 2) for _ in range(rng.randint(1, 2))) for _ in range(rng.randint(0, 6))})
        inputs = [k for k in keys for _ in range(rng.choice([1, 1, 2]))]
        rng.shuffle(inputs)
        ref_table = {k: self.random_outcome(rng) for k in keys}
        cand_table = {k: (ref_table[k] if rng.random() < 0.7 else self.random_outcome(rng)) for k in keys}
        return inputs, cand_table, ref_table

    # ----- input generators -----

    def check_pick_inputs(self, max_len, min_w, max_w):
        params = (max_len, min_w, max_w)
        items = run(lambda: list(self.solution.small_pick_inputs(max_len, min_w, max_w)))
        self.same("small_pick_inputs runs", items[0], "ok", params)
        blocks = []
        for ws, r in items[1]:
            if blocks and blocks[-1][0] == list(ws):
                blocks[-1][1].append(r)
            else:
                blocks.append([list(ws), [r]])
        expected = sorted(
            list(t) for n in range(max_len + 1) for t in itertools.product(range(min_w, max_w + 1), repeat=n)
        )
        self.same("small_pick_inputs lists", sorted(ws for ws, _ in blocks), expected, params)
        for ws, rs in blocks:
            total = sum(ws)
            if total >= 0:
                self.same("small_pick_inputs r range", sorted(rs), list(range(-1, total + 1)), (params, ws))
            else:
                self.same("small_pick_inputs r has -1", -1 in rs, True, (params, ws))
        lengths = [len(ws) for ws, _ in blocks]
        self.same("small_pick_inputs by length", lengths, sorted(lengths), params)
        if min_w >= 0:
            keys = [(len(ws), sum(ws)) for ws, _ in blocks]
            self.same("small_pick_inputs by total", keys, sorted(keys), params)

    def check_range_inputs(self, max_len, values):
        params = (max_len, values)
        items = run(lambda: list(self.solution.small_range_inputs(max_len, values)))
        self.same("small_range_inputs runs", items[0], "ok", params)
        seen = {}
        reversed_seen = out_of_range_seen = False
        for nums, left, right in items[1]:
            n = len(nums)
            seen.setdefault(tuple(nums), set()).add((left, right))
            reversed_seen = reversed_seen or left > right
            out_of_range_seen = out_of_range_seen or not (0 <= left < n and 0 <= right < n)
        expected = {t for n in range(max_len + 1) for t in itertools.product(values, repeat=n)}
        self.same("small_range_inputs lists", set(seen), expected, params)
        for nums, pairs in seen.items():
            n = len(nums)
            valid = {(a, b) for a in range(n) for b in range(a, n)}
            self.same("small_range_inputs valid bounds", valid <= pairs, True, (params, nums))
        if max_len >= 1:
            self.same("small_range_inputs reversed", reversed_seen, True, params)
            self.same("small_range_inputs out of range", out_of_range_seen, True, params)

    # ----- the test -----

    def test_five_hundred_cases(self):
        import solution

        self.solution = solution
        rng = random.Random(SEED)

        big = 10 ** 18
        pick_samples = [
            [], [0], [0, 0], [1], [4], [7], [1, 3], [0, 5], [2, 0, 0, 3], [3, -1, 2], [1, 1],
            [2, 2, 2], [1, 2, 0], [3, 0, 1, 4], [0, 5, 0, 5], [-1], [5, -5], [0, 0, 1], [-2, 3],
        ]
        for i, ws in enumerate(pick_samples):
            total = sum(ws)
            self.check_pick_family(ws, range(-2, max(total, 0) + 3), rng_seed=SEED + i)
        wide = [big, 1, big]
        self.check_pick_family(wide, [-1, 0, big - 1, big, big + 1, 2 * big, 2 * big + 1, 2 * big + 2],
                               rng_seed=SEED)
        for ws in ([1], [0, 5, 0, 5], [3, 0, 1, 4]):
            self.check_picker_property(ws, 40)

        range_samples = [[], [5], [5, 1, 2], [-3, 0, -3], [big, -big, 7], [2, 2]]
        for nums in range_samples:
            n = len(nums)
            pairs = [(a, b) for a in range(-2, n + 2) for b in range(-2, n + 2)]
            self.check_range_family(nums, pairs)

        def ok(v):
            return ("ok", v)

        finder_samples = [
            ([], {}, {}),
            ([(0,), (1,)], {(0,): ok(1), (1,): ok(2)}, {(0,): ok(1), (1,): ok(2)}),
            ([(0,), (1,)], {(0,): ok(1), (1,): ok(3)}, {(0,): ok(1), (1,): ok(2)}),
            ([(0,)], {(0,): ok(0)}, {(0,): ("raise", ValueError)}),
            ([(0,)], {(0,): ("raise", KeyError)}, {(0,): ("raise", ValueError)}),
            ([(0,)], {(0,): ("raise", ValueError)}, {(0,): ("raise", ValueError)}),
            ([(0,)], {(0,): ("raise", SameNameValueError)}, {(0,): ("raise", ValueError)}),
            ([(1, 2), (0,), (1, 2)], {(1, 2): ok(None), (0,): ok(0)}, {(1, 2): ok(0), (0,): ok(0)}),
        ]
        for inputs, cand_table, ref_table in finder_samples:
            self.check_finder(inputs, cand_table, ref_table)

        self.check_pick_inputs(3, -1, 3)
        self.check_pick_inputs(0, -1, 3)
        self.check_pick_inputs(1, 0, 0)
        self.check_pick_inputs(2, 0, 2)
        self.check_range_inputs(3, (-1, 0, 2))
        self.check_range_inputs(0, (5,))
        self.check_range_inputs(1, (0,))

        rounds = 0
        while self.checked < TARGET:
            rounds += 1
            n = rng.randint(0, 6)
            pool = [0, 0, 1, 2, 3, 5] if rng.random() < 0.85 else [-2, -1, 0, 1, 3]
            ws = [rng.choice(pool) for _ in range(n)]
            total = sum(ws)
            rs = sorted({rng.randint(-2, max(total, 0) + 2) for _ in range(4)} | {max(total, 0)})
            self.check_pick_family(ws, rs, rng_seed=rng.randrange(10 ** 9))

            n = rng.randint(0, 5)
            nums = [rng.randint(-6, 6) for _ in range(n)]
            pairs = [(rng.randint(-2, n + 1), rng.randint(-2, n + 1)) for _ in range(3)]
            if n:
                a = rng.randrange(n)
                pairs.append((a, rng.randrange(a, n)))
            self.check_range_family(nums, pairs)

            self.check_finder(*self.random_finder_case(rng))

            if rounds % 20 == 0:
                lo = rng.randint(-2, 1)
                self.check_pick_inputs(rng.randint(0, 3), lo, rng.randint(max(lo, 0), 3))
                values = tuple(rng.sample([-3, -1, 0, 1, 2, 4], rng.randint(1, 3)))
                self.check_range_inputs(rng.randint(0, 3), values)


if __name__ == "__main__":
    unittest.main()
