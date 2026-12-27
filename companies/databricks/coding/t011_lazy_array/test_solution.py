import itertools
import random
import unittest

from solution import LazyArray, LazyStream, SearchableLazyArray


class Recorder:
    """Wraps a function and logs (name, argument) for every call."""

    def __init__(self, name, fn, log):
        self.name, self.fn, self.log = name, fn, log

    def __call__(self, value):
        self.log.append((self.name, value))
        return self.fn(value)


def explode(value):
    raise AssertionError(f"evaluated {value!r} too early")


# Two wrong implementations. They return correct output, so only the laziness
# checks can reject them. This is how we test the tests.
class EagerArray:
    def __init__(self, source):
        self.items = list(source)

    def map(self, fn):
        return EagerArray(fn(x) for x in self.items)

    def get(self, index):
        return self.items[index]

    def index_of(self, target):
        return self.items.index(target) if target in self.items else -1

    def to_list(self):
        return list(self.items)

    def __len__(self):
        return len(self.items)

    def __iter__(self):
        return iter(self.items)


class AllAtOnceArray(EagerArray):
    """Records map, but the first read of any element evaluates them all."""

    def __init__(self, source, fn=None):
        self.source, self.fn, self.done = source, fn, None

    @property
    def items(self):
        if self.done is None:
            self.done = [self.fn(x) if self.fn else x for x in self.source]
        return self.done

    def map(self, fn):
        return AllAtOnceArray(self, fn)

    def __len__(self):
        return len(self.source)


def output_is_right(cls):
    a = cls([1, 2, 3, 4]).map(lambda x: x * 2).map(lambda x: x + 1)
    return (a.to_list() == [3, 5, 7, 9] and a.get(2) == 7
            and a.index_of(5) == 1 and a.index_of(4) == -1 and len(a) == 4)


def map_runs_nothing(cls):
    log = []
    len(cls([1, 2, 3]).map(Recorder("f", lambda x: x, log)))
    return log == []


def get_touches_one_position(cls):
    log = []
    cls([1, 2, 3]).map(Recorder("f", lambda x: x, log)).get(1)
    return log == [("f", 2)]


