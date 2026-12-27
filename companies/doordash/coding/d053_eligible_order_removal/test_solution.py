import random
import unittest

from solution import (
    inside_time_window,
    removal_order,
    removal_order_by_key,
    removal_order_longest_waiting,
    within_distance,
)


def peak(left, order, right):
    return all(n is None or order > n for n in (left, right))


def always(left, order, right):
    return True


def never(left, order, right):
    return False


def neighbors(items, i):
    return (items[i - 1] if i else None, items[i], items[i + 1] if i + 1 < len(items) else None)


def brute(orders, eligible, choose):
    """Rescan everything after each removal. choose picks among (position, item)."""
    items = list(orders)
    out = []
    while True:
        ready = [(i, x) for i, x in enumerate(items) if eligible(*neighbors(items, i))]
        if not ready:
            return out
        out.append(items.pop(choose(ready)))


def brute_waiting(orders, eligible):
    items = list(enumerate(orders))  # (identity, order)

    def ok(i):
        left, mid, right = neighbors(items, i)
        return eligible(
            None if left is None else left[1], mid[1], None if right is None else right[1]
        )

    def position(ident):
        return [k for k, _ in items].index(ident)

    line = [items[i][0] for i in range(len(items)) if ok(i)]
    out = []
    while line:
        i = position(line.pop(0))
        if not ok(i):
            continue
        out.append(items.pop(i)[1])
        for j in (i - 1, i):
            if 0 <= j < len(items) and items[j][0] not in line and ok(j):
                line.append(items[j][0])
    return out


class Counting:
    def __init__(self, rule):
        self.rule, self.calls = rule, 0

    def __call__(self, left, order, right):
        self.calls += 1
        return self.rule(left, order, right)


class ExampleTests(unittest.TestCase):
    def test_peak_examples(self):
        self.assertEqual(removal_order([1, 3, 2, 5, 4], peak), [3, 5, 4, 2, 1])
        self.assertEqual(removal_order([3, 2, 1, 5], peak), [3, 2, 5, 1])
        self.assertEqual(removal_order([2, 2], peak), [])
        self.assertEqual(removal_order([], peak), [])

    def test_distance_examples(self):
        self.assertEqual(removal_order([1, 2, 9], within_distance(1)), [1])
        self.assertEqual(removal_order([0, 1, 2], within_distance(1)), [0, 1])

    def test_single_order(self):
        self.assertEqual(removal_order([7], peak), [7])
        self.assertEqual(removal_order([7], within_distance(100)), [])
        self.assertEqual(removal_order([7], inside_time_window(0)), [7])

    def test_neighbor_values_passed_to_rule(self):
        seen = []

        def record(left, order, right):
            seen.append((left, order, right))
            return False

        removal_order([0, 1, 2], record)
        self.assertEqual(seen, [(None, 0, 1), (0, 1, 2), (1, 2, None)])

    def test_newly_eligible_in_front(self):
        # "a" qualifies only after "b" is gone.
        def rule(left, order, right):
            return order == "b" or (order == "a" and right != "b")

        self.assertEqual(removal_order(["a", "b", "c"], rule), ["b", "a"])

    def test_input_is_not_changed(self):
        data = [1, 3, 2]
        removal_order(data, peak)
        removal_order_longest_waiting(data, peak)
        removal_order_by_key(data, peak, key=lambda x: x)
        self.assertEqual(data, [1, 3, 2])

    def test_tuple_input_and_falsy_orders(self):
        self.assertEqual(removal_order((0, 0, 0), always), [0, 0, 0])
        self.assertEqual(removal_order(["", "a"], always), ["", "a"])

    def test_nothing_qualifies(self):
        self.assertEqual(removal_order([1, 2, 3], never), [])
        self.assertEqual(removal_order_longest_waiting([1, 2, 3], never), [])
        self.assertEqual(removal_order_by_key([1, 2, 3], never, key=lambda x: x), [])

    def test_none_order_rejected(self):
        for call in (
            lambda: removal_order([1, None], always),
            lambda: removal_order_longest_waiting([None], always),
            lambda: removal_order_by_key([None], always, key=id),
        ):
            with self.assertRaises(ValueError):
                call()


