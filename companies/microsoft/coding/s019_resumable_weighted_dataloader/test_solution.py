import json
import random
import unittest
from fractions import Fraction

from solution import WeightedBatchLoader, mix_counts


def make_sources(lengths):
    return [[f"s{s}-{i}" for i in range(n)] for s, n in enumerate(lengths)]


def flatten(batches):
    return [pair for batch in batches for pair in batch]


def take(loader, n):
    """Up to n batches."""
    out = []
    for _ in range(n):
        try:
            out.append(next(loader))
        except StopIteration:
            break
    return out


def share_ok(count, slot, weight, total):
    """count is slot * weight / total, rounded down or up."""
    share = Fraction(slot * weight, total)
    low = share.numerator // share.denominator
    high = low if share.denominator == 1 else low + 1
    return low <= count <= high


def check_balance(case, picks, weights, lengths=None):
    """Brute-force check of every prefix, straight from the problem rules.

    With lengths, a source leaves after its last item and counting restarts.
    """
    active = [i for i in range(len(weights)) if lengths is None or lengths[i] > 0]
    counts = [0] * len(weights)
    used = [0] * len(weights)
    for source in picks:
        case.assertIn(source, active)
        counts[source] += 1
        used[source] += 1
        slot = sum(counts)
        total = sum(weights[i] for i in active)
        for i in active:
            case.assertTrue(
                share_ok(counts[i], slot, weights[i], total),
                (weights, lengths, picks, slot, i, counts),
            )
        if lengths is not None and used[source] == lengths[source]:
            active.remove(source)
            counts = [0] * len(weights)
    return counts, used


class BrokenSource:
    """A source whose reads fail while broken is True."""

    def __init__(self, items):
        self.items = items
        self.broken = False

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        if self.broken:
            raise OSError("read failed")
        return self.items[index]


class MixCountsTest(unittest.TestCase):
    def test_weights_that_divide_the_batch(self):
        self.assertEqual(mix_counts([3, 1], 4, 3), [[3, 1]] * 3)

    def test_uneven_weights_example(self):
        table = mix_counts([2, 1], 4, 3)
        self.assertEqual([sum(row) for row in table], [4, 4, 4])
        self.assertIn(table[0], ([3, 1], [2, 2]))
        self.assertEqual([sum(col) for col in zip(*table)], [8, 4])

    def test_small_source_is_not_starved(self):
        # A batch of 4 owes the small source only 0.4 of an item.
        table = mix_counts([9, 1], 4, 5)
        self.assertEqual([sum(col) for col in zip(*table)], [18, 2])

    def test_five_sources_need_exact_balance(self):
        weights = [1, 1, 1, 6, 6]
        for size in (1, 2, 4, 7):
            totals = [0] * 5
            for number, row in enumerate(mix_counts(weights, size, 40), 1):
                self.assertEqual(sum(row), size)
                totals = [a + b for a, b in zip(totals, row)]
                for i, w in enumerate(weights):
                    self.assertTrue(share_ok(totals[i], number * size, w, 15))

    def test_decimal_weights_are_exact(self):
        self.assertEqual(mix_counts([0.7, 0.2, 0.1], 10, 4), [[7, 2, 1]] * 4)
        self.assertEqual(mix_counts([Fraction(1, 3), Fraction(2, 3)], 3, 2), [[1, 2]] * 2)

    def test_extreme_weights(self):
        self.assertEqual(mix_counts([1e-7, 3e-7], 4, 2), [[1, 3]] * 2)
        # The small source must give exactly one item in every batch.
        table = mix_counts([999, 1], 1000, 3)
        self.assertEqual(table, [[999, 1]] * 3)
        self.assertEqual(mix_counts([1e300, 1e-300], 5, 1), [[5, 0]])

    def test_random_balance(self):
        rng = random.Random(19)
        for _ in range(250):
            weights = [rng.randint(1, 12) for _ in range(rng.randint(1, 8))]
            size = rng.randint(1, 6)
            totals = [0] * len(weights)
            for number, row in enumerate(mix_counts(weights, size, 30), 1):
                self.assertEqual(sum(row), size)
                self.assertGreaterEqual(min(row), 0)
                totals = [a + b for a, b in zip(totals, row)]
                for i, w in enumerate(weights):
                    self.assertTrue(share_ok(totals[i], number * size, w, sum(weights)), weights)

    def test_bad_input(self):
        self.assertEqual(mix_counts([1], 1, 0), [])
        for weights in ([], [0], [1, -1], [float("nan")], [float("inf")], [True], ["1"]):
            with self.assertRaises(ValueError):
                mix_counts(weights, 2, 1)
        for size, number in ((0, 1), (-1, 1), (True, 1), (1.0, 1), (1, -1)):
            with self.assertRaises(ValueError):
                mix_counts([1], size, number)


