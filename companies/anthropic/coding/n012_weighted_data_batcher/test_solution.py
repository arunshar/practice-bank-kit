import json
import random
import unittest
from fractions import Fraction

from solution import (DataBatcher, DatasetExhausted, ShardedRegistry,
                      StochasticDataBatcher)


class FakeRegistry:
    """In-memory registry that records every open and every example it hands out."""

    def __init__(self, data):
        self.data = data
        self.opens = []
        self.reads = 0
        self.fail_after = None

    def get_iterator(self, name, offset=0):
        self.opens.append((name, offset))
        return self._items(self.data[name], offset)

    def _items(self, items, offset):
        for index in range(offset, len(items)):
            if self.fail_after is not None and self.reads >= self.fail_after:
                raise OSError("disk error")
            self.reads += 1
            yield items[index]


def numbered(**sizes):
    """numbered(A=2) gives {"A": ["A0", "A1"]}."""
    return {name: [f"{name}{i}" for i in range(size)] for name, size in sizes.items()}


def through_json(state):
    return json.loads(json.dumps(state))


def count_by_name(batch):
    counts = {}
    for example in batch:
        counts[example[0]] = counts.get(example[0], 0) + 1
    return counts


def brute_divisible(data, weights, batch_size, index):
    """Slice batch number index straight out of the full lists."""
    unit = batch_size // sum(weights.values())
    batch = []
    for name in sorted(weights):
        take = unit * weights[name]
        batch += data[name][index * take:(index + 1) * take]
    return batch


def make_both(registry, weights, batch_size, **kwargs):
    return [DataBatcher(registry, weights, batch_size, **kwargs),
            StochasticDataBatcher(registry, weights, batch_size, seed=5, **kwargs)]


class TestPart1(unittest.TestCase):
    def test_example_1(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=20, B=20)), {"A": 2, "B": 1}, 6)
        self.assertEqual(batcher.next_batch(), ["A0", "A1", "A2", "A3", "B0", "B1"])
        self.assertEqual(batcher.next_batch(), ["A4", "A5", "A6", "A7", "B2", "B3"])

    def test_weight_dict_order_does_not_matter(self):
        data = numbered(A=20, B=20)
        one = DataBatcher(FakeRegistry(data), {"A": 2, "B": 1}, 3)
        two = DataBatcher(FakeRegistry(data), {"B": 1, "A": 2}, 3)
        for _ in range(4):
            self.assertEqual(one.next_batch(), two.next_batch())

    def test_single_dataset(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=4)), {"A": 7}, 2)
        self.assertEqual(batcher.next_batch(), ["A0", "A1"])
        self.assertEqual(batcher.next_batch(), ["A2", "A3"])

    def test_random_against_slices(self):
        rng = random.Random(12)
        for _ in range(150):
            weights = {n: rng.randint(1, 5) for n in rng.sample("ABCDE", rng.randint(1, 5))}
            batch_size = sum(weights.values()) * rng.randint(1, 3)
            data = numbered(A=100, B=100, C=100, D=100, E=100)
            batcher = DataBatcher(FakeRegistry(data), weights, batch_size)
            for index in range(5):
                self.assertEqual(batcher.next_batch(),
                                 brute_divisible(data, weights, batch_size, index))

    def test_bad_arguments(self):
        registry = FakeRegistry(numbered(A=5))
        for weights in ({}, {"A": 0}, {"A": -1}, {"A": 1.5}, {"A": True}, {1: 1}, None):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                DataBatcher(registry, weights, 2)
        for batch_size in (0, -3, 2.0, True, None):
            with self.subTest(batch_size=batch_size), self.assertRaises(ValueError):
                DataBatcher(registry, {"A": 1}, batch_size)
        with self.assertRaises(ValueError):
            DataBatcher(registry, {"A": 1}, 2, on_exhausted="ignore")
        with self.assertRaises(ValueError):
            StochasticDataBatcher(registry, {"A": 1}, 2, seed="x")


