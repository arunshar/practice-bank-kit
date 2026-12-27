"""Tests for n018. Each class is one step, like the unlocked test groups."""

import random
import sys
import threading
import time
import unittest

from solution import (
    AliasLoop,
    DnsError,
    NameNotFound,
    NoRecord,
    Record,
    Resolver,
    SourceFailure,
    StaticSource,
    normalize_name,
    resolve_first,
)


def a(value, ttl=60):
    return Record("A", value, ttl)


def cname(target, ttl=60):
    return Record("CNAME", target, ttl)


class FakeClock:
    def __init__(self):
        self.now = 1000

    def __call__(self):
        return self.now


class CountingSource:
    """A source over a plain dict that logs calls and can be made to fail."""

    def __init__(self, zone):
        self.zone = zone
        self.calls = []
        self.broken = set()
        self.log_lock = threading.Lock()

    def __call__(self, name):
        with self.log_lock:
            self.calls.append(name)
        if name in self.broken:
            raise SourceFailure(name)
        if name not in self.zone:
            raise NameNotFound(name)
        return list(self.zone[name])


class GatedSource(CountingSource):
    """Names in `gated` block until the test opens the gate."""

    def __init__(self, zone, gated):
        super().__init__(zone)
        self.gated = set(gated)
        self.gate = threading.Event()
        self.entered = threading.Event()

    def __call__(self, name):
        if name in self.gated:
            self.entered.set()
            if not self.gate.wait(5):
                raise RuntimeError("the gate never opened")
        return super().__call__(name)


def outcome(function, *args):
    """The answer, or the error class with the failing name."""
    try:
        return function(*args)
    except DnsError as error:
        return type(error), error.name


def start_all(resolver, names):
    """Start one thread per name. Results land in the returned list."""
    results = [None] * len(names)

    def work(index, name):
        results[index] = outcome(resolver.resolve, name)

    threads = [
        threading.Thread(target=work, args=pair, daemon=True)
        for pair in enumerate(names)
    ]
    for thread in threads:
        thread.start()
    return threads, results


