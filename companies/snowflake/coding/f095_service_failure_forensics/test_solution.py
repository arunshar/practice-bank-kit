import random
import unittest

from solution import (
    first_error_index,
    impacted_services,
    longest_error_chain,
    longest_group_chain,
    unextendable_chain,
)

SOURCE_LOGS = [
    "[Info] boot",
    "[Info] warmup",
    "[Warn] timeout retries high",
    "[Error] downstream unavailable",
    "[Error] service unhealthy",
]
SOURCE_CALLS = {
    "A": ["B", "C"],
    "B": ["D"],
    "C": ["D"],
    "E": ["A"],
    "F": ["C"],
}


def make_logs(size, first):
    """Build a valid log of ``size`` lines whose errors start at ``first``."""
    lines = []
    for i in range(size):
        if i >= first:
            lines.append("[Error] e")
        elif i == first - 1:
            lines.append("[Warn] w")
        else:
            lines.append("[Info] mentions [Error] in the text")
    return lines


class CountingLog:
    """A log that counts how many lines are read."""

    def __init__(self, size, first):
        self.size, self.first, self.reads = size, first, 0

    def __len__(self):
        return self.size

    def __getitem__(self, i):
        if not 0 <= i < self.size:
            raise IndexError(i)
        self.reads += 1
        if i >= self.first:
            return "[Error] e"
        return "[Warn] w" if i == self.first - 1 else "[Info] i"


def simple_chains(calls, start):
    """List every chain of failures from ``start`` with no repeated service."""
    found = []

    def extend(chain):
        found.append(chain)
        for caller, callees in calls.items():
            if chain[-1] in callees and caller not in chain:
                extend(chain + [caller])

    extend([start])
    return found


def reachable(calls, start):
    return {chain[-1] for chain in simple_chains(calls, start)}


def has_cycle(calls, names):
    return any(
        s in reachable(calls, caller)
        for s in names
        for caller, callees in calls.items()
        if s in callees
    )


def brute_group_chain(calls, start):
    reach = {}

    def down(name):
        if name not in reach:
            reach[name] = reachable(calls, name)
        return reach[name]

    def group(name):
        return tuple(sorted(o for o in down(name) if name in down(o)))

    found = []

    def extend(chain):
        found.append(chain)
        for caller, callees in calls.items():
            if set(callees) & set(chain[-1]) and group(caller) != chain[-1]:
                extend(chain + [group(caller)])

    extend([group(start)])
    best = min(found, key=lambda c: (-len(c), c))
    return [list(g) for g in best]


def random_calls(rng, names, acyclic):
    order = names[:]
    rng.shuffle(order)
    calls = {}
    for i, caller in enumerate(order):
        pool = order[i + 1:] if acyclic else order
        callees = [c for c in pool if rng.random() < 0.3]
        if callees:
            calls[caller] = callees
    return calls


def check_unextendable(test, calls, start):
    chain = unextendable_chain(calls, start)
    test.assertEqual(chain[0], start)
    test.assertEqual(len(chain), len(set(chain)))
    for before, after in zip(chain, chain[1:]):
        test.assertIn(before, calls[after])
    for caller, callees in calls.items():
        if chain[-1] in callees:
            test.assertIn(caller, chain)


class FirstErrorTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(first_error_index(SOURCE_LOGS), 3)

    def test_every_boundary(self):
        for size in range(0, 10):
            for first in range(size + 1):
                expected = first if first < size else -1
                self.assertEqual(first_error_index(make_logs(size, first)), expected)

    def test_reads_few_lines(self):
        size = 1 << 16
        for first in (0, 1, 777, size // 2, size - 1, size):
            log = CountingLog(size, first)
            self.assertEqual(first_error_index(log), first if first < size else -1)
            self.assertLessEqual(log.reads, 40)


class ImpactedTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(impacted_services(SOURCE_CALLS, "D"), set("ABCDEF"))

    def test_direction(self):
        self.assertEqual(impacted_services(SOURCE_CALLS, "A"), {"A", "E"})

    def test_unknown_self_call_and_repeat(self):
        self.assertEqual(impacted_services({}, "Z"), {"Z"})
        self.assertEqual(impacted_services({"A": ["A"]}, "A"), {"A"})
        self.assertEqual(impacted_services({"A": ["B", "B"]}, "B"), {"A", "B"})


class LongestChainTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(longest_error_chain(SOURCE_CALLS, "D"), list("DBAE"))

    def test_tie_is_smallest_list_whatever_the_input_order(self):
        calls = {"z": ["s"], "b": ["s"], "a": ["z"], "c": ["b"]}
        self.assertEqual(longest_error_chain(calls, "s"), ["s", "b", "c"])

    def test_longer_beats_smaller_name(self):
        calls = {"a": ["s"], "y": ["s"], "z": ["y"]}
        self.assertEqual(longest_error_chain(calls, "s"), ["s", "y", "z"])

    def test_single(self):
        self.assertEqual(longest_error_chain({}, "Z"), ["Z"])

    def test_cycles_raise(self):
        for calls in ({"A": ["A"]}, {"A": ["B"], "B": ["A"]},
                      {"B": ["A"], "C": ["B"], "A": ["C"]}):
            with self.assertRaises(ValueError):
                longest_error_chain(calls, "A")

    def test_unreachable_cycle_is_ignored(self):
        calls = {"x": ["y"], "y": ["x"], "b": ["a"]}
        self.assertEqual(longest_error_chain(calls, "a"), ["a", "b"])

    def test_deep_chain(self):
        calls = {f"s{i + 1}": [f"s{i}"] for i in range(20000)}
        self.assertEqual(len(longest_error_chain(calls, "s0")), 20001)
        self.assertEqual(len(longest_group_chain(calls, "s0")), 20001)
        self.assertEqual(len(unextendable_chain(calls, "s0")), 20001)
        self.assertEqual(len(impacted_services(calls, "s0")), 20001)

    def test_many_paths_to_the_same_services(self):
        calls = {}
        for i in range(60):
            for side in "ab":
                calls[f"{side}{i + 1}"] = [f"a{i}", f"b{i}"]
        self.assertEqual(len(longest_error_chain(calls, "a0")), 61)


class GroupChainTests(unittest.TestCase):
    def test_own_example(self):
        calls = {"A": ["B"], "B": ["A"], "C": ["A"]}
        self.assertEqual(longest_group_chain(calls, "B"), [["A", "B"], ["C"]])

    def test_counts_groups_not_services(self):
        calls = {"b": ["s", "c"], "c": ["d"], "d": ["b"],
                 "x": ["s"], "y": ["x"]}
        self.assertEqual(longest_group_chain(calls, "s"), [["s"], ["x"], ["y"]])

    def test_tie(self):
        calls = {"q": ["s"], "m": ["s", "n"], "n": ["m"]}
        self.assertEqual(longest_group_chain(calls, "s"), [["s"], ["m", "n"]])


class UnextendableChainTests(unittest.TestCase):
    def test_fixed(self):
        check_unextendable(self, SOURCE_CALLS, "D")
        check_unextendable(self, {"A": ["A"]}, "A")
        check_unextendable(self, {"A": ["B"], "B": ["A"]}, "A")
        check_unextendable(self, {}, "Z")


class AdversarialTests(unittest.TestCase):
    def test_empty_name_and_non_ascii_names(self):
        calls = {"\u00e9": [""], "z": [""]}
        self.assertEqual(longest_error_chain(calls, ""), ["", "z"])
        self.assertEqual(impacted_services(calls, ""), {"", "z", "\u00e9"})

    def test_repeated_call_is_not_a_cycle(self):
        calls = {"A": ["B", "B"]}
        self.assertEqual(longest_error_chain(calls, "B"), ["B", "A"])

    def test_cycle_below_a_long_tail(self):
        calls = {f"s{i + 1}": [f"s{i}"] for i in range(5000)}
        calls["s4000"] = ["s3999", "s5000"]
        with self.assertRaises(ValueError):
            longest_error_chain(calls, "s0")
        self.assertEqual(len(longest_group_chain(calls, "s0")), 4001)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(95)
        names = list("abcdefg")
        cyclic_seen = 0
        for trial in range(600):
            calls = random_calls(rng, names, acyclic=trial % 2 == 0)
            start = rng.choice(names)
            failed = reachable(calls, start)
            self.assertEqual(impacted_services(calls, start), failed)
            self.assertEqual(longest_group_chain(calls, start),
                             brute_group_chain(calls, start))
            check_unextendable(self, calls, start)
            if has_cycle(calls, failed):
                cyclic_seen += 1
                with self.assertRaises(ValueError):
                    longest_error_chain(calls, start)
            else:
                best = min(simple_chains(calls, start),
                           key=lambda c: (-len(c), c))
                self.assertEqual(longest_error_chain(calls, start), best)
        self.assertGreater(cyclic_seen, 50)


if __name__ == "__main__":
    unittest.main()
