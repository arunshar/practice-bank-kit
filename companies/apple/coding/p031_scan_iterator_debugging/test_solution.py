import random
import unittest
from bisect import bisect_left, bisect_right

from solution import DescendingScanIterator, LayeredScanIterator, ScanIterator


class MemoryStore:
    """The store from question.md, plus a read counter and planned failures."""

    def __init__(self, records=(), cap=1000):
        self.data = dict(records)
        self.cap = cap
        self.reads = 0
        self.fail_on = set()

    def _begin(self):
        self.reads += 1
        if self.reads in self.fail_on:
            raise OSError("planned read failure")

    def read_page(self, key, inclusive, limit):
        self._begin()
        keys = sorted(self.data)
        if key is None:
            i = 0
        else:
            i = bisect_left(keys, key) if inclusive else bisect_right(keys, key)
        return [(k, self.data[k]) for k in keys[i:i + min(limit, self.cap)]]

    def read_page_desc(self, key, inclusive, limit):
        self._begin()
        keys = sorted(self.data)
        if key is None:
            i = len(keys)
        else:
            i = bisect_right(keys, key) if inclusive else bisect_left(keys, key)
        return [(k, self.data[k]) for k in keys[:i][::-1][:min(limit, self.cap)]]


def drain(iterator, most=500):
    """Collect everything, but fail instead of hanging on an endless scan."""
    out = []
    for entry in iterator:
        out.append(entry)
        if len(out) > most:
            raise AssertionError("the scan does not end")
    return out


def brute(data, start, end):
    return [
        (k, data[k])
        for k in sorted(data)
        if data[k] is not None
        and (start is None or k >= start)
        and (end is None or k < end)
    ]


FRUIT = [("apple", "1"), ("banana", ""), ("cherry", None), ("date", None),
         ("elder", "5"), ("fig", "6"), ("grape", "7")]


class ExampleTests(unittest.TestCase):
    def test_example_1_middle_range(self):
        it = ScanIterator(MemoryStore(FRUIT), "banana", "grape", 2)
        self.assertEqual(drain(it), [("banana", ""), ("elder", "5"), ("fig", "6")])

    def test_example_2_open_range_every_page_size(self):
        want = [("apple", "1"), ("banana", ""), ("elder", "5"), ("fig", "6"), ("grape", "7")]
        for size in range(1, 10):
            self.assertEqual(drain(ScanIterator(MemoryStore(FRUIT), page_size=size)), want)

    def test_example_3_repeated_has_next(self):
        it = ScanIterator(MemoryStore(FRUIT), "elder", None, 2)
        self.assertEqual([it.has_next() for _ in range(3)], [True] * 3)
        self.assertEqual(next(it), ("elder", "5"))
        self.assertEqual(next(it), ("fig", "6"))

    def test_example_4_after_the_end(self):
        it = ScanIterator(MemoryStore(FRUIT), "fig", "grape", 2)
        self.assertEqual(next(it), ("fig", "6"))
        for _ in range(3):
            self.assertFalse(it.has_next())
            with self.assertRaises(StopIteration):
                next(it)

    def test_example_5_empty_string_bounds(self):
        self.assertEqual(drain(ScanIterator(MemoryStore(FRUIT), None, "", 2)), [])
        self.assertEqual(len(drain(ScanIterator(MemoryStore(FRUIT), "", None, 2))), 5)

    def test_example_6_descending(self):
        it = DescendingScanIterator(MemoryStore(FRUIT), "banana", "grape", 2)
        self.assertEqual(drain(it), [("fig", "6"), ("elder", "5"), ("banana", "")])

    def test_example_7_layers(self):
        newest = MemoryStore([("b", None), ("c", "new")])
        oldest = MemoryStore([("a", "1"), ("b", "2"), ("c", "old"), ("d", "4")])
        self.assertEqual(drain(LayeredScanIterator([newest, oldest], page_size=1)),
                         [("a", "1"), ("c", "new"), ("d", "4")])


