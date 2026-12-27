import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from solution import LRU, AccessLogLRU, BoundedLogLRU, DurableLRU, simple_key


class Recorder:
    """Makes named functions and records every real run."""

    def __init__(self):
        self.runs = []

    def make(self, name, body=lambda *args, **kwargs: [args, kwargs]):
        def func(*args, **kwargs):
            self.runs.append((name, args, kwargs))
            return body(*args, **kwargs)
        func.__name__ = name
        return func


class BruteLRU:
    """A plain list of [argument, value] pairs, oldest first. It never crashes."""

    def __init__(self, capacity):
        self.capacity = capacity
        self.pairs = []

    def call(self, arg, value):
        for i, pair in enumerate(self.pairs):
            if pair[0] == arg:
                self.pairs.append(self.pairs.pop(i))
                return True
        self.pairs.append([arg, value])
        if len(self.pairs) > self.capacity:
            self.pairs.pop(0)
        return False

    def values(self):
        return [value for _, value in self.pairs]


def values(cache):
    return [value for _, value in cache.items()]


class TempFolder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "cache.log")
        self.rec = Recorder()
        self.same = self.rec.make("same", lambda x: x)

    def read(self):
        with open(self.path, "rb") as f:
            return f.read()

    def write(self, data):
        with open(self.path, "wb") as f:
            f.write(data)


class KeyTests(unittest.TestCase):
    def setUp(self):
        self.key = LRU(2).generate_key

    def test_source_example_keyword_order(self):
        self.assertEqual(self.key(a=1, b=2), self.key(b=2, a=1))
        self.assertEqual(simple_key("f", (), {"a": 1, "b": 2}),
                         simple_key("f", (), {"b": 2, "a": 1}))

    def test_simple_key_shape(self):
        self.assertEqual(simple_key("f", (1, "x"), {"b": 2, "a": [3]}),
                         ("f", '[1, "x"]', '{"a": [3], "b": 2}'))
        with self.assertRaises(TypeError):
            simple_key("f", ({1},), {})

    def test_nested_order_and_hashable(self):
        one = self.key([1, {"x": 1, "y": [2]}], opts={"p": {"q": 1, "r": 2}})
        two = self.key([1, {"y": [2], "x": 1}], opts={"p": {"r": 2, "q": 1}})
        self.assertEqual(one, two)
        hash(one)

    def test_different_arguments_give_different_keys(self):
        calls = [
            ((), {}), ((1,), {}), ((1.0,), {}), ((True,), {}), (("1",), {}), ((None,), {}),
            (("None",), {}), (([],), {}), (((),), {}), (({},), {}), ((set(),), {}),
            ((frozenset(),), {}), ((b"",), {}), (("",), {}), ((1, 2), {}), ((2, 1), {}),
            (((1, 2),), {}), (([1, 2],), {}), (({1, 2},), {}), (({1: 2},), {}),
            (({"1": 2},), {}), ((), {"a": 1}), ((("a", 1),), {}), (({"a": 1},), {}),
            (("a", 1), {}), (([["a", 1]],), {}), ((1,), {"a": 1}), ((["list"],), {}),
            ((["tuple"],), {}), ((), {"a": 2}), ((), {"b": 1}), ((b"ab",), {}), (("ab",), {}),
            ((["bytes", "ab"],), {}),
        ]
        keys = [self.key(*args, **kwargs) for args, kwargs in calls]
        self.assertEqual(len(set(keys)), len(calls))

    def test_mixed_dict_keys_and_unsupported_types(self):
        self.assertEqual(self.key({1: "a", "b": 2}), self.key({"b": 2, 1: "a"}))
        for bad in (object(), [object()], {"a": 1j}):
            with self.assertRaises(TypeError):
                self.key(bad)

    def test_lone_surrogates_do_not_match_the_joined_character(self):
        keys = {self.key("\ud83d\ude00"), self.key("\U0001f600"), self.key("\ud83d"),
                self.key(["str", "eda0bd"])}
        self.assertEqual(len(keys), 4)

    def test_two_nan_dictionary_keys_ignore_order(self):
        one, two = float("nan"), float("nan")
        self.assertEqual(self.key({one: 1, two: 2}), self.key({two: 2, one: 1}))

    def test_very_large_integers(self):
        big = 10 ** 5000
        keys = {self.key(big), self.key(-big), self.key(big + 1), self.key(hex(big)),
                self.key(["int", hex(big)])}
        self.assertEqual(len(keys), 5)

    def test_parameters_named_self_and_func(self):
        def f(**kwargs):
            return sorted(kwargs)
        self.assertEqual(LRU(1).call(f, self=1, func=2), ["func", "self"])

    def test_same_key_in_every_process(self):
        code = ("from solution import LRU; "
                "print(LRU(1).generate_key({'b', 'a', 'c', 'dd'}, z={'k', 'l', 'm'}))")
        here = os.path.dirname(os.path.abspath(__file__))
        seen = set()
        for seed in ("1", "2", "3"):
            out = subprocess.run([sys.executable, "-c", code], cwd=here, check=True,
                                 capture_output=True, text=True,
                                 env={**os.environ, "PYTHONHASHSEED": seed})
            seen.add(out.stdout)
        self.assertEqual(len(seen), 1)