class LoaderTest(unittest.TestCase):
    def test_equal_weights_take_turns_in_index_order(self):
        loader = WeightedBatchLoader([["a", "b"], ["x", "y"], ["p", "q"]], [5, 5, 5], 4)
        self.assertEqual(
            list(loader),
            [[(0, "a"), (1, "x"), (2, "p"), (0, "b")], [(1, "y"), (2, "q")]],
        )

    def test_short_source_example(self):
        loader = WeightedBatchLoader([["a", "b", "c", "d", "e"], ["x"]], [1, 1], 2)
        self.assertEqual(
            list(loader), [[(0, "a"), (1, "x")], [(0, "b"), (0, "c")], [(0, "d"), (0, "e")]]
        )

    def test_shares_restart_when_a_source_leaves(self):
        lengths, weights = [2, 30, 10], [2, 3, 1]
        picks = [s for s, _ in flatten(WeightedBatchLoader(make_sources(lengths), weights, 4))]
        check_balance(self, picks, weights, lengths)

    def test_empty_sources(self):
        self.assertEqual(list(WeightedBatchLoader([[], []], [1, 2], 3)), [])
        self.assertEqual(list(WeightedBatchLoader([[], ["a"]], [9, 1], 3)), [[(1, "a")]])

    def test_end_is_repeatable(self):
        loader = WeightedBatchLoader([["a"]], [1], 1)
        self.assertEqual(next(loader), [(0, "a")])
        for _ in range(2):
            with self.assertRaises(StopIteration):
                next(loader)
        other = WeightedBatchLoader([["a"]], [1], 1)
        other.load_state_dict(loader.state_dict())
        self.assertEqual(list(other), [])

    def test_failed_read_does_not_move(self):
        source = BrokenSource(["x", "y"])
        loader = WeightedBatchLoader([["a", "b"], source], [1, 1], 2)
        before = loader.state_dict()
        source.broken = True
        with self.assertRaises(OSError):
            next(loader)
        self.assertEqual(loader.state_dict(), before)
        source.broken = False
        self.assertEqual(list(loader), [[(0, "a"), (1, "x")], [(0, "b"), (1, "y")]])

    def test_bad_setup(self):
        good = [["a"], ["b"]]
        for args, kwargs in (
            ((good, [1], 1), {}),
            (([], [], 1), {}),
            ((good, [1, 0], 1), {}),
            ((good, [1, 1], 0), {}),
            ((good, [1, 1], 1), {"on_exhausted": "loop"}),
            ((good, [1, 1], 1), {"selection": "best"}),
            ((good, [1, 1], 1), {"seed": 1.5}),
            (([["a"], []], [1, 1], 1), {"on_exhausted": "repeat"}),
        ):
            with self.assertRaises(ValueError):
                WeightedBatchLoader(*args, **kwargs)

    def test_random_continue(self):
        rng = random.Random(7)
        for _ in range(200):
            size = rng.randint(1, 5)
            lengths = [rng.randint(0, 9) for _ in range(size)]
            weights = [rng.randint(1, 7) for _ in range(size)]
            batch = rng.randint(1, 5)
            sources = make_sources(lengths)
            batches = list(WeightedBatchLoader(sources, weights, batch))
            pairs = flatten(batches)
            for s in range(size):  # each item once, in source order
                self.assertEqual([x for t, x in pairs if t == s], sources[s])
            self.assertTrue(all(len(b) == batch for b in batches[:-1]))
            if batches:
                self.assertTrue(1 <= len(batches[-1]) <= batch)
            check_balance(self, [s for s, _ in pairs], weights, lengths)