class EdgeTests(unittest.TestCase):
    def test_empty_store_and_empty_ranges(self):
        for cls in (ScanIterator, DescendingScanIterator):
            self.assertEqual(drain(cls(MemoryStore())), [])
            for start, end in (("fig", "fig"), ("grape", "apple"), ("x", "z"), ("f", "fi")):
                self.assertEqual(drain(cls(MemoryStore(FRUIT), start, end, 2)), [])
        self.assertEqual(drain(LayeredScanIterator([])), [])
        self.assertEqual(drain(LayeredScanIterator([MemoryStore(), MemoryStore()])), [])

    def test_empty_or_reversed_range_reads_nothing(self):
        for cls in (ScanIterator, DescendingScanIterator):
            for start, end in (("fig", "fig"), ("grape", "apple")):
                store = MemoryStore(FRUIT)
                self.assertFalse(cls(store, start, end).has_next())
                self.assertEqual(store.reads, 0)

    def test_bounds_that_are_not_stored_or_are_deleted(self):
        self.assertEqual(drain(ScanIterator(MemoryStore(FRUIT), "az", "f", 2)),
                         [("banana", ""), ("elder", "5")])
        self.assertEqual(drain(ScanIterator(MemoryStore(FRUIT), "cherry", "elder", 1)), [])

    def test_everything_deleted(self):
        dead = [("k%02d" % i, None) for i in range(20)]
        for cls in (ScanIterator, DescendingScanIterator):
            self.assertEqual(drain(cls(MemoryStore(dead), page_size=3)), [])
            self.assertEqual(drain(cls(MemoryStore(dead + [("k10", "x")]), page_size=3)),
                             [("k10", "x")])

    def test_store_that_returns_short_pages(self):
        for cap in (1, 2, 3):
            it = ScanIterator(MemoryStore(FRUIT, cap=cap), page_size=5)
            self.assertEqual(drain(it), brute(dict(FRUIT), None, None))

    def test_bad_page_size(self):
        for bad in (0, -1, True, 2.0, None):
            with self.assertRaises(ValueError):
                ScanIterator(MemoryStore(FRUIT), page_size=bad)
            with self.assertRaises(ValueError):
                DescendingScanIterator(MemoryStore(FRUIT), page_size=bad)
            with self.assertRaises(ValueError):
                LayeredScanIterator([], page_size=bad)

    def test_finished_scan_ignores_new_keys(self):
        for make in (lambda s: ScanIterator(s, "a", "z", 2),
                     lambda s: LayeredScanIterator([s], "a", "z", 2)):
            store = MemoryStore([("b", "1")])
            it = make(store)
            self.assertEqual(drain(it), [("b", "1")])
            store.data["c"] = "2"
            reads = store.reads
            self.assertFalse(it.has_next())
            with self.assertRaises(StopIteration):
                next(it)
            self.assertEqual(store.reads, reads)

    def test_failed_read_can_be_retried(self):
        def collect(it):
            out, failures = [], 0
            for _ in range(200):
                try:
                    out.append(next(it))
                except OSError:
                    failures += 1
                except StopIteration:
                    return out, failures
            raise AssertionError("the scan does not end")

        want = brute(dict(FRUIT), None, None)
        for cls in (ScanIterator, DescendingScanIterator):
            store = MemoryStore(FRUIT)
            store.fail_on = {1, 3, 4}
            got, failures = collect(cls(store, page_size=2))
            self.assertEqual(sorted(got), want)
            self.assertEqual(failures, 3)
        old = MemoryStore(FRUIT)
        old.fail_on = {1, 3, 4}
        new = MemoryStore([("fig", None), ("hazel", "8")])
        new.fail_on = {2}
        got, failures = collect(LayeredScanIterator([new, old], page_size=2))
        self.assertEqual(got, [e for e in want if e[0] != "fig"] + [("hazel", "8")])
        self.assertEqual(failures, 4)

    def test_read_count(self):
        records = [("k%03d" % i, "v") for i in range(100)]
        for size in (1, 3, 7, 10, 100):
            for m in (0, 1, 9, 10, 50, 100):
                store = MemoryStore(records)
                it = ScanIterator(store, "k000", "k%03d" % m, size)
                self.assertEqual(store.reads, 0)
                self.assertEqual(len(drain(it)), m)
                self.assertLessEqual(store.reads, m // size + 2)


class AdversarialTests(unittest.TestCase):
    def test_deletion_in_a_middle_layer(self):
        new = MemoryStore([("b", "2"), ("", None)])
        middle = MemoryStore([("a", None), ("b", None), ("c", "")])
        old = MemoryStore([("", "0"), ("a", "1"), ("b", "1"), ("c", "1"), ("d", None)])
        for size in range(1, 6):
            it = LayeredScanIterator([new, middle, old], page_size=size)
            self.assertEqual(drain(it), [("b", "2"), ("c", "")])

    def test_repeated_has_next_reads_nothing_more(self):
        layered = lambda s, *rest: LayeredScanIterator([s], *rest)
        for make in (ScanIterator, DescendingScanIterator, layered):
            store = MemoryStore(FRUIT)
            it = make(store, None, None, 1)
            self.assertTrue(it.has_next())
            reads = store.reads
            self.assertTrue(all(it.has_next() for _ in range(50)))
            self.assertEqual(store.reads, reads)

    def test_two_iterators_on_one_store_are_independent(self):
        store = MemoryStore(FRUIT)
        first, second = ScanIterator(store, page_size=2), ScanIterator(store, page_size=3)
        pairs = [(next(first), next(second)) for _ in range(5)]
        self.assertTrue(all(a == b for a, b in pairs))
        self.assertFalse(first.has_next() or second.has_next())

    def test_keys_outside_ascii(self):
        # Python orders by code point, so U+FFFF comes before U+10000.
        data = {"\uffff": "1", "\U00010000": "2", "\u0663": "3", "3": "4"}
        for start, end in ((None, None), ("\uffff", None), (None, "\U00010000")):
            want = brute(data, start, end)
            self.assertEqual(drain(ScanIterator(MemoryStore(data), start, end, 1)), want)
            self.assertEqual(
                drain(DescendingScanIterator(MemoryStore(data), start, end, 1)), want[::-1])

    def test_default_page_size_is_100(self):
        records = [("k%03d" % i, "v") for i in range(150)]
        for make in (ScanIterator, DescendingScanIterator,
                     lambda store: LayeredScanIterator([store])):
            store = MemoryStore(records)
            it = make(store)
            for _ in range(100):
                next(it)
            self.assertEqual(store.reads, 1)
            next(it)
            self.assertEqual(store.reads, 2)

    def test_long_run_of_deleted_records(self):
        dead = {"k%05d" % i: None for i in range(3000)}
        dead["z"] = "end"
        self.assertEqual(drain(ScanIterator(MemoryStore(dead), page_size=1)), [("z", "end")])


class RandomTests(unittest.TestCase):
    def random_data(self, rng):
        keys = [a + b for a in ["", "a", "b", "c"] for b in ["", "a", "b", "c"]]
        chosen = rng.sample(sorted(set(keys)), rng.randint(0, 12))
        return {k: rng.choice([None, "", "x", "y"]) for k in chosen}

    def random_bound(self, rng):
        return rng.choice([None, "", "a", "ab", "b", "bb", "c", "cc", "d"])

    def test_against_brute_force_with_mixed_calls(self):
        rng = random.Random(31)
        for _ in range(3000):
            data = self.random_data(rng)
            start, end = self.random_bound(rng), self.random_bound(rng)
            size, cap = rng.randint(1, 5), rng.randint(1, 5)
            want = brute(data, start, end)
            for cls, expected in ((ScanIterator, want), (DescendingScanIterator, want[::-1])):
                it = cls(MemoryStore(data, cap), start, end, size)
                got = []
                while len(got) <= len(expected):
                    for _ in range(rng.randint(0, 2)):
                        self.assertEqual(it.has_next(), len(got) < len(expected))
                    try:
                        got.append(next(it))
                    except StopIteration:
                        break
                self.assertEqual(got, expected)

    def test_layers_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(1500):
            layers = [self.random_data(rng) for _ in range(rng.randint(0, 4))]
            merged = {}
            for layer in reversed(layers):
                merged.update(layer)
            start, end = self.random_bound(rng), self.random_bound(rng)
            it = LayeredScanIterator([MemoryStore(d, rng.randint(1, 4)) for d in layers],
                                     start, end, rng.randint(1, 4))
            self.assertEqual(drain(it), brute(merged, start, end))

    def test_writes_during_a_scan(self):
        rng = random.Random(33)
        for _ in range(500):
            # Even keys never change. Odd keys come and go during the scan.
            fixed = {"k%02d" % i: "s" for i in range(0, 40, 2)}
            store = MemoryStore(fixed)
            got = []
            for key, _ in ScanIterator(store, page_size=rng.randint(1, 5)):
                got.append(key)
                self.assertLess(len(got), 100)
                odd = "k%02d" % rng.randrange(1, 40, 2)
                action = rng.randrange(3)
                if action == 0:
                    store.data[odd] = "new"
                elif action == 1:
                    store.data[odd] = None
                else:
                    store.data.pop(odd, None)
            self.assertEqual(got, sorted(set(got)))
            self.assertTrue(set(fixed) <= set(got))


if __name__ == "__main__":
    unittest.main()