class TestPart2(unittest.TestCase):
    def test_example_2(self):
        data = numbered(A=20, B=20)
        first = DataBatcher(FakeRegistry(data), {"A": 2, "B": 1}, 3)
        first.next_batch()
        state = through_json(first.state_dict())
        registry = FakeRegistry(data)
        second = DataBatcher(registry, {"A": 2, "B": 1}, 3)
        second.load_state_dict(state)
        self.assertEqual(second.next_batch(), ["A2", "A3", "B1"])
        self.assertEqual(sorted(registry.opens), [("A", 2), ("B", 1)])
        self.assertEqual(registry.reads, 3)

    def test_resume_at_every_point(self):
        data = numbered(A=7, B=11, C=3)
        weights = {"A": 3, "B": 2, "C": 2}
        for kind in range(2):
            whole = make_both(FakeRegistry(data), weights, 5, on_exhausted="wrap")[kind]
            states, batches = [], []
            for _ in range(30):
                states.append(json.dumps(whole.state_dict()))
                batches.append(whole.next_batch())
            for start in range(30):
                registry = FakeRegistry(data)
                resumed = make_both(registry, weights, 5, on_exhausted="wrap")[kind]
                resumed.load_state_dict(json.loads(states[start]))
                self.assertEqual(json.dumps(resumed.state_dict()), states[start])
                self.assertEqual([resumed.next_batch() for _ in range(start, 30)],
                                 batches[start:])

    def test_resume_far_into_a_dataset_reads_only_one_batch(self):
        data = numbered(A=5000, B=5000)
        for batcher in make_both(FakeRegistry(data), {"A": 1, "B": 1}, 10):
            for _ in range(400):
                batcher.next_batch()
            state = batcher.state_dict()
            expected = batcher.next_batch()
            registry = FakeRegistry(data)
            index = 1 if isinstance(batcher, StochasticDataBatcher) else 0
            resumed = make_both(registry, {"A": 1, "B": 1}, 10)[index]
            resumed.load_state_dict(state)
            self.assertEqual(resumed.next_batch(), expected)
            self.assertLessEqual(len(registry.opens), 2)
            self.assertEqual(registry.reads, 10)

    def test_steady_running_opens_each_dataset_once(self):
        registry = FakeRegistry(numbered(A=100, B=100))
        batcher = DataBatcher(registry, {"A": 1, "B": 1}, 4)
        for _ in range(10):
            batcher.next_batch()
        self.assertEqual(sorted(registry.opens), [("A", 0), ("B", 0)])

    def test_snapshot_is_independent(self):
        for batcher in make_both(FakeRegistry(numbered(A=50, B=50)), {"A": 2, "B": 1}, 4):
            batcher.next_batch()
            state = batcher.state_dict()
            frozen = json.dumps(state)
            expected = batcher.next_batch()
            self.assertEqual(json.dumps(state), frozen)
            batcher.load_state_dict(state)      # go back in the same object
            self.assertEqual(batcher.next_batch(), expected)
            self.assertEqual(json.dumps(state), frozen)
            batcher.load_state_dict(state)      # one state can be used twice
            self.assertEqual(batcher.next_batch(), expected)

    def test_saving_does_not_change_the_run(self):
        data = numbered(A=60, B=60)
        for quiet, noisy in zip(make_both(FakeRegistry(data), {"A": 2, "B": 1}, 4),
                                make_both(FakeRegistry(data), {"A": 2, "B": 1}, 4)):
            for _ in range(10):
                noisy.state_dict()
                self.assertEqual(noisy.next_batch(), quiet.next_batch())

    def test_bad_states_change_nothing(self):
        data = numbered(A=50, B=50)
        for batcher, twin in zip(make_both(FakeRegistry(data), {"A": 2, "B": 1}, 4),
                                 make_both(FakeRegistry(data), {"A": 2, "B": 1}, 4)):
            batcher.next_batch()
            twin.next_batch()
            good = through_json(batcher.state_dict())
            bad = [None, [], {}]
            bad += [{k: v for k, v in good.items() if k != key} for key in good]
            bad += [dict(good, batch_size=5), dict(good, weights={"A": 0, "B": 1}),
                    dict(good, weights={}), dict(good, positions={"A": 1}),
                    dict(good, positions={"A": -1, "B": 0}),
                    dict(good, positions={"A": 1.0, "B": 0})]
            if "schedule" in good:   # the layout of the reference solution
                bad += [dict(good, schedule=s) for s in
                        (None, {"A": 1, "B": 1}, {"A": 9, "B": -9}, {"A": 3, "B": -3}, {"A": 0}, [3, [1, 2]])]
            for state in bad:
                with self.subTest(state=str(state)[:80]), self.assertRaises(ValueError):
                    batcher.load_state_dict(state)
            for _ in range(3):
                self.assertEqual(batcher.next_batch(), twin.next_batch())

    def test_exact_and_stochastic_states_do_not_mix(self):
        exact, stochastic = make_both(FakeRegistry(numbered(A=9)), {"A": 1}, 2)
        with self.assertRaises(ValueError):
            exact.load_state_dict(stochastic.state_dict())
        with self.assertRaises(ValueError):
            stochastic.load_state_dict(exact.state_dict())