class MemoryTests(TempFolder):
    def test_hit_refreshes_and_oldest_leaves(self):
        cache = LRU(2)
        for x in (1, 2, 1, 3, 1, 2):
            self.assertEqual(cache.call(self.same, x), x)
        self.assertEqual([args[0] for _, args, _ in self.rec.runs], [1, 2, 3, 2])
        self.assertEqual(values(cache), [1, 2])
        self.assertEqual(len(cache), 2)

    def test_functions_do_not_share_results(self):
        cache = LRU(4)
        self.assertEqual(cache.call(self.rec.make("inc", lambda x: x + 1), 1), 2)
        self.assertEqual(cache.call(self.rec.make("dec", lambda x: x - 1), 1), 0)

    def test_none_is_a_result(self):
        cache = LRU(1)
        nothing = self.rec.make("nothing", lambda: None)
        cache.call(nothing)
        self.assertIsNone(cache.call(nothing))
        self.assertEqual(len(self.rec.runs), 1)

    def test_exception_is_not_remembered(self):
        cache = LRU(1)
        cache.call(self.same, 7)
        bad = self.rec.make("bad", lambda: 1 // 0)
        for _ in range(2):
            with self.assertRaises(ZeroDivisionError):
                cache.call(bad)
        self.assertEqual(len(self.rec.runs), 3)
        self.assertEqual(values(cache), [7])

    def test_validation(self):
        for bad in (0, -1, True, 1.5, "2", None):
            with self.assertRaises(ValueError):
                LRU(bad)
        with self.assertRaises(TypeError):
            LRU(1).call(mock.sentinel.no_name)


class DurableTests(TempFolder):
    def make(self, capacity=3, **kwargs):
        return DurableLRU(capacity, self.path, **kwargs)

    def test_worked_example(self):
        cache = self.make(2)
        for x in "ABA":
            cache.call(self.same, x)
        again = self.make(2)
        self.assertEqual(values(again), ["B", "A"])
        again.call(self.same, "C")
        self.assertEqual(values(again), ["A", "C"])
        self.assertEqual(values(self.make(2)), ["A", "C"])

    def test_missing_and_empty_file(self):
        self.assertEqual(self.make().items(), [])
        self.write(b"")
        self.assertEqual(self.make().items(), [])

    def test_recovered_hit_does_not_run_the_function(self):
        value = {"t": (1, [2.5, None]), 3: {b"\n", "x\ny\u2028"}, "f": frozenset({1}), "b": True}
        big = self.rec.make("big", lambda *a, **k: value)
        self.make().call(big, [1], k={"a": 1, "b": 2})
        got = self.make().call(big, [1], k={"b": 2, "a": 1})
        self.assertEqual(got, value)
        self.assertEqual(list(got), list(value))
        self.assertIs(type(got["t"]), tuple)
        self.assertIs(type(got["f"]), frozenset)
        self.assertEqual(len(self.rec.runs), 1)

    def test_unusual_values_come_back_unchanged(self):
        cases = ["\ud83d\ude00", "\U0001f600", "\ud800", 10 ** 5000, -10 ** 5000, 2 ** 1000,
                 -0.0, float("inf"), "", b"", ["int", "0x1"], ["str", "41"]]
        for value in cases:
            cache = self.make(9)
            cache.call(self.same, value)
            self.assertEqual(values(self.make(9))[-1], value)
            self.assertEqual(self.make(9).items(), cache.items())

    def test_caller_cannot_change_the_cache(self):
        cache = self.make()
        make_list = self.rec.make("make_list", lambda: [1])
        cache.call(make_list).append(2)
        cache.call(make_list).append(3)
        self.assertEqual(cache.call(make_list), [1])
        self.assertEqual(cache.items(), self.make().items())

    def test_unsupported_result_changes_nothing(self):
        cache = self.make()
        cache.call(self.same, 1)
        before = self.read()
        with self.assertRaises(TypeError):
            cache.call(self.rec.make("obj", object))
        self.assertEqual((values(cache), self.read()), ([1], before))

    def test_deep_result_is_stored_and_loaded_or_rejected(self):
        def nested(depth):
            value = 0
            for level in range(depth):
                value = [value] if level % 2 else {"k": value}
            return value

        cache = self.make()
        deepest = self.rec.make("deepest", lambda: nested(100))
        cache.call(deepest)
        self.assertEqual(cache.call(deepest), nested(100))
        self.assertEqual(self.make().items(), cache.items())
        before = self.read()
        for depth in (101, 500, 5000):
            with self.assertRaises(TypeError):
                cache.call(self.rec.make("deeper", lambda: nested(depth)))
        self.assertEqual(self.read(), before)
        self.assertEqual(self.make().items(), cache.items())

    def test_cut_at_every_byte_then_keep_going(self):
        cache, states, sizes = self.make(2), [[]], [0]
        for x in (1, 2, 1, "three\n", 1, 4):
            cache.call(self.same, x)
            states.append(cache.items())
            sizes.append(os.path.getsize(self.path))
        data = self.read()
        for cut in range(len(data) + 1):
            self.write(data[:cut])
            again = self.make(2, sync=False)
            self.assertEqual(again.items(), states[sum(s <= cut for s in sizes) - 1], cut)
            again.call(self.same, "new")
            self.assertEqual(self.make(2, sync=False).items(), again.items(), cut)

    def test_bad_last_line_is_dropped(self):
        cache = self.make()
        cache.call(self.same, 1)
        good = self.read()
        for tail in (b"garbage\n", b"\0\0\0\0", b"{}\n", b"[]\n", b"\xff\n", b"\n"):
            self.write(good + tail)
            self.assertEqual(values(self.make()), [1], tail)
            self.assertEqual(self.read(), good)

    def test_bad_middle_line_is_an_error(self):
        cache = self.make()
        for x in (1, 2, 3):
            cache.call(self.same, x)
        lines = self.read().splitlines(keepends=True)
        damaged = lines[0] + b"garbage\n" + lines[2]
        self.write(damaged)
        with self.assertRaises(ValueError):
            self.make()
        self.assertEqual(self.read(), damaged)

    def test_failed_sync_changes_nothing(self):
        cache = self.make()
        cache.call(self.same, 1)
        cache.call(self.same, 2)
        before = (cache.items(), self.read())
        for x in (1, 3):  # one hit and one miss
            with mock.patch("os.fsync", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    cache.call(self.same, x)
            self.assertEqual((cache.items(), self.read()), before)
        cache.call(self.same, 3)
        self.assertEqual(values(self.make()), [1, 2, 3])

    def test_sync_flag(self):
        for sync in (True, False):
            cache = self.make(sync=sync)
            for x in (1, 1):
                with mock.patch("os.fsync") as fsync:
                    cache.call(self.same, x)
                self.assertEqual(fsync.called, sync)

    def test_write_cost_does_not_grow_with_the_cache(self):
        for cls in (DurableLRU, AccessLogLRU):
            growth = []
            for size in (10, 500):
                self.write(b"")
                cache = cls(size, self.path, sync=False)
                for x in range(1000, 1000 + size):
                    cache.call(self.same, x)
                before = os.path.getsize(self.path)
                cache.call(self.same, 1000)  # hit
                cache.call(self.same, 9999)  # miss with an eviction
                growth.append(os.path.getsize(self.path) - before)
            self.assertEqual(growth[0], growth[1])

    def test_reopen_with_another_capacity(self):
        cache = self.make(3)
        for x in (1, 2, 3, 1):
            cache.call(self.same, x)
        self.assertEqual(values(self.make(2)), [3, 1])
        self.assertEqual(values(self.make(1)), [1])
        self.assertEqual(values(self.make(9)), [2, 3, 1])

    def test_recursive_function(self):
        cache = self.make(50)

        def fib(n):
            self.rec.runs.append(n)
            return n if n < 2 else cache.call(fib, n - 1) + cache.call(fib, n - 2)
        self.assertEqual(cache.call(fib, 30), 832040)
        self.assertEqual(len(self.rec.runs), 31)
        self.assertEqual(self.make(50).items(), cache.items())

    def test_process_that_really_dies(self):
        code = ("import os, sys\n"
                "from solution import DurableLRU\n"
                "def same(x): return x\n"
                "cache = DurableLRU(2, sys.argv[1])\n"
                "for x in (1, 2, 1): cache.call(same, x)\n"
                "os._exit(9)\n")
        here = os.path.dirname(os.path.abspath(__file__))
        done = subprocess.run([sys.executable, "-c", code, self.path], cwd=here)
        self.assertEqual(done.returncode, 9)
        self.assertEqual(values(self.make(2)), [2, 1])


class AccessLogTests(TempFolder):
    def test_one_record_per_access(self):
        cache = AccessLogLRU(2, self.path)
        for x in ("A", "B", "A"):
            cache.call(self.same, x)
        records = [json.loads(line) for line in self.read().splitlines()]
        self.assertEqual(len(records), 3)
        for record in records:
            self.assertEqual(set(record), {"key", "value"})
        self.assertEqual(records[0], records[2])
        self.assertEqual(values(AccessLogLRU(2, self.path)), ["B", "A"])

    def test_last_written_value_wins(self):
        cache = AccessLogLRU(3, self.path)
        cache.call(self.same, "old")
        cache.call(self.same, "other")
        first = json.loads(self.read().splitlines()[0])
        first["value"] = "new"
        self.write(self.read() + json.dumps(first).encode() + b"\n")
        self.assertEqual(values(AccessLogLRU(3, self.path)), ["other", "new"])


class BoundedLogTests(TempFolder):
    def make(self, capacity=2, max_records=4):
        return BoundedLogLRU(capacity, self.path, max_records)

    def test_file_stays_short(self):
        cache, counts = self.make(), []
        for x in (1, 2, 1, 2, 1, 3, 3, 1, 1):
            cache.call(self.same, x)
            counts.append(self.read().count(b"\n"))
            self.assertEqual(self.make().items(), cache.items())
        self.assertLessEqual(max(counts), 4)

    def test_long_file_is_shortened_at_startup(self):
        cache = DurableLRU(2, self.path)
        for x in (1, 2, 3, 2, 2, 2):
            cache.call(self.same, x)
        self.assertEqual(self.make().items(), cache.items())
        self.assertLessEqual(self.read().count(b"\n"), 4)

    def test_crash_during_the_swap(self):
        cache = self.make()
        for x in (1, 2, 1, 2):
            cache.call(self.same, x)
        with mock.patch("os.replace", side_effect=OSError("crash")):
            with self.assertRaises(OSError):
                cache.call(self.same, 1)
        self.assertEqual(values(self.make()), [2, 1])

    def test_rejected_limit_leaves_the_file_alone(self):
        cache = DurableLRU(2, self.path)
        cache.call(self.same, 1)
        data = self.read() + b'{"op":"se'
        self.write(data)
        with self.assertRaises(ValueError):
            self.make(2, 3)
        self.assertEqual(self.read(), data)

    def test_validation(self):
        for bad in (3, 0, -4, True, 4.0):
            with self.assertRaises(ValueError):
                self.make(2, bad)
        self.make(2, 4)


class RandomTests(TempFolder):
    def test_random_crashes_match_a_cache_that_never_crashes(self):
        rng = random.Random(6)
        for trial in range(90):
            capacity = rng.randint(1, 5)
            makers = [
                lambda: DurableLRU(capacity, self.path, sync=False),
                lambda: AccessLogLRU(capacity, self.path, sync=False),
                lambda: BoundedLogLRU(capacity, self.path, 2 * capacity + trial % 4, sync=False),
            ]
            make = makers[trial % 3]
            self.write(b"")
            cache, brute = make(), BruteLRU(capacity)
            for _ in range(60):
                x = rng.randint(0, 7)
                runs = len(self.rec.runs)
                self.assertEqual(cache.call(self.same, x), x)
                hit = brute.call(x, x)
                self.assertEqual(len(self.rec.runs) == runs, hit)
                if rng.random() < 0.3:
                    if rng.random() < 0.5:  # the crash also cut a later write short
                        with open(self.path, "ab") as f:
                            f.write(b'{"op":"set","ke')
                    cache = make()
                self.assertEqual(values(cache), brute.values())


if __name__ == "__main__":
    unittest.main()