class ArrayContract:
    """Runs against both array classes."""

    cls = None

    def setUp(self):
        self.log = []

    def rec(self, name, fn):
        return Recorder(name, fn, self.log)

    def take_log(self):
        calls = list(self.log)
        self.log.clear()
        return calls

    def test_table_examples(self):
        b = self.cls([1, 2, 3, 4]).map(self.rec("double", lambda x: 2 * x))
        self.assertEqual(self.take_log(), [])
        self.assertEqual(b.get(2), 6)
        self.assertEqual(self.take_log(), [("double", 3)])
        self.assertEqual(b.get(2), 6)
        self.assertEqual(self.take_log(), [])
        self.assertEqual(b.index_of(4), 1)
        self.assertEqual(self.take_log(), [("double", 1), ("double", 2)])
        self.assertEqual(b.to_list(), [2, 4, 6, 8])
        self.assertEqual(self.take_log(), [("double", 4)])
        self.assertEqual(b.index_of(5), -1)
        self.assertEqual(self.take_log(), [])

    def test_chain_example_order(self):
        c = (self.cls([1, 2]).map(self.rec("double", lambda x: 2 * x))
             .map(self.rec("add_one", lambda x: x + 1)))
        self.assertEqual(c.get(0), 3)
        self.assertEqual(self.take_log(), [("double", 1), ("add_one", 2)])

    def test_branches_share_work(self):
        m = self.cls([1, 2]).map(self.rec("double", lambda x: 2 * x))
        p = m.map(self.rec("add_one", lambda x: x + 1))
        q = m.map(self.rec("negate", lambda x: -x))
        self.assertEqual((p.get(0), q.get(0)), (3, -2))
        self.assertEqual(self.take_log(),
                         [("double", 1), ("add_one", 2), ("negate", 2)])

    def test_laziness_and_output_checks(self):
        for check in (output_is_right, map_runs_nothing,
                      get_touches_one_position):
            self.assertTrue(check(self.cls), check.__name__)

    def test_map_len_and_iter_do_not_evaluate(self):
        a = self.cls([1, 2, 3]).map(explode).map(explode)
        self.assertEqual(len(a), 3)
        iter(a)

    def test_later_positions_stay_untouched(self):
        a = self.cls([4, 5, 0]).map(lambda x: 20 // x)  # position 2 would raise
        self.assertEqual(a.index_of(4), 1)
        self.assertEqual(a.get(0), 5)

    def test_iteration_is_one_at_a_time(self):
        a = self.cls("abc").map(self.rec("f", str.upper))
        events = self.log
        for value in a:
            events.append(("body", value))
            if value == "B":
                break
        self.assertEqual(self.take_log(),
                         [("f", "a"), ("body", "A"), ("f", "b"), ("body", "B")])
        self.assertEqual(list(a), ["A", "B", "C"])
        self.assertEqual(self.take_log(), [("f", "c")])

    def test_two_iterators_are_independent(self):
        a = self.cls([1, 2]).map(self.rec("f", lambda x: x * 10))
        one, two = iter(a), iter(a)
        self.assertEqual([next(one), next(one), next(two), next(two)],
                         [10, 20, 10, 20])
        self.assertEqual(len(self.log), 2)

    def test_map_leaves_the_original_alone(self):
        a = self.cls([1, 2])
        b = a.map(lambda x: x + 1)
        self.assertIsInstance(b, self.cls)
        self.assertEqual((b.to_list(), a.to_list()), ([2, 3], [1, 2]))

    def test_none_is_remembered(self):
        a = self.cls([1]).map(self.rec("f", lambda x: None))
        self.assertIsNone(a.get(0))
        self.assertIsNone(a.get(0))
        self.assertEqual(a.index_of(None), 0)
        self.assertEqual(len(self.log), 1)

    def test_empty(self):
        a = self.cls([]).map(explode)
        self.assertEqual((len(a), a.to_list(), a.index_of(1)), (0, [], -1))
        with self.assertRaises(ValueError):
            a.get(0)

    def test_bad_index_raises_before_evaluation(self):
        a = self.cls([1, 2, 3]).map(self.rec("f", lambda x: x))
        for bad in (-1, -3, 3, 100, True, 1.0, "0", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                a.get(bad)
        self.assertEqual(self.log, [])
        self.assertEqual(a.get(2), 3)

    def test_map_rejects_non_callable_at_once(self):
        with self.assertRaises(TypeError):
            self.cls([1]).map(3)

    def test_source_is_copied(self):
        items = [1, 2]
        a = self.cls(items).map(lambda x: x)
        items[0] = 9
        items.append(3)
        self.assertEqual(a.to_list(), [1, 2])
        self.assertEqual(self.cls(x for x in (1, 2)).to_list(), [1, 2])

    def test_to_list_returns_a_new_list(self):
        a = self.cls([1, 2])
        a.to_list().append(3)
        self.assertEqual(a.to_list(), [1, 2])

    def test_duplicates_give_the_smallest_position(self):
        a = self.cls([3, 1, 1, 3]).map(lambda x: x)
        self.assertEqual((a.index_of(1), a.index_of(3), a.index_of(1)), (1, 0, 1))

    def test_match_at_last_position(self):
        self.assertEqual(self.cls([5, 6, 7]).index_of(7), 2)

    def test_nan_never_matches(self):
        nan = float("nan")
        a = self.cls([nan, 1.0])
        self.assertEqual((a.index_of(nan), a.index_of(1.0), a.index_of(nan)),
                         (-1, 1, -1))

    def test_unhashable_values_and_targets(self):
        a = self.cls([1, [2], {3}]).map(self.rec("f", lambda x: x))
        self.assertEqual(a.index_of([2]), 1)
        self.assertEqual(a.index_of(frozenset({3})), 2)
        self.assertEqual((a.index_of(1), a.index_of(9)), (0, -1))
        self.assertEqual(len(self.log), 3)

    def test_failure_is_not_remembered(self):
        state = {"broken": True}

        def flaky(x):
            if state["broken"] and x == 4:
                raise TypeError("not ready")
            return x + 1

        a = (self.cls([1, 2, 3]).map(self.rec("double", lambda x: 2 * x))
             .map(self.rec("flaky", flaky)))
        with self.assertRaises(TypeError):
            a.index_of(7)
        self.assertEqual(self.take_log(), [("double", 1), ("flaky", 2),
                                           ("double", 2), ("flaky", 4)])
        state["broken"] = False
        self.assertEqual(a.index_of(7), 2)
        self.assertEqual(self.take_log(),
                         [("flaky", 4), ("double", 3), ("flaky", 6)])

    def test_stop_iteration_does_not_shorten_the_output(self):
        def stop_at_two(x):
            if x == 2:
                raise StopIteration
            return x

        a = self.cls([1, 2, 3]).map(stop_at_two)
        with self.assertRaises(RuntimeError):
            a.to_list()
        with self.assertRaises(StopIteration):
            a.get(1)
        self.assertEqual((a.get(0), a.get(2)), (1, 3))

    def test_equal_values_of_different_types(self):
        a = self.cls([0, False, 1.0, True, 1, ""])
        self.assertEqual([a.index_of(v) for v in (False, True, 1, 0.0, "", None)],
                         [0, 2, 2, 0, 5, -1])

    def test_unhashable_value_after_a_search_has_started(self):
        a = self.cls([1, 2, [3], 2, 4]).map(self.rec("f", lambda x: x))
        self.assertEqual(a.index_of(2), 1)
        self.assertEqual((a.index_of(4), a.index_of(2), a.index_of([3])), (4, 1, 2))
        self.assertEqual(len(self.log), 5)

    def test_long_chain(self):
        a = self.cls([0, 10])
        for _ in range(5000):
            a = a.map(lambda x: x + 1)
        self.assertEqual(a.get(1), 5010)
        self.assertEqual(a.index_of(5000), 0)

    def test_random_against_model(self):
        rng = random.Random(11)
        for _ in range(300):
            source = [rng.randrange(7) for _ in range(rng.randrange(7))]
            log, expected_log = [], []
            real = [self.cls(source)]
            # Model node: (parent id, fn, all values, positions already known).
            model = [(None, None, source, set(range(len(source))))]

            def touch(node, i):
                parent, _, _, known = model[node]
                if i not in known:
                    touch(parent, i)
                    expected_log.append((node, model[parent][2][i]))
                    known.add(i)

            for _ in range(25):
                node = rng.randrange(len(real))
                values = model[node][2]
                op = rng.choice(("map", "get", "find", "find", "iter"))
                if op == "map" and len(real) < 8:
                    mul, add = rng.randrange(7), rng.randrange(7)
                    fn = lambda x, m=mul, b=add: (m * x + b) % 7
                    real.append(real[node].map(Recorder(len(real), fn, log)))
                    model.append((node, fn, [fn(v) for v in values], set()))
                elif op == "get" and values:
                    i = rng.randrange(len(values))
                    touch(node, i)
                    self.assertEqual(real[node].get(i), values[i])
                elif op == "find":
                    target = rng.randrange(8)
                    want = values.index(target) if target in values else -1
                    stop = want + 1 if want >= 0 else len(values)
                    for i in range(stop):
                        touch(node, i)
                    self.assertEqual(real[node].index_of(target), want)
                elif op == "iter":
                    count = rng.randrange(len(values) + 1)
                    for i in range(count):
                        touch(node, i)
                    got = list(itertools.islice(real[node], count))
                    self.assertEqual(got, values[:count])
                # The exact calls, in order, must match after every operation.
                self.assertEqual(log, expected_log)


class LazyArrayTest(ArrayContract, unittest.TestCase):
    cls = LazyArray


class CountedValue:
    comparisons = 0

    def __init__(self, number):
        self.number = number

    def __eq__(self, other):
        CountedValue.comparisons += 1
        return self.number == other.number

    def __hash__(self):
        return hash(self.number)


class SearchableLazyArrayTest(ArrayContract, unittest.TestCase):
    cls = SearchableLazyArray

    def test_repeated_search_does_not_compare_again(self):
        a = SearchableLazyArray(range(1000)).map(CountedValue)
        self.assertEqual(a.index_of(CountedValue(600)), 600)
        CountedValue.comparisons = 0
        for n in range(601):
            self.assertEqual(a.index_of(CountedValue(n)), n)
        # Allow a few comparisons per search. Rescanning needs about 180,000.
        self.assertLess(CountedValue.comparisons, 601 * 10)
        self.assertEqual(a.index_of(CountedValue(-5)), -1)
        CountedValue.comparisons = 0
        self.assertEqual(a.index_of(CountedValue(-6)), -1)
        self.assertLess(CountedValue.comparisons, 10)


class TestTheTests(unittest.TestCase):
    def test_wrong_versions_pass_on_output_but_fail_on_laziness(self):
        self.assertTrue(output_is_right(EagerArray))
        self.assertFalse(map_runs_nothing(EagerArray))
        self.assertTrue(output_is_right(AllAtOnceArray))
        self.assertTrue(map_runs_nothing(AllAtOnceArray))
        self.assertFalse(get_touches_one_position(AllAtOnceArray))


class LazyStreamTest(unittest.TestCase):
    def setUp(self):
        self.pulled = []

    def counted_source(self, items):
        for item in items:
            self.pulled.append(item)
            yield item

    def test_endless_source(self):
        s = (LazyStream(self.counted_source(itertools.count()))
             .map(lambda x: x * x).filter(lambda x: x % 2))
        self.assertEqual(self.pulled, [])
        self.assertEqual(s.first(3), [1, 9, 25])
        self.assertEqual(self.pulled, [0, 1, 2, 3, 4, 5])
        self.assertEqual(s.get(1), 9)
        self.assertEqual(s.index_of(25), 2)
        self.assertEqual(self.pulled, [0, 1, 2, 3, 4, 5])
        self.assertEqual(s.index_of(49), 3)
        self.assertEqual(self.pulled, [0, 1, 2, 3, 4, 5, 6, 7])

    def test_recording_and_first_zero_evaluate_nothing(self):
        s = LazyStream([1, 2]).map(explode).filter(explode)
        iter(s)
        self.assertEqual(s.first(0), [])

    def test_step_order_and_no_repeats(self):
        log = []
        s = (LazyStream([1, 2, 3])
             .filter(Recorder("odd", lambda x: x % 2, log))
             .map(Recorder("neg", lambda x: -x, log)))
        self.assertEqual(list(s), [-1, -3])
        want = [("odd", 1), ("neg", 1), ("odd", 2), ("odd", 3), ("neg", 3)]
        self.assertEqual(log, want)
        self.assertEqual(list(s), [-1, -3])
        self.assertEqual(log, want)

    def test_branches_share_the_source(self):
        base = LazyStream(iter([1, 2, 3, 4]))
        small = base.filter(lambda x: x < 3)
        big = base.filter(lambda x: x >= 3)
        one, two = iter(small), iter(big)
        self.assertEqual((next(one), next(two), next(one), next(two)),
                         (1, 3, 2, 4))
        self.assertEqual(list(base), [1, 2, 3, 4])

    def test_end_and_bad_arguments(self):
        s = LazyStream([1, 2])
        self.assertEqual((s.first(5), s.index_of(9), s.get(1)), ([1, 2], -1, 2))
        for bad in (2, -1, True, 0.0, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.get(bad)
        for bad in (-1, True, 1.0, None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.first(bad)
        with self.assertRaises(TypeError):
            s.map(None)
        with self.assertRaises(TypeError):
            s.filter(1)
        self.assertEqual(list(LazyStream([])), [])

    def test_first_returns_a_new_list(self):
        s = LazyStream([1, 2])
        s.first(1).append(9)
        self.assertEqual(s.first(2), [1, 2])

    def test_failed_item_is_tried_again(self):
        state = {"broken": True}

        def flaky(x):
            if state["broken"] and x == 2:
                raise RuntimeError("not ready")
            return x

        s = LazyStream([1, 2, 3]).map(flaky)
        with self.assertRaises(RuntimeError):
            list(s)
        state["broken"] = False
        self.assertEqual(list(s), [1, 2, 3])

    def test_failed_item_restarts_at_the_first_step(self):
        log, state = [], {"broken": True}

        def flaky(x):
            if state["broken"]:
                raise RuntimeError("not ready")
            return x

        s = LazyStream([1]).map(Recorder("first", lambda x: x + 1, log)).map(flaky)
        with self.assertRaises(RuntimeError):
            s.get(0)
        state["broken"] = False
        self.assertEqual((s.get(0), s.get(0)), (2, 2))
        self.assertEqual(log, [("first", 1), ("first", 1)])

    def test_random_against_eager_lists(self):
        rng = random.Random(12)
        for _ in range(500):
            want = [rng.randrange(10) for _ in range(rng.randrange(9))]
            s = LazyStream(iter(want))
            for _ in range(rng.randrange(5)):
                k = rng.randrange(1, 5)
                if rng.random() < 0.5:
                    want = [x + k for x in want]
                    s = s.map(lambda x, k=k: x + k)
                else:
                    want = [x for x in want if x % k == 0]
                    s = s.filter(lambda x, k=k: x % k == 0)
            count = rng.randrange(10)
            target = rng.randrange(12)
            self.assertEqual(s.first(count), want[:count])
            self.assertEqual(s.index_of(target),
                             want.index(target) if target in want else -1)
            self.assertEqual(list(s), want)


if __name__ == "__main__":
    unittest.main()