class TestPart3Exact(unittest.TestCase):
    def check_shares(self, weights, batch_size, batches):
        total = sum(weights.values())
        registry = FakeRegistry({name: [name] for name in weights})
        batcher = DataBatcher(registry, weights, batch_size, on_exhausted="wrap")
        seen = dict.fromkeys(weights, 0)
        for number in range(1, batches + 1):
            batch = batcher.next_batch()
            self.assertEqual(len(batch), batch_size)
            self.assertEqual(batch, sorted(batch))
            for name in batch:
                seen[name] += 1
            for name, weight in weights.items():
                ideal = Fraction(number * batch_size * weight, total)
                self.assertLess(abs(seen[name] - ideal), 1, (weights, batch_size, number))
        return seen

    def test_example_3(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=20, B=20, C=20)),
                              {"A": 1, "B": 1, "C": 1}, 4)
        self.assertEqual(batcher.next_batch(), ["A0", "A1", "B0", "C0"])
        self.assertEqual(batcher.next_batch(), ["A2", "B1", "B2", "C1"])
        self.assertEqual(batcher.next_batch(), ["A3", "B3", "C2", "C3"])
        self.assertEqual(batcher.next_batch(), ["A4", "A5", "B4", "C4"])

    def test_batch_smaller_than_total_weight(self):
        self.assertEqual(self.check_shares({"A": 98, "B": 1, "C": 1}, 1, 100),
                         {"A": 98, "B": 1, "C": 1})

    def test_more_datasets_than_slots(self):
        weights = {name: 1 for name in "ABCDEFGHIJ"}
        self.assertEqual(self.check_shares(weights, 3, 10), dict.fromkeys(weights, 3))

    def test_strict_bound_on_a_hard_mix(self):
        weights = dict(zip("ABCDEFG", [3, 1, 28, 1, 23, 3, 10]))
        self.assertEqual(self.check_shares(weights, 1, 69), weights)

    def test_huge_weights_need_exact_integers(self):
        big = 10 ** 30
        self.check_shares({"A": big + 1, "B": big, "C": 1}, 3, 200)

    def test_random_mixes_stay_within_one_example(self):
        rng = random.Random(99)
        for _ in range(250):
            weights = {n: rng.randint(1, 15) for n in "ABCDEF"[:rng.randint(1, 6)]}
            batch_size = rng.randint(1, 20)
            total = sum(weights.values())
            seen = self.check_shares(weights, batch_size, total)
            self.assertEqual(seen, {n: batch_size * w for n, w in weights.items()})


class TestPart3Stochastic(unittest.TestCase):
    def test_seed_fixes_the_run(self):
        data = numbered(A=500, B=500)
        def run(seed):
            batcher = StochasticDataBatcher(FakeRegistry(data), {"A": 2, "B": 1}, 7, seed=seed)
            return [batcher.next_batch() for _ in range(20)]
        self.assertEqual(run(1), run(1))
        self.assertNotEqual(run(1), run(2))

    def test_global_random_module_has_no_effect(self):
        data = numbered(A=500, B=500)
        runs = []
        for global_seed in (1, 2):
            batcher = StochasticDataBatcher(FakeRegistry(data), {"A": 2, "B": 1}, 7, seed=3)
            run = []
            for _ in range(10):
                random.seed(global_seed)
                run.append(batcher.next_batch())
            runs.append(run)
        self.assertEqual(runs[0], runs[1])

    def test_frequencies(self):
        weights = {"A": 1, "B": 5, "C": 1, "D": 3}
        batcher = StochasticDataBatcher(FakeRegistry({n: [n] for n in weights}),
                                        weights, 100, seed=8, on_exhausted="wrap")
        counts = dict.fromkeys(weights, 0)
        for _ in range(400):
            batch = batcher.next_batch()
            self.assertEqual(len(batch), 100)
            for name in batch:
                counts[name] += 1
        for name, weight in weights.items():
            share = weight / 10
            five_sigma = 5 * (40000 * share * (1 - share)) ** 0.5
            self.assertLess(abs(counts[name] - 40000 * share), five_sigma)

    def test_each_dataset_is_read_in_its_own_order(self):
        data = numbered(A=300, B=300)
        batcher = StochasticDataBatcher(FakeRegistry(data), {"A": 1, "B": 1}, 9, seed=0)
        flat = [example for _ in range(20) for example in batcher.next_batch()]
        for name in "AB":
            mine = [example for example in flat if example[0] == name]
            self.assertEqual(mine, data[name][:len(mine)])


