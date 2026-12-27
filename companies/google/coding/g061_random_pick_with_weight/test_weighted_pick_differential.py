"""Repeats each index w[i] times as a slot list, walks every possible random draw for exact pick odds, and checks the pickers against both."""
from __future__ import annotations

import math
import random
import unittest
from collections import Counter
from fractions import Fraction

SEED = 20261211
MAX_DRAWS = 32
MAX_LEAVES = 5000
FALLBACK_PICKS = 800


class _NotEnumerable(Exception):
    """The code under test asked for a draw that the fake source cannot enumerate."""


class _PathRandom(random.Random):
    """A fake random source that follows one fixed path through the tree of integer draws."""

    def __init__(self, path):
        super().__init__(0)
        self.path = list(path)
        self.sizes = []

    def _rank(self, size):
        if size <= 0:
            raise ValueError("empty range")
        pos = len(self.sizes)
        if pos >= MAX_DRAWS:
            raise _NotEnumerable("too many draws")
        if pos == len(self.path):
            self.path.append(0)
        self.sizes.append(size)
        return self.path[pos]

    def randrange(self, start, stop=None, step=1):
        if stop is None:
            start, stop = 0, start
        r = range(start, stop, step)
        return r[self._rank(len(r))]

    def randint(self, a, b):
        return self.randrange(a, b + 1)

    def choice(self, seq):
        return seq[self._rank(len(seq))]

    def random(self):
        raise _NotEnumerable("continuous draw")

    def getrandbits(self, k):
        raise _NotEnumerable("raw bits")


class _ScriptRandom(random.Random):
    """A fake random source whose random() returns the given values in order."""

    def __init__(self, values):
        super().__init__(0)
        self.values = list(values)
        self.used = 0

    def random(self):
        if self.used >= len(self.values):
            raise _NotEnumerable("script ran out")
        self.used += 1
        return self.values[self.used - 1]

    def getrandbits(self, k):
        raise _NotEnumerable("raw bits")

    def randrange(self, start, stop=None, step=1):
        raise _NotEnumerable("integer draw")

    def randint(self, a, b):
        raise _NotEnumerable("integer draw")


def enumerate_draws(call):
    """Run call(rng) once per path of integer draws and add up the exact odds of each result.

    It returns (odds, leaves), where each leaf is (draw sizes, chosen ranks, result). It returns
    (None, None) when the code asks for a float draw or needs too many draws.
    """
    odds = {}
    leaves = []
    stack = [[]]
    while stack:
        prefix = stack.pop()
        rng = _PathRandom(prefix)
        try:
            out = call(rng)
        except _NotEnumerable:
            return None, None
        leaves.append((tuple(rng.sizes), tuple(rng.path[:len(rng.sizes)]), out))
        if len(leaves) > MAX_LEAVES:
            return None, None
        p = Fraction(1)
        for size in rng.sizes:
            p /= size
        odds[out] = odds.get(out, Fraction(0)) + p
        for j in range(len(prefix), len(rng.sizes)):
            for v in range(1, rng.sizes[j]):
                stack.append(rng.path[:j] + [v])
    return odds, leaves


def oracle_slots(w):
    """Slot t - 1 holds the index that owns one-based target t."""
    slots = []
    for i, x in enumerate(w):
        slots.extend([i] * x)
    return slots


def oracle_owner(w, target):
    """Scan the running total from the left until it reaches target."""
    run = 0
    for i, x in enumerate(w):
        run += x
        if run >= target:
            return i
    raise AssertionError("target is past the total")


def oracle_odds(w):
    """Index i comes back with probability w[i] over the total."""
    total = sum(Fraction(x) for x in w)
    return {i: Fraction(x) / total for i, x in enumerate(w)}


def oracle_float_owner(w, u):
    """First index whose exact running total is strictly above u, or the last index."""
    run = Fraction(0)
    u = Fraction(u)
    for i, x in enumerate(w):
        run += Fraction(x)
        if run > u:
            return i
    return len(w) - 1