class RuleTests(unittest.TestCase):
    def test_distance_tie_counts_on_both_sides(self):
        rule = within_distance(3)
        self.assertTrue(rule(2, 5, None))
        self.assertTrue(rule(None, 5, 8))
        self.assertTrue(rule(100, 5, 8))
        self.assertFalse(rule(1, 5, 9))
        self.assertFalse(rule(None, 5, None))

    def test_window_needs_every_neighbor(self):
        rule = inside_time_window(3)
        self.assertTrue(rule(2, 5, 8))
        self.assertTrue(rule(None, 5, None))
        self.assertFalse(rule(1, 5, 8))
        self.assertFalse(rule(2, 5, 9))

    def test_zero_limit(self):
        self.assertEqual(removal_order([4, 4], within_distance(0)), [4])
        self.assertEqual(removal_order([4, 5], inside_time_window(0)), [])

    def test_bad_limit_rejected(self):
        for bad in (-1, -0.5, float("nan")):
            with self.assertRaises(ValueError):
                within_distance(bad)
            with self.assertRaises(ValueError):
                inside_time_window(bad)


class VariantTests(unittest.TestCase):
    def test_longest_waiting_differs_from_front_first(self):
        self.assertEqual(removal_order_longest_waiting([3, 2, 1, 5], peak), [3, 5, 2, 1])

    def test_longest_waiting_left_joins_before_right(self):
        def rule(left, order, right):
            return order == "m" or (left != "m" and right != "m")

        self.assertEqual(removal_order_longest_waiting(["a", "m", "b"], rule), ["m", "a", "b"])

    def test_by_key(self):
        self.assertEqual(removal_order_by_key([5, 1, 3], peak, key=lambda x: x), [3, 5, 1])
        self.assertEqual(
            removal_order_by_key([0, 1, 2], within_distance(1), key=lambda x: -x), [2, 1]
        )

    def test_by_key_ties_go_to_the_front(self):
        got = removal_order_by_key(["x", "y", "z"], always, key=lambda s: 0)
        self.assertEqual(got, ["x", "y", "z"])


class ScaleTests(unittest.TestCase):
    def test_rule_calls_grow_linearly(self):
        n = 5000
        cases = [
            (list(range(n)), always),
            (list(range(n)), peak),
            (list(range(n, 0, -1)), peak),
            (list(range(n)), never),
        ]
        runs = (
            (removal_order, 2),
            (removal_order_longest_waiting, 6),
            (lambda d, r: removal_order_by_key(d, r, key=lambda x: x), 6),
        )
        for data, base in cases:
            for run, factor in runs:

                def limited(left, order, right, budget=[factor * n], base=base):
                    budget[0] -= 1
                    if budget[0] < 0:
                        raise AssertionError("too many rule calls")
                    return base(left, order, right)

                run(data, limited)


class AdversarialTests(unittest.TestCase):
    def test_long_chain_removed_from_the_back(self):
        # Only the last order qualifies at each step, so the cursor crosses the list once.
        n = 20000

        def last(left, order, right):
            return right is None

        self.assertEqual(removal_order(range(n), last), list(range(n - 1, -1, -1)))

    def test_negative_values_and_float_ties(self):
        self.assertEqual(removal_order([-5, -4, 4], within_distance(1)), [-5])
        self.assertEqual(removal_order([0.5, 1.0], inside_time_window(0.5)), [0.5, 1.0])

    def test_generator_input_and_truthy_rule_result(self):
        self.assertEqual(removal_order((c for c in "ab"), lambda a, b, c: "yes"), ["a", "b"])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(53)
        for _ in range(3000):
            data = [rng.randrange(8) for _ in range(rng.randrange(9))]
            table = {}

            def arbitrary(left, order, right):
                # A random but fixed answer for every neighborhood.
                k = (left, order, right)
                if k not in table:
                    table[k] = rng.random() < 0.4
                return table[k]

            rule = rng.choice(
                [peak, arbitrary, within_distance(rng.randrange(3)), inside_time_window(rng.randrange(4))]
            )
            self.assertEqual(removal_order(data, rule), brute(data, rule, lambda r: r[0][0]), data)
            self.assertEqual(
                removal_order_by_key(data, rule, key=lambda x: x % 3),
                brute(data, rule, lambda r: min(r, key=lambda p: (p[1] % 3, p[0]))[0]),
                data,
            )
            self.assertEqual(
                removal_order_longest_waiting(data, rule), brute_waiting(data, rule), data
            )


if __name__ == "__main__":
    unittest.main()