class TestExhaustion(unittest.TestCase):
    def test_example_4_stop(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=9, B=3)), {"A": 1, "B": 1}, 4)
        self.assertEqual(batcher.next_batch(), ["A0", "A1", "B0", "B1"])
        before = batcher.state_dict()
        for _ in range(2):      # the error repeats and nothing is lost
            with self.assertRaises(DatasetExhausted) as caught:
                batcher.next_batch()
            self.assertEqual(caught.exception.name, "B")
            self.assertEqual(batcher.state_dict(), before)
        batcher.set_weights({"A": 1})
        self.assertEqual(batcher.next_batch(), ["A2", "A3", "A4", "A5"])

    def test_example_4_wrap(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=9, B=3)), {"A": 1, "B": 1}, 4,
                              on_exhausted="wrap")
        batcher.next_batch()
        self.assertEqual(batcher.next_batch(), ["A2", "A3", "B2", "B0"])

    def test_exact_end_is_not_an_error(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=4)), {"A": 1}, 2)
        batcher.next_batch()
        self.assertEqual(batcher.next_batch(), ["A2", "A3"])
        with self.assertRaises(DatasetExhausted):
            batcher.next_batch()

    def test_wrap_several_times_in_one_batch(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=2)), {"A": 1}, 5, on_exhausted="wrap")
        self.assertEqual(batcher.next_batch(), ["A0", "A1", "A0", "A1", "A0"])
        self.assertEqual(batcher.next_batch(), ["A1", "A0", "A1", "A0", "A1"])

    def test_resume_exactly_at_the_end_of_a_dataset(self):
        data = numbered(A=4)
        for policy in ("stop", "wrap"):
            whole = DataBatcher(FakeRegistry(data), {"A": 1}, 2, on_exhausted=policy)
            whole.next_batch()
            whole.next_batch()
            resumed = DataBatcher(FakeRegistry(data), {"A": 1}, 2, on_exhausted=policy)
            resumed.load_state_dict(through_json(whole.state_dict()))
            if policy == "wrap":
                self.assertEqual(resumed.next_batch(), ["A0", "A1"])
            else:
                with self.assertRaises(DatasetExhausted):
                    resumed.next_batch()

    def test_failed_batch_also_undoes_a_wrap(self):
        # A wraps first, and then the empty dataset B ends the batch.
        registry = FakeRegistry(numbered(A=3, B=0))
        batcher = DataBatcher(registry, {"A": 1}, 2, on_exhausted="wrap")
        batcher.next_batch()
        batcher.set_weights({"A": 1, "B": 1})
        before = batcher.state_dict()
        for _ in range(2):
            with self.assertRaises(DatasetExhausted) as caught:
                batcher.next_batch()
            self.assertEqual(caught.exception.name, "B")
            self.assertEqual(batcher.state_dict(), before)
        batcher.set_weights({"A": 1})
        self.assertEqual(batcher.next_batch(), ["A2", "A0"])

    def test_finished_passes_are_counted(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=2)), {"A": 1}, 5, on_exhausted="wrap")
        batcher.next_batch()
        state = batcher.state_dict()
        self.assertEqual(state["positions"], {"A": 1})
        if "epochs" in state:   # the layout of the reference solution
            self.assertEqual(state["epochs"], {"A": 2})

    def test_empty_dataset_raises_with_both_policies(self):
        for policy in ("stop", "wrap"):
            for batcher in make_both(FakeRegistry({"A": []}), {"A": 1}, 2, on_exhausted=policy):
                with self.assertRaises(DatasetExhausted):
                    batcher.next_batch()

    def test_failed_read_can_be_retried(self):
        data = numbered(A=60, B=60)
        for kind in range(2):
            registry = FakeRegistry(data)
            flaky = make_both(registry, {"A": 2, "B": 1}, 4)[kind]
            steady = make_both(FakeRegistry(data), {"A": 2, "B": 1}, 4)[kind]
            self.assertEqual(flaky.next_batch(), steady.next_batch())
            registry.fail_after = registry.reads + 2
            with self.assertRaises(OSError):
                flaky.next_batch()
            registry.fail_after = None
            for _ in range(5):
                self.assertEqual(flaky.next_batch(), steady.next_batch())