class ResumeTest(unittest.TestCase):
    OPTIONS = [
        {"on_exhausted": policy, "selection": selection, "shuffle": shuffle}
        for policy in ("continue", "stop", "repeat")
        for selection in ("balanced", "random")
        for shuffle in (False, True)
    ]

    def test_resume_equals_replay(self):
        rng = random.Random(3)
        for options in self.OPTIONS:
            for _ in range(12):
                size = rng.randint(1, 4)
                lengths = [rng.randint(1, 7) for _ in range(size)]
                weights = [rng.randint(1, 5) for _ in range(size)]
                batch = rng.randint(1, 4)

                def build(batch_size=batch):
                    return WeightedBatchLoader(
                        make_sources(lengths), weights, batch_size, seed=5, **options
                    )

                full = take(build(), 14)
                for cut in range(len(full) + 1):
                    first = build()
                    self.assertEqual(take(first, cut), full[:cut])
                    text = json.dumps(first.state_dict())
                    second = build()
                    take(second, 2)  # an already used loader can be moved too
                    second.load_state_dict(json.loads(text))
                    self.assertEqual(take(second, 14 - cut), full[cut:], (options, cut))
                    # Another batch size cuts the same item sequence.
                    third = build(batch + 1)
                    third.load_state_dict(json.loads(text))
                    rest = flatten(full[cut:])
                    got = flatten(take(third, 14 - cut))
                    shared = min(len(rest), len(got))
                    self.assertEqual(got[:shared], rest[:shared])
                    if options["on_exhausted"] != "repeat":
                        self.assertGreaterEqual(len(got), len(rest))

    def test_resume_right_after_a_source_leaves(self):
        # Source 1 gives its last item as the last item of batch 1.
        def build():
            return WeightedBatchLoader(make_sources([9, 1, 9]), [1, 1, 1], 2)

        full = list(build())
        self.assertEqual(full[0], [(0, "s0-0"), (1, "s1-0")])
        first = build()
        next(first)
        second = build()
        second.load_state_dict(json.loads(json.dumps(first.state_dict())))
        self.assertEqual(list(second), full[1:])

    def test_state_is_a_snapshot(self):
        loader = WeightedBatchLoader(make_sources([6, 6]), [2, 1], 2)
        next(loader)
        state = loader.state_dict()
        text = json.dumps(state)
        expected = next(loader)
        self.assertEqual(json.dumps(state), text)
        other = WeightedBatchLoader(make_sources([6, 6]), [2, 1], 2)
        other.load_state_dict(state)
        self.assertEqual(next(other), expected)
        next(other)
        self.assertEqual(json.dumps(state), text)

    def test_changing_the_saved_dict_does_not_move_the_loader(self):
        loader = WeightedBatchLoader(make_sources([6, 6]), [2, 1], 2)
        next(loader)
        text = json.dumps(loader.state_dict())
        state = loader.state_dict()
        for value in state.values():
            if isinstance(value, (list, dict)):
                value.clear()
        self.assertEqual(json.dumps(loader.state_dict()), text)

    def test_same_ratios_are_the_same_setup(self):
        first = WeightedBatchLoader(make_sources([9, 9]), [0.3, 0.1], 3)
        next(first)
        second = WeightedBatchLoader(make_sources([9, 9]), [3, 1], 3)
        second.load_state_dict(first.state_dict())
        self.assertEqual(list(second), list(first))

    def test_other_setup_is_rejected(self):
        state = WeightedBatchLoader(make_sources([5, 5]), [2, 1], 2).state_dict()
        for lengths, weights, options in (
            ([5, 6], [2, 1], {}),
            ([5], [1], {}),
            ([5, 5], [1, 2], {}),
            ([5, 5], [2, 1], {"on_exhausted": "stop"}),
            ([5, 5], [2, 1], {"selection": "random"}),
            ([5, 5], [2, 1], {"shuffle": True}),
            ([5, 5], [2, 1], {"seed": 1}),
        ):
            loader = WeightedBatchLoader(make_sources(lengths), weights, 2, **options)
            with self.assertRaises(ValueError):
                loader.load_state_dict(state)

    def test_malformed_state_leaves_the_loader_alone(self):
        def damaged(value):
            """Copies of value with one number moved far out of range."""
            if isinstance(value, int) and not isinstance(value, bool):
                yield -(10**9)
                yield 10**9
            elif isinstance(value, (list, dict)):
                keys = range(len(value)) if isinstance(value, list) else list(value)
                for key in keys:
                    for part in damaged(value[key]):
                        changed = json.loads(json.dumps(value))
                        changed[key] = part
                        yield changed

        loader = WeightedBatchLoader(make_sources([5, 5]), [1, 1], 2)
        next(loader)
        place = loader.state_dict()
        missing = [{k: v for k, v in place.items() if k != key} for key in place]
        for bad in [None, {}, [], *missing, *damaged(place)]:
            with self.assertRaises(ValueError):
                loader.load_state_dict(bad)
            self.assertEqual(loader.state_dict(), place)