class Step1NamesAndDirectLookup(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_name("WWW.Example.COM."), "www.example.com")
        self.assertEqual(normalize_name("example.com"), "example.com")
        self.assertEqual(normalize_name("_dmarc.a-1.org"), "_dmarc.a-1.org")

    def test_bad_names(self):
        for bad in ["", ".", "a..", "a..b", ".a", "a b.com", "a.com\n",
                    "caf\u00e9.com", "\u0130.com", None, 7]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                normalize_name(bad)

    def test_length_limits(self):
        self.assertEqual(normalize_name("a" * 63), "a" * 63)
        with self.assertRaises(ValueError):
            normalize_name("a" * 64)
        longest = ".".join(["a" * 63] * 3 + ["b" * 61])
        self.assertEqual(len(longest), 253)
        self.assertEqual(normalize_name(longest + "."), longest)
        with self.assertRaises(ValueError):
            normalize_name(longest + "b")

    def test_record_validation(self):
        self.assertEqual(Record("a", "192.0.2.1", 0).rtype, "A")
        self.assertEqual(cname("Edge.Example.").value, "edge.example")
        for args in [("A", "", 5), ("A", None, 5), ("", "x", 5), ("A A", "x", 5),
                     ("A", "x", -1), ("A", "x", True), ("A", "x", 1.5),
                     ("CNAME", "a..b", 5)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Record(*args)

    def test_direct_lookup(self):
        resolver = Resolver([StaticSource(
            {"Example.com.": [a("192.0.2.2"), a("192.0.2.1")]})])
        self.assertEqual(resolver.resolve("EXAMPLE.com"), ["192.0.2.2", "192.0.2.1"])
        self.assertEqual(resolver.resolve("example.com.", "a"), ["192.0.2.2", "192.0.2.1"])

    def test_missing_name_and_missing_type(self):
        resolver = Resolver([StaticSource({"example.com": [a("192.0.2.1")], "empty.com": []})])
        self.assertEqual(outcome(resolver.resolve, "Nope.com."), (NameNotFound, "nope.com"))
        self.assertEqual(outcome(resolver.resolve, "example.com", "MX"), (NoRecord, "example.com"))
        self.assertEqual(outcome(resolver.resolve, "empty.com"), (NoRecord, "empty.com"))

    def test_static_source(self):
        zone = {"A.com": [a("1")], "a.com.": [a("2")]}
        source = StaticSource(zone)
        zone["A.com"].append(a("3"))
        self.assertEqual(source("a.com"), [a("1"), a("2")])
        source("a.com").clear()
        self.assertEqual(source("a.com"), [a("1"), a("2")])

    def test_bad_arguments(self):
        source = StaticSource({"a.com": [a("1")]})
        with self.assertRaises(ValueError):
            Resolver([])
        for capacity in [0, -1, True, 2.0]:
            with self.subTest(capacity=capacity), self.assertRaises(ValueError):
                Resolver([source], capacity=capacity)
        for args in [("a..b",), ("a.com", ""), ("a.com", "M X"), ("a.com", None)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Resolver([source]).resolve(*args)

    def test_answer_is_a_private_copy(self):
        resolver = Resolver([StaticSource({"a.com": [a("1")]})])
        resolver.resolve("a.com").append("junk")
        self.assertEqual(resolver.resolve("a.com"), ["1"])


class Step2Aliases(unittest.TestCase):
    def test_chain(self):
        resolver = Resolver([StaticSource({
            "www.example.com": [cname("Edge.Example.net.")],
            "edge.example.net": [cname("host7.example.net")],
            "host7.example.net": [a("198.51.100.7"), Record("MX", "10 mail.example.net", 60)],
        })])
        self.assertEqual(resolver.resolve("www.example.com"), ["198.51.100.7"])
        self.assertEqual(resolver.resolve("www.example.com", "MX"), ["10 mail.example.net"])
        self.assertEqual(resolver.resolve("www.example.com", "CNAME"), ["edge.example.net"])

    def test_errors_name_the_failing_hop(self):
        resolver = Resolver([StaticSource({
            "www.example.com": [cname("gone.example.com")],
            "txt.example.com": [cname("host.example.com")],
            "host.example.com": [a("192.0.2.1")],
        })])
        self.assertEqual(outcome(resolver.resolve, "www.example.com"),
                         (NameNotFound, "gone.example.com"))
        self.assertEqual(outcome(resolver.resolve, "txt.example.com", "TXT"),
                         (NoRecord, "host.example.com"))

    def test_direct_record_wins_and_first_alias_is_used(self):
        resolver = Resolver([StaticSource({
            "both.com": [cname("x.com"), a("192.0.2.1")],
            "two.com": [cname("x.com"), cname("y.com")],
            "x.com": [a("192.0.2.2")],
            "y.com": [a("192.0.2.3")],
        })])
        self.assertEqual(resolver.resolve("both.com"), ["192.0.2.1"])
        self.assertEqual(resolver.resolve("two.com"), ["192.0.2.2"])
        self.assertEqual(resolver.resolve("two.com", "CNAME"), ["x.com", "y.com"])

    def test_long_chain(self):
        size = 5000
        zone = {f"n{i}.com": [cname(f"n{i + 1}.com")] for i in range(size)}
        zone[f"n{size}.com"] = [a("192.0.2.9")]
        self.assertEqual(Resolver([StaticSource(zone)]).resolve("n0.com"), ["192.0.2.9"])


class Steps3And4FallbackAndErrors(unittest.TestCase):
    def test_source_failure_moves_on_and_order_holds(self):
        first = CountingSource({"a.com": [a("1")]})
        second = CountingSource({"a.com": [a("2")]})
        third = CountingSource({"a.com": [a("3")]})
        first.broken.add("a.com")
        self.assertEqual(Resolver([first, second, third]).resolve("a.com"), ["2"])
        self.assertEqual((len(first.calls), len(second.calls), len(third.calls)), (1, 1, 0))

    def test_each_hop_starts_at_the_first_source(self):
        first = CountingSource({"b.com": [a("first")]})
        second = CountingSource({"a.com": [cname("b.com")], "b.com": [a("second")]})
        first.broken.add("a.com")
        self.assertEqual(Resolver([first, second]).resolve("a.com"), ["first"])
        self.assertEqual(first.calls, ["a.com", "b.com"])
        self.assertEqual(second.calls, ["a.com"])

    def test_missing_name_does_not_move_on(self):
        second = CountingSource({"a.com": [a("2")]})
        resolver = Resolver([CountingSource({}), second])
        self.assertEqual(outcome(resolver.resolve, "a.com"), (NameNotFound, "a.com"))
        self.assertEqual(second.calls, [])

    def test_missing_type_does_not_move_on(self):
        second = CountingSource({"a.com": [a("2")]})
        resolver = Resolver([CountingSource({"a.com": []}), second])
        self.assertEqual(outcome(resolver.resolve, "a.com"), (NoRecord, "a.com"))
        self.assertEqual(second.calls, [])

    def test_all_sources_fail(self):
        sources = [CountingSource({}), CountingSource({"www.com": [cname("a.com")]})]
        sources[0].broken.update({"www.com", "a.com"})
        sources[1].broken.add("a.com")
        self.assertEqual(outcome(Resolver(sources).resolve, "www.com"), (SourceFailure, "a.com"))

    def test_unexpected_error_is_not_hidden(self):
        def buggy(name):
            raise KeyError(name)

        good = CountingSource({"a.com": [a("2")]})
        with self.assertRaises(KeyError):
            Resolver([buggy, good]).resolve("a.com")
        self.assertEqual(good.calls, [])


class Step5Loops(unittest.TestCase):
    def test_loops(self):
        source = CountingSource({
            "self.com": [cname("SELF.com.")],
            "a.com": [cname("b.com")],
            "b.com": [cname("c.com")],
            "c.com": [cname("b.com")],
        })
        self.assertEqual(outcome(Resolver([source]).resolve, "self.com"), (AliasLoop, "self.com"))
        self.assertEqual(outcome(Resolver([source]).resolve, "a.com"), (AliasLoop, "b.com"))
        self.assertEqual(source.calls, ["self.com", "a.com", "b.com", "c.com"])

    def test_asking_for_the_alias_itself_is_not_a_loop(self):
        resolver = Resolver([StaticSource({"self.com": [cname("self.com")]})])
        self.assertEqual(resolver.resolve("self.com", "CNAME"), ["self.com"])

    def test_loop_does_not_move_on_to_the_next_source(self):
        second = CountingSource({"a.com": [a("1")]})
        resolver = Resolver([StaticSource({"a.com": [cname("a.com")]}), second])
        self.assertEqual(outcome(resolver.resolve, "a.com"), (AliasLoop, "a.com"))
        self.assertEqual(second.calls, [])

    def test_visited_names_do_not_leak_between_queries(self):
        resolver = Resolver([StaticSource({"a.com": [cname("b.com")], "b.com": [a("1")]})])
        for name in ["a.com", "b.com", "a.com"]:
            self.assertEqual(resolver.resolve(name), ["1"])


class Step6Cache(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()

    def test_expiry_boundary_per_record(self):
        source = CountingSource({"www.com": [cname("host.com", 100)], "host.com": [a("1", 10)]})
        resolver = Resolver([source], self.clock)
        resolver.resolve("www.com")
        source.zone["host.com"] = [a("2", 10)]
        self.clock.now += 9
        self.assertEqual(resolver.resolve("WWW.com."), ["1"])
        self.assertEqual(source.calls, ["www.com", "host.com"])
        self.clock.now += 1
        self.assertEqual(resolver.resolve("www.com"), ["2"])
        self.assertEqual(source.calls, ["www.com", "host.com", "host.com"])

    def test_reading_does_not_extend_life(self):
        source = CountingSource({"a.com": [a("1", 10)]})
        resolver = Resolver([source], self.clock)
        for _ in range(11):
            resolver.resolve("a.com")
            self.clock.now += 1
        self.assertEqual(len(source.calls), 2)

    def test_shortest_ttl_in_the_answer_decides(self):
        source = CountingSource({"a.com": [a("1", 50), a("2", 5)]})
        resolver = Resolver([source], self.clock)
        resolver.resolve("a.com")
        source.zone["a.com"] = [a("3", 50)]
        self.clock.now += 5
        self.assertEqual(resolver.resolve("a.com"), ["3"])

    def test_other_types_at_the_name_do_not_shorten_the_answer(self):
        source = CountingSource({"a.com": [a("1", 50), Record("MX", "10 m.com", 5)]})
        resolver = Resolver([source], self.clock)
        resolver.resolve("a.com")
        self.assertEqual(resolver.resolve("a.com", "MX"), ["10 m.com"])
        self.clock.now += 5
        self.assertEqual(resolver.resolve("a.com"), ["1"])
        self.assertEqual(len(source.calls), 1)
        resolver.resolve("a.com", "MX")
        self.assertEqual(len(source.calls), 2)

    def test_expired_direct_record_never_falls_to_the_alias(self):
        source = CountingSource({"a.com": [a("1", 5), cname("b.com", 50)], "b.com": [a("9")]})
        resolver = Resolver([source], self.clock)
        resolver.resolve("a.com")
        self.clock.now += 5
        self.assertEqual(resolver.resolve("a.com"), ["1"])
        self.assertEqual(source.calls, ["a.com", "a.com"])

    def test_zero_ttl_is_never_reused(self):
        source = CountingSource({"a.com": [a("1", 0)]})
        resolver = Resolver([source], self.clock)
        self.assertEqual(resolver.resolve("a.com"), ["1"])
        self.assertEqual(resolver.resolve("a.com"), ["1"])
        self.assertEqual(len(source.calls), 2)

    def test_life_starts_when_the_answer_arrives(self):
        calls = []

        def slow(name):
            calls.append(name)
            self.clock.now += 7
            return [a("1", 10)]

        resolver = Resolver([slow], self.clock)
        resolver.resolve("a.com")
        self.clock.now += 9
        resolver.resolve("a.com")
        self.assertEqual(len(calls), 1)

    def test_failures_are_not_kept(self):
        source = CountingSource({"b.com": [a("5")]})
        source.broken.add("c.com")
        resolver = Resolver([source], self.clock)
        self.assertEqual(outcome(resolver.resolve, "a.com"), (NameNotFound, "a.com"))
        self.assertEqual(outcome(resolver.resolve, "b.com", "MX"), (NoRecord, "b.com"))
        self.assertEqual(outcome(resolver.resolve, "c.com"), (SourceFailure, "c.com"))
        source.zone["a.com"] = [a("1")]
        source.zone["b.com"] = [Record("MX", "5 m.com", 9)]
        source.zone["c.com"] = [a("3")]
        source.broken.clear()
        self.assertEqual(resolver.resolve("a.com"), ["1"])
        self.assertEqual(resolver.resolve("b.com", "MX"), ["5 m.com"])
        self.assertEqual(resolver.resolve("c.com"), ["3"])

    def test_live_alias_hides_a_source_outage_but_expired_does_not(self):
        source = CountingSource({"a.com": [a("1", 10)]})
        resolver = Resolver([source], self.clock)
        resolver.resolve("a.com")
        source.broken.add("a.com")
        self.assertEqual(resolver.resolve("a.com"), ["1"])
        self.clock.now += 10
        self.assertEqual(outcome(resolver.resolve, "a.com"), (SourceFailure, "a.com"))


class Step7Concurrency(unittest.TestCase):
    def finish(self, threads):
        for thread in threads:
            thread.join(5)
        self.assertFalse(any(thread.is_alive() for thread in threads), "a query hangs")

    def test_same_chain_is_computed_once(self):
        source = GatedSource({"www.com": [cname("host.com")], "host.com": [a("1")]}, ["www.com"])
        threads, results = start_all(Resolver([source]), ["www.com"] * 12)
        self.assertTrue(source.entered.wait(5))
        time.sleep(0.05)
        source.gate.set()
        self.finish(threads)
        self.assertEqual(results, [["1"]] * 12)
        self.assertEqual(source.calls, ["www.com", "host.com"])

    def test_waiters_share_a_zero_ttl_answer(self):
        source = GatedSource({"a.com": [a("1", 0)]}, ["a.com"])
        threads, results = start_all(Resolver([source]), ["a.com"] * 6)
        self.assertTrue(source.entered.wait(5))
        time.sleep(0.3)
        source.gate.set()
        self.finish(threads)
        self.assertEqual(results, [["1"]] * 6)
        self.assertEqual(source.calls, ["a.com"])

    def test_different_starts_share_the_common_tail(self):
        zone = {f"w{i}.com": [cname("host.com")] for i in range(8)}
        zone["host.com"] = [a("1")]
        source = GatedSource(zone, ["host.com"])
        threads, results = start_all(Resolver([source]), [f"w{i}.com" for i in range(8)])
        self.assertTrue(source.entered.wait(5))
        time.sleep(0.05)
        source.gate.set()
        self.finish(threads)
        self.assertEqual(results, [["1"]] * 8)
        self.assertEqual(source.calls.count("host.com"), 1)

    def test_unrelated_and_cached_names_do_not_wait(self):
        source = GatedSource({"slow.com": [a("1")], "fast.com": [a("2")], "old.com": [a("3")]},
                             ["slow.com"])
        resolver = Resolver([source])
        resolver.resolve("old.com")
        slow_threads, _ = start_all(resolver, ["slow.com"])
        self.assertTrue(source.entered.wait(5))
        threads, results = start_all(resolver, ["fast.com", "old.com"])
        for thread in threads:
            thread.join(2)
        self.assertEqual(results, [["2"], ["3"]])
        source.gate.set()
        self.finish(slow_threads)

    def test_failure_reaches_every_waiter_and_then_clears(self):
        source = GatedSource({"a.com": [a("1")]}, ["a.com"])
        source.broken.add("a.com")
        resolver = Resolver([source])
        threads, results = start_all(resolver, ["a.com"] * 6)
        self.assertTrue(source.entered.wait(5))
        time.sleep(0.3)
        source.gate.set()
        self.finish(threads)
        self.assertEqual(results, [(SourceFailure, "a.com")] * 6)
        self.assertEqual(len(source.calls), 1)
        source.broken.clear()
        self.assertEqual(resolver.resolve("a.com"), ["1"])

    def test_unexpected_error_does_not_block_the_name(self):
        calls = []

        def flaky(name):
            calls.append(name)
            if len(calls) == 1:
                raise KeyError(name)
            return [a("1")]

        resolver = Resolver([flaky])
        with self.assertRaises(KeyError):
            resolver.resolve("a.com")
        threads, results = start_all(resolver, ["a.com"])
        self.finish(threads)
        self.assertEqual(results, [["1"]])

    def test_queries_that_enter_one_loop_from_both_sides_all_end(self):
        both_inside = threading.Barrier(2)
        zone = {"a.com": [cname("b.com")], "b.com": [cname("a.com")]}
        calls = []

        def source(name):
            calls.append(name)
            if len(calls) <= 2:
                both_inside.wait(5)  # both queries now hold their first name
            return zone[name]

        threads, results = start_all(Resolver([source]), ["a.com", "b.com"])
        self.finish(threads)
        self.assertEqual(results, [(AliasLoop, "a.com"), (AliasLoop, "b.com")])

    def test_stress_one_call_per_name(self):
        old_interval = sys.getswitchinterval()
        sys.setswitchinterval(1e-6)
        try:
            for _ in range(40):
                zone = {f"n{i}.com": [cname(f"n{i + 1}.com")] for i in range(12)}
                zone["n12.com"] = [a("1")]
                source = CountingSource(zone)
                names = [f"n{i % 13}.com" for i in range(16)]
                threads, results = start_all(Resolver([source]), names)
                self.finish(threads)
                self.assertEqual(results, [["1"]] * 16)
                self.assertEqual(len(source.calls), len(set(source.calls)))
        finally:
            sys.setswitchinterval(old_interval)


class VariantCapacity(unittest.TestCase):
    def test_least_recently_used_name_leaves(self):
        source = CountingSource({name: [a(name)] for name in ["a.com", "b.com", "c.com"]})
        resolver = Resolver([source], FakeClock(), capacity=2)
        for name in ["a.com", "b.com", "a.com", "c.com"]:
            resolver.resolve(name)
        self.assertEqual(source.calls, ["a.com", "b.com", "c.com"])
        resolver.resolve("a.com")  # still kept
        self.assertEqual(len(source.calls), 3)
        resolver.resolve("b.com")  # it left, so this asks again
        self.assertEqual(source.calls[-1], "b.com")

    def test_refresh_counts_as_use(self):
        clock = FakeClock()
        source = CountingSource({"a.com": [a("1", 5)], "b.com": [a("2")], "c.com": [a("3")]})
        resolver = Resolver([source], clock, capacity=2)
        resolver.resolve("a.com")
        resolver.resolve("b.com")
        clock.now += 5
        for name in ["a.com", "c.com", "a.com"]:
            resolver.resolve(name)
        self.assertEqual(source.calls, ["a.com", "b.com", "a.com", "c.com"])


class VariantFallbackNames(unittest.TestCase):
    def setUp(self):
        self.source = CountingSource({
            "loop.com": [cname("loop.com")],
            "good.com": [a("1")],
            "late.com": [a("2")],
        })
        self.source.broken.add("down.com")
        self.resolver = Resolver([self.source])

    def test_first_name_that_works(self):
        names = ["down.com", "loop.com", "none.com", "good.com", "late.com"]
        self.assertEqual(resolve_first(self.resolver, names), ["1"])
        self.assertNotIn("late.com", self.source.calls)

    def test_first_error_is_reported(self):
        self.assertEqual(outcome(resolve_first, self.resolver, ["loop.com", "none.com"]),
                         (AliasLoop, "loop.com"))
        self.assertEqual(outcome(resolve_first, self.resolver, ["good.com", "late.com"], "MX"),
                         (NoRecord, "good.com"))

    def test_bad_input_is_not_hidden(self):
        with self.assertRaises(ValueError):
            resolve_first(self.resolver, [])
        with self.assertRaises(ValueError):
            resolve_first(self.resolver, ["a..b", "good.com"])


class PlainModel:
    """Brute force: scan the whole fetch history at every hop, recursively."""

    def __init__(self, sources, clock):
        self.sources = sources
        self.clock = clock
        self.history = []  # (time, name, records), oldest first
        self.fetches = 0

    @staticmethod
    def pick(records, rtype):
        found = [r for r in records if r.rtype == rtype]
        return found or [r for r in records if r.rtype == "CNAME"][:1]

    def hop(self, name, rtype):
        past = [(when, records) for when, old, records in self.history if old == name]
        if past:
            when, records = past[-1]
            chosen = self.pick(records, rtype)
            if chosen and self.clock.now < when + min(r.ttl for r in chosen):
                return chosen
        for zone, broken in self.sources:
            self.fetches += 1
            if name in broken:
                continue
            if name not in zone:
                raise NameNotFound(name)
            self.history.append((self.clock.now, name, list(zone[name])))
            return self.pick(zone[name], rtype)
        raise SourceFailure(name)

    def resolve(self, name, rtype, path=()):
        if name in path:
            raise AliasLoop(name)
        chosen = self.hop(name, rtype)
        if not chosen:
            raise NoRecord(name)
        if chosen[0].rtype == rtype:
            return [r.value for r in chosen]
        return self.resolve(chosen[0].value, rtype, path + (name,))


class RandomizedAgainstModel(unittest.TestCase):
    def test_random_histories(self):
        rng = random.Random(18)
        names = [f"n{i}.com" for i in range(6)]

        def random_records():
            if rng.random() < 0.55:
                return [cname(rng.choice(names), rng.randrange(6))]
            return [Record(rng.choice(["A", "A", "MX", "CNAME"]),
                           rng.choice(names), rng.randrange(6))
                    for _ in range(rng.randrange(4))]

        seen = set()
        for _ in range(300):
            clock = FakeClock()
            sources = [CountingSource({n: random_records() for n in names if rng.random() < 0.85})
                       for _ in range(rng.randrange(1, 4))]
            model = PlainModel([(s.zone, s.broken) for s in sources], clock)
            resolver = Resolver(sources, clock)
            for _ in range(40):
                clock.now += rng.choice([0, 0, 1, 2, 5])
                source = rng.choice(sources)
                name = rng.choice(names)
                if rng.random() < 0.3:
                    source.zone[name] = random_records()
                if rng.random() < 0.2:
                    source.broken.symmetric_difference_update({name})
                query, rtype = rng.choice(names), rng.choice(["A", "A", "MX", "CNAME"])
                expected = outcome(model.resolve, query, rtype)
                self.assertEqual(outcome(resolver.resolve, query.upper() + ".", rtype), expected)
                self.assertEqual(sum(len(s.calls) for s in sources), model.fetches)
                seen.add(expected[0] if isinstance(expected, tuple) else "answer")
        self.assertEqual(seen, {"answer", NameNotFound, NoRecord, SourceFailure, AliasLoop})



class Adversarial(unittest.TestCase):
    def test_waiters_that_ask_for_different_types_share_one_fetch(self):
        source = GatedSource({"a.com": [a("1", 0), Record("MX", "5 m.com", 0)]}, ["a.com"])
        resolver = Resolver([source])
        results = {}

        def work(rtype):
            results[rtype] = outcome(resolver.resolve, "a.com", rtype)

        threads = [threading.Thread(target=work, args=(t,), daemon=True) for t in ("A", "MX", "TXT")]
        for thread in threads:
            thread.start()
        self.assertTrue(source.entered.wait(5))
        time.sleep(0.3)
        source.gate.set()
        for thread in threads:
            thread.join(5)
        self.assertEqual(results, {"A": ["1"], "MX": ["5 m.com"], "TXT": (NoRecord, "a.com")})
        self.assertEqual(source.calls, ["a.com"])

    def test_source_that_fails_halfway_through_its_records(self):
        def half(name):
            yield a("partial")
            raise SourceFailure(name)

        self.assertEqual(Resolver([half, StaticSource({"a.com": [a("2")]})]).resolve("a.com"), ["2"])

    def test_long_loop_is_found_without_deep_recursion(self):
        size = 5000
        zone = {f"n{i}.com": [cname(f"n{(i + 1) % size}.com")] for i in range(size)}
        source = CountingSource(zone)
        self.assertEqual(outcome(Resolver([source]).resolve, "n7.com"), (AliasLoop, "n7.com"))
        self.assertEqual(len(source.calls), size)

    def test_digits_of_other_scripts_are_refused(self):
        for bad in ("\u0663.com", "\u00b2.com"):
            with self.assertRaises(ValueError):
                normalize_name(bad)
        with self.assertRaises(ValueError):
            Record("A\u00b2", "x", 1)


if __name__ == "__main__":
    unittest.main()