def oracle_set_odds(w, k):
    """Exact odds of each k-subset when items are drawn one at a time and never put back."""
    n = len(w)
    odds = {}

    def walk(chosen, p):
        if len(chosen) == k:
            key = frozenset(chosen)
            odds[key] = odds.get(key, Fraction(0)) + p
            return
        rest = sum(Fraction(w[i]) for i in range(n) if i not in chosen)
        for i in range(n):
            if i not in chosen:
                walk(chosen + (i,), p * Fraction(w[i]) / rest)

    walk((), Fraction(1))
    return odds


def close_enough(count, n, p):
    """True when count out of n draws sits within five standard deviations of rate p."""
    p = float(p)
    return abs(count / n - p) <= 5 * math.sqrt(p * (1 - p) / n) + 2 / n


class WeightedPickDifferential(unittest.TestCase):
    def _same(self, got, want, label, case):
        if got != want:
            self.fail(f"{label} seed {SEED} {case!r}: got {got!r}, want {want!r}")
        return 1

    def _raises(self, fn, label, case):
        with self.assertRaises(ValueError, msg=f"{label} seed {SEED} {case!r}"):
            fn()
        return 1

    def _frequencies(self, draw, odds, label, case, salt):
        """Seeded frequency check, used only when the exact draw walk is not possible."""
        src = random.Random(SEED + salt)
        counts = Counter(draw(src) for _ in range(FALLBACK_PICKS))
        for out in counts:
            if out not in odds:
                self.fail(f"{label} returned {out!r} seed {SEED} {case!r}")
        for out, p in odds.items():
            if not close_enough(counts[out], FALLBACK_PICKS, p):
                self.fail(f"{label} rate of {out!r} seed {SEED} {case!r}: "
                          f"{counts[out]}/{FALLBACK_PICKS}, want {float(p):.4f}")
        return 1

    def _check_picks(self, make, w, label, case, ordered, salt):
        """Exact pick odds must be w[i] / total; a single draw over the total must map in slot order."""
        want = oracle_odds(w)
        odds, leaves = enumerate_draws(make)
        if odds is None:
            return self._frequencies(make, want, label, case, salt)
        if odds != want:
            self.fail(f"{label} odds seed {SEED} {case!r}: got {odds!r}, want {want!r}")
        total = sum(w)
        if ordered and all(len(s) == 1 and s[0] == total for s, _, _ in leaves):
            slots = oracle_slots(w)
            for _, ranks, out in leaves:
                if out != slots[ranks[0]]:
                    self.fail(f"{label} draw rank {ranks[0]} seed {SEED} {case!r}: "
                              f"got {out}, want {slots[ranks[0]]}")
        return 1

    def _check_case(self, solution, w, rng):
        """Every integer-weight API on one small weight list. Returns the comparison count."""
        checked = 0
        case = list(w)
        total = sum(w)
        slots = oracle_slots(w)

        p = solution.WeightedPicker(list(w))
        checked += self._same(p.total, total, "total", case)
        checked += self._same([p.locate(t) for t in range(1, total + 1)], slots, "locate", case)
        checked += self._raises(lambda: p.locate(0), "locate 0", case)
        checked += self._raises(lambda: p.locate(total + 1), "locate past total", case)

        z = solution.ZeroBasedPicker(list(w))
        checked += self._same([z.locate(t) for t in range(total)], slots, "zero-based locate", case)
        checked += self._raises(lambda: z.locate(-1), "zero-based locate -1", case)
        checked += self._raises(lambda: z.locate(total), "zero-based locate total", case)

        targets = [rng.randint(1, total) for _ in range(rng.randint(0, 2 * total))]
        got = solution.solve_locate({"w": list(w), "targets": list(targets)})
        checked += self._same(got, [slots[t - 1] for t in targets], "solve_locate", (case, targets))

        checked += self._check_picks(lambda r: solution.WeightedPicker(list(w), r).pick_index(),
                                     w, "pick_index", case, True, 1)
        checked += self._check_picks(lambda r: solution.WeightedPicker(list(w), r).pickIndex(),
                                     w, "pickIndex", case, True, 2)
        checked += self._check_picks(lambda r: solution.ZeroBasedPicker(list(w), r).pick_index(),
                                     w, "zero-based pick", case, True, 3)
        checked += self._check_picks(lambda r: solution.AliasPicker(list(w), r).pick_index(),
                                     w, "alias pick", case, False, 4)

        probs = solution.AliasPicker(list(w)).probabilities()
        want = [x / total for x in w]
        if len(probs) != len(w) or any(abs(g - e) > 1e-12 for g, e in zip(probs, want)):
            self.fail(f"alias probabilities seed {SEED} {case!r}: got {probs!r}, want {want!r}")
        checked += 1

        cur = list(w)
        updates = []
        d = solution.DynamicWeightedPicker(list(w))
        # Check the freshly built picker on every target before any update touches it.
        checked += self._same(d.total, total, "dynamic total before updates", case)
        checked += self._same([d.locate(t) for t in range(1, total + 1)], slots,
                              "dynamic locate before updates", case)
        for _ in range(rng.randint(0, 4)):
            i = rng.randrange(len(cur))
            cur[i] = rng.randint(1, 9)
            updates.append((i, cur[i]))
            d.update(i, cur[i])
            run = (case, updates)
            checked += self._same(d.total, sum(cur), "dynamic total", run)
            checked += self._same([d.locate(t) for t in range(1, sum(cur) + 1)],
                                  oracle_slots(cur), "dynamic locate", run)
        run = (case, updates)
        checked += self._raises(lambda: d.locate(0), "dynamic locate 0", run)
        checked += self._raises(lambda: d.locate(sum(cur) + 1), "dynamic locate past total", run)

        def dynamic_pick(r):
            dp = solution.DynamicWeightedPicker(list(w), r)
            for i, v in updates:
                dp.update(i, v)
            return dp.pick_index()

        checked += self._check_picks(dynamic_pick, cur, "dynamic pick", run, True, 5)

        bad = solution.DynamicWeightedPicker(list(w))
        checked += self._raises(lambda: bad.update(rng.randrange(len(w)), rng.choice([0, -1, -7])),
                                "dynamic update to nonpositive", case)

        k = rng.randint(0, len(w))
        out = solution.sample_without_replacement(list(w), k, random.Random(rng.getrandbits(32)))
        if len(out) != k or len(set(out)) != k or any(not 0 <= i < len(w) for i in out):
            self.fail(f"sample_without_replacement seed {SEED} {(case, k)!r}: got {out!r}")
        if k == len(w) and sorted(out) != list(range(len(w))):
            self.fail(f"sample_without_replacement all seed {SEED} {(case, k)!r}: got {out!r}")
        checked += 1
        return checked

    def _check_float_case(self, solution, w, rng):
        """The real-valued picker on dyadic weights, where every sum is exact in binary."""
        checked = 0
        case = list(w)
        exact_total = sum(Fraction(x) for x in w)
        f = solution.FloatWeightedPicker(list(w))
        checked += self._same(Fraction(f.total), exact_total, "float total", case)

        prefixes = []
        run = Fraction(0)
        for x in w:
            run += Fraction(x)
            prefixes.append(run)
        points = [Fraction(0)] + prefixes + [q - Fraction(1, 16) for q in prefixes]
        points += [Fraction(k, 8) for k in range(int(exact_total * 8))]
        points += [Fraction(rng.randrange(int(exact_total * 64)), 64) for _ in range(5)]
        got = [f.locate(float(u)) for u in points]
        want = [oracle_float_owner(w, u) for u in points]
        checked += self._same(got, want, "float locate", (case, [float(u) for u in points]))

        mappable = True
        for k in range(64):
            src = _ScriptRandom([k / 64])
            try:
                out = solution.FloatWeightedPicker(list(w), src).pick_index()
            except _NotEnumerable:
                mappable = False
                break
            if src.used != 1:
                mappable = False
                break
            expect = oracle_float_owner(w, Fraction(k, 64) * exact_total)
            if out != expect:
                self.fail(f"float pick for draw {k}/64 seed {SEED} {case!r}: got {out}, want {expect}")
        if not mappable:
            self._frequencies(lambda r: solution.FloatWeightedPicker(list(w), r).pick_index(),
                              oracle_odds(w), "float pick", case, 6)
        checked += 1
        return checked

    def _check_large(self, solution, w, label, rng):
        """Sampled targets on a long list with large weights, against a running-sum scan."""
        checked = 0
        total = sum(w)
        run = 0
        bounds = []
        for x in w:
            run += x
            bounds.append(run)
        targets = [1, total, rng.randint(1, total)]
        for _ in range(8):
            b = rng.choice(bounds)
            targets += [b] + ([b + 1] if b < total else [])
        want = [oracle_owner(w, t) for t in targets]
        case = (label, len(w), targets)
        p = solution.WeightedPicker(w)
        checked += self._same(p.total, total, "large total", case)
        checked += self._same([p.locate(t) for t in targets], want, "large locate", case)
        z = solution.ZeroBasedPicker(w)
        checked += self._same([z.locate(t - 1) for t in targets], want, "large zero-based", case)
        checked += self._same(solution.solve_locate({"w": list(w), "targets": list(targets)}), want,
                              "large solve_locate", case)
        d = solution.DynamicWeightedPicker(w)
        checked += self._same([d.locate(t) for t in targets], want, "large dynamic", case)
        cur = list(w)
        for _ in range(3):
            i = rng.randrange(len(cur))
            cur[i] = rng.choice([1, 100000, rng.randint(1, 100000)])
            d.update(i, cur[i])
        targets = [1, sum(cur)] + [rng.randint(1, sum(cur)) for _ in range(6)]
        checked += self._same([d.locate(t) for t in targets], [oracle_owner(cur, t) for t in targets],
                              "large dynamic after updates", (label, len(w), targets))
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # The worked example, then small hand-picked lists: one element, ties, skew, boundaries.
        checked += self._same(solution.solve_locate({"w": [1, 3], "targets": [1, 2, 3, 4]}),
                              [0, 1, 1, 1], "example", [1, 3])
        for w in ([1, 3], [5], [2, 2, 2], [3, 1, 4], [1] * 7, [9, 1], [1, 9], [4, 4, 1, 4], [1, 2, 3, 4]):
            checked += self._check_case(solution, w, rng)
        for w in ([0.5, 0.5], [0.25], [0.125, 1.0, 0.375], [2.0, 0.25, 0.25]):
            checked += self._check_float_case(solution, w, rng)
        f = solution.FloatWeightedPicker([0.5, 0.5])
        checked += self._same(f.locate(f.total), 1, "float clamp at total", [0.5, 0.5])

        # Documented errors: an empty list, and a weight that is not positive.
        for cls in ("WeightedPicker", "ZeroBasedPicker", "AliasPicker", "DynamicWeightedPicker"):
            checked += self._raises(lambda: getattr(solution, cls)([]), f"{cls} empty", [])
        for w in ([1, 0, 2], [0], [-1], [3, -2]):
            checked += self._raises(lambda: solution.WeightedPicker(w), "nonpositive weight", w)

        # The default random source still returns valid indices.
        p = solution.WeightedPicker([1, 3])
        picks = {p.pick_index() for _ in range(50)}
        if not picks <= {0, 1}:
            self.fail(f"default rng pick seed {SEED} [1, 3]: got {picks!r}")
        checked += 1

        # Largest allowed sizes: 10000 weights, each up to 100000.
        checked += self._check_large(solution, [100000] * 10000, "all max", rng)
        checked += self._check_large(solution, [rng.randint(1, 100000) for _ in range(10000)], "random max", rng)
        big = [rng.randint(1, 100000) for _ in range(10000)]
        probs = solution.AliasPicker(big).probabilities()
        tb = sum(big)
        if len(probs) != len(big) or any(abs(g - x / tb) > 1e-12 for g, x in zip(probs, big)):
            self.fail(f"alias probabilities on 10000 random weights seed {SEED}")
        checked += 1

        # Sampling without replacement: shape rules, then seeded rates against exact subset odds.
        checked += self._same(solution.sample_without_replacement([1, 2], 0, random.Random(SEED)), [],
                              "k = 0", ([1, 2], 0))
        for w, k in (([1], 2), ([1, 2], 3), ([5, 1, 1, 1], 5)):
            checked += self._raises(lambda: solution.sample_without_replacement(w, k, random.Random(SEED)),
                                    "k above n", (w, k))
        for w, k in (([1, 3], 1), ([5, 1, 1, 1], 1), ([5, 1, 1, 1], 2), ([5, 1, 1, 1], 3),
                     ([1, 2, 3], 2), ([0.5, 2, 1.5], 1)):
            odds = oracle_set_odds(w, k)
            src = random.Random(SEED + k)
            n = 3000
            counts = Counter()
            for _ in range(n):
                out = solution.sample_without_replacement(list(w), k, src)
                if len(out) != k or len(set(out)) != k:
                    self.fail(f"sample_without_replacement shape seed {SEED} {(w, k)!r}: got {out!r}")
                counts[frozenset(out)] += 1
            for s in counts:
                if s not in odds:
                    self.fail(f"sample_without_replacement set {sorted(s)} seed {SEED} {(w, k)!r}")
            for s, p_s in odds.items():
                if not close_enough(counts[s], n, p_s):
                    self.fail(f"sample_without_replacement rate of {sorted(s)} seed {SEED} {(w, k)!r}: "
                              f"{counts[s]}/{n}, want {float(p_s):.4f}")
            checked += 1

        # Stream sampling: empty and single-item streams, then seeded rates against w / total.
        checked += self._same(solution.stream_weighted_sample([], random.Random(SEED)), None, "empty stream", [])
        checked += self._same(solution.stream_weighted_sample(iter([]), random.Random(SEED)), None,
                              "empty iterator", [])
        one = [(42, 3.5)]
        src = random.Random(SEED)
        checked += self._same({solution.stream_weighted_sample(iter(one), src) for _ in range(20)}, {42},
                              "single-item stream", one)
        for items in ([(0, 1.0), (1, 3.0)], [(7, 2), (-3, 1), (12, 5)],
                      [(5, 0.5), (6, 0.25), (9, 0.25), (2, 1.0)], [(1, 1), (2, 1), (3, 1), (4, 1), (5, 4)]):
            total = sum(Fraction(x) for _, x in items)
            odds = {i: Fraction(x) / total for i, x in items}
            src = random.Random(SEED + len(items))
            n = 3000
            counts = Counter(solution.stream_weighted_sample((it for it in items), src) for _ in range(n))
            for out in counts:
                if out not in odds:
                    self.fail(f"stream returned {out!r} seed {SEED} {items!r}")
            for out, p_out in odds.items():
                if not close_enough(counts[out], n, p_out):
                    self.fail(f"stream rate of {out} seed {SEED} {items!r}: {counts[out]}/{n}, "
                              f"want {float(p_out):.4f}")
            checked += 1

        # Random small lists until there are enough comparisons and enough distinct lists.
        cases = 0
        while checked < 500 or cases < 60:
            n = rng.randint(1, 6)
            if rng.random() < 0.15:
                w = [rng.randint(1, 8)] * n
            else:
                w = [rng.randint(1, 8) for _ in range(n)]
            checked += self._check_case(solution, w, rng)
            fw = [rng.randint(1, 8) / 4 for _ in range(rng.randint(1, 5))]
            checked += self._check_float_case(solution, fw, rng)
            if rng.random() < 0.2:
                wide = [rng.randint(1, 100000) for _ in range(rng.randint(20, 60))]
                checked += self._check_large(solution, wide, "wide", rng)
            items = [(rng.randint(-20, 20) * 10 + j, rng.randint(1, 6)) for j in range(rng.randint(1, 5))]
            out = solution.stream_weighted_sample(iter(items), random.Random(rng.getrandbits(32)))
            if out not in {i for i, _ in items}:
                self.fail(f"stream property seed {SEED} {items!r}: got {out!r}")
            checked += 1
            cases += 1


if __name__ == "__main__":
    unittest.main()