class TestChangingWeights(unittest.TestCase):
    def test_example_5(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=50, B=50, C=50)), {"A": 1, "B": 1}, 4)
        batcher.next_batch()
        batcher.set_weights({"A": 3, "C": 1})
        self.assertEqual(batcher.next_batch(), ["A2", "A3", "A4", "C0"])
        batcher.set_weights({"B": 1})       # B continues where it stopped
        self.assertEqual(batcher.next_batch(), ["B2", "B3", "B4", "B5"])

    def test_state_carries_the_changed_weights(self):
        data = numbered(A=90, B=90, C=90)
        for kind in range(2):
            batcher = make_both(FakeRegistry(data), {"A": 1, "B": 1}, 5)[kind]
            batcher.next_batch()
            batcher.set_weights({"A": 3, "C": 1})
            batcher.next_batch()
            resumed = make_both(FakeRegistry(data), {"A": 1, "B": 1}, 5)[kind]
            resumed.load_state_dict(through_json(batcher.state_dict()))
            for _ in range(6):
                self.assertEqual(resumed.next_batch(), batcher.next_batch())

    def test_old_rounding_debt_is_dropped(self):
        data = numbered(A=50, B=50)
        changed = DataBatcher(FakeRegistry(data), {"A": 1, "B": 1}, 3)
        self.assertEqual(count_by_name(changed.next_batch()), {"A": 2, "B": 1})
        changed.set_weights({"A": 1, "B": 1})
        self.assertEqual(count_by_name(changed.next_batch()), {"A": 2, "B": 1})

    def test_bad_weights_change_nothing(self):
        batcher = DataBatcher(FakeRegistry(numbered(A=9)), {"A": 1}, 2)
        with self.assertRaises(ValueError):
            batcher.set_weights({"A": 0})
        self.assertEqual(batcher.next_batch(), ["A0", "A1"])


class TestSharding(unittest.TestCase):
    def test_example_6(self):
        registry = FakeRegistry(numbered(A=7))
        self.assertEqual(list(ShardedRegistry(registry, 0, 3).get_iterator("A")),
                         ["A0", "A3", "A6"])
        self.assertEqual(list(ShardedRegistry(registry, 2, 3).get_iterator("A", offset=1)),
                         ["A5"])

    def test_every_offset_against_a_slice(self):
        for size in range(8):
            data = numbered(A=size)
            for world_size in range(1, 5):
                for rank in range(world_size):
                    shard = ShardedRegistry(FakeRegistry(data), rank, world_size)
                    expected = data["A"][rank::world_size]
                    for offset in range(size + 2):
                        self.assertEqual(list(shard.get_iterator("A", offset)),
                                         expected[offset:])

    def test_ranks_share_no_example_and_resume(self):
        data = numbered(A=200, B=200)
        weights = {"A": 2, "B": 1}
        seen = []
        for rank in range(4):
            batcher = DataBatcher(ShardedRegistry(FakeRegistry(data), rank, 4), weights, 5)
            for _ in range(6):
                seen += batcher.next_batch()
            resumed = DataBatcher(ShardedRegistry(FakeRegistry(data), rank, 4), weights, 5)
            resumed.load_state_dict(batcher.state_dict())
            self.assertEqual(resumed.next_batch(), batcher.next_batch())
        self.assertEqual(len(seen), 120)
        self.assertEqual(set(seen), set(data["A"][:80] + data["B"][:40]))

    def test_bad_arguments(self):
        registry = FakeRegistry(numbered(A=3))
        for rank, world_size in ((-1, 2), (2, 2), (0, 0), (0, -1), (True, 2), (0, 1.0)):
            with self.subTest(rank=rank, world_size=world_size), self.assertRaises(ValueError):
                ShardedRegistry(registry, rank, world_size)
        with self.assertRaises(ValueError):
            ShardedRegistry(registry, 0, 2).get_iterator("A", offset=-1)


if __name__ == "__main__":
    unittest.main()