class PolicyTest(unittest.TestCase):
    def test_stop_example(self):
        loader = WeightedBatchLoader(
            [["a", "b", "c", "d", "e"], ["x"]], [1, 1], 2, on_exhausted="stop"
        )
        self.assertEqual(list(loader), [[(0, "a"), (1, "x")], [(0, "b")]])

    def test_stop_random(self):
        rng = random.Random(11)
        for _ in range(150):
            size = rng.randint(1, 4)
            lengths = [rng.randint(0, 8) for _ in range(size)]
            weights = [rng.randint(1, 6) for _ in range(size)]
            sources = make_sources(lengths)
            pairs = flatten(WeightedBatchLoader(sources, weights, 3, on_exhausted="stop"))
            counts, used = check_balance(self, [s for s, _ in pairs], weights)
            for s in range(size):
                self.assertEqual([x for t, x in pairs if t == s], sources[s][: used[s]])
            # Some empty source could rightly take the next turn.
            slot = len(pairs) + 1
            self.assertTrue(
                any(
                    used[i] == lengths[i] and share_ok(used[i] + 1, slot, weights[i], sum(weights))
                    for i in range(size)
                )
            )

    def test_repeat_example(self):
        loader = WeightedBatchLoader(
            [["a", "b", "c"], ["x"]], [1, 1], 4, on_exhausted="repeat"
        )
        self.assertEqual(
            take(loader, 2),
            [
                [(0, "a"), (1, "x"), (0, "b"), (1, "x")],
                [(0, "c"), (1, "x"), (0, "a"), (1, "x")],
            ],
        )

    def test_repeat_keeps_the_balance(self):
        weights = [1, 1, 1, 6, 6]
        loader = WeightedBatchLoader(
            make_sources([1, 2, 3, 4, 5]), weights, 7, on_exhausted="repeat"
        )
        check_balance(self, [s for s, _ in flatten(take(loader, 30))], weights)

    def test_shuffle_gives_a_new_order_each_pass(self):
        items = list(range(30))
        loader = WeightedBatchLoader([items], [1], 30, on_exhausted="repeat", shuffle=True, seed=4)
        passes = [[x for _, x in batch] for batch in take(loader, 3)]
        for order in passes:
            self.assertEqual(sorted(order), items)
        self.assertEqual(len({tuple(order) for order in passes + [items]}), 4)

    def test_sources_get_different_orders(self):
        items = list(range(30))
        loader = WeightedBatchLoader([items, items], [1, 1], 60, shuffle=True)
        batch = next(loader)
        self.assertNotEqual([x for s, x in batch if s == 0], [x for s, x in batch if s == 1])

    def test_random_selection(self):
        def picks(seed):
            loader = WeightedBatchLoader(
                [["a"], ["b"]], [3, 1], 8000, on_exhausted="repeat", selection="random", seed=seed
            )
            return [s for s, _ in next(loader)]

        first = picks(1)
        self.assertEqual(first, picks(1))
        self.assertNotEqual(first, picks(2))
        # The expected count is 2000 with a standard deviation near 39.
        self.assertTrue(1800 < sum(first) < 2200)

    def test_random_selection_gives_every_item_once(self):
        sources = make_sources([4, 0, 7])
        pairs = flatten(WeightedBatchLoader(sources, [1, 5, 2], 3, selection="random"))
        for s in range(3):
            self.assertEqual([x for t, x in pairs if t == s], sources[s])


if __name__ == "__main__":
    unittest.main()
