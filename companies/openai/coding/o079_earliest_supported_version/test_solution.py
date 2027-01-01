import itertools
import random
import unittest

from solution import (
    find_all_supported,
    find_earliest_supported_version,
    find_earliest_with_few_calls,
    find_earliest_with_gaps,
    parse_version,
    release_key,
    with_retries,
)

ALL_FINDERS = (find_earliest_supported_version, find_earliest_with_few_calls, find_earliest_with_gaps)


class Probe:
    """A fake check that answers from a set of supported versions and records its calls."""

    def __init__(self, supported):
        self.supported = set(supported)
        self.calls = []

    def __call__(self, version):
        self.calls.append(version)
        return version in self.supported


def numbers(text):
    return [int(part) for part in text.split(".")]


def brute_force(versions, supported):
    """Check every version and keep the smallest one."""
    best = None
    for text in versions:
        if text in supported and (best is None or numbers(text) < numbers(best)):
            best = text
    return best


def since(versions, start):
    return {text for text in versions if numbers(text) >= numbers(start)}


TWELVE = [f"{a}.{b}.{c}" for a in (1, 2, 3) for b in (0, 1) for c in (0, 1)]


def random_tree(rng):
    """Return {major: {minor: [patch, ...]}} with random numbers that are not consecutive."""
    def pick(most):
        return sorted(rng.sample(range(25), rng.randint(1, most)))

    return {a: {b: pick(5) for b in pick(4)} for a in pick(5)}


def texts(tree):
    return [f"{a}.{b}.{c}" for a, minors in tree.items() for b, cs in minors.items() for c in cs]


class TestParse(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(parse_version("103.003.02"), (103, 3, 2))
        self.assertEqual(parse_version("0.0.0"), (0, 0, 0))
        self.assertEqual(parse_version("1.10.0"), (1, 10, 0))

    def test_malformed(self):
        for text in ("", "1", "1.2", "1.2.3.4", "1.2.x", "v1.2.3", "1..3", " 1.2.3", "1.2.3\n",
                     "-1.2.3", "1.2.\u0663", "1.2.\u00b2"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_version(text)
            for find in (*ALL_FINDERS, find_all_supported):
                with self.assertRaises(ValueError):
                    find(["1.0.0", text], lambda version: False)


class TestExamples(unittest.TestCase):
    def test_example_1(self):
        versions = ["1.0.1", "1.0.2", "1.1.0", "2.0.0", "2.0.1"]
        for find in ALL_FINDERS:
            self.assertEqual(find(versions, Probe(since(versions, "1.1.0"))), "1.1.0")

    def test_example_2(self):
        versions = ["1.0.0", "1.0.1", "1.0.2", "1.0.3"]
        probe = Probe({"1.0.1", "1.0.3"})
        self.assertEqual(find_earliest_supported_version(versions, probe), "1.0.1")
        self.assertEqual(find_earliest_with_gaps(versions, probe), "1.0.1")
        self.assertEqual(find_all_supported(versions, probe), ["1.0.1", "1.0.3"])

    def test_example_3(self):
        slow, fast = Probe(since(TWELVE, "2.1.0")), Probe(since(TWELVE, "2.1.0"))
        self.assertEqual(find_earliest_supported_version(TWELVE, slow), "2.1.0")
        self.assertEqual(len(slow.calls), 7)
        self.assertEqual(find_earliest_with_few_calls(TWELVE, fast), "2.1.0")
        self.assertLessEqual(len(fast.calls), 5)

    def test_example_4(self):
        versions = ["1.10.0", "1.2.0", "1.9.0"]  # sorted as text
        for find in ALL_FINDERS:
            self.assertEqual(find(versions, Probe(since(versions, "1.9.0"))), "1.9.0")
            self.assertEqual(find(versions, Probe({"1.10.0"})), "1.10.0")

    def test_example_5(self):
        # Support breaks in 2.0.0 and returns in 2.1.0, and the rules of Part 3 allow that.
        versions = ["1.0.0", "1.1.0", "1.1.1", "2.0.0", "2.1.0"]
        for find in ALL_FINDERS:
            self.assertEqual(find(versions, Probe({"1.1.1", "2.1.0"})), "1.1.1")


class TestEdges(unittest.TestCase):
    def test_nothing_to_find(self):
        for find in ALL_FINDERS:
            self.assertIsNone(find([], Probe([])))
            self.assertIsNone(find(["1.0.0"], Probe([])))
            self.assertIsNone(find(TWELVE, Probe([])))
        self.assertEqual(find_all_supported([], Probe([])), [])

    def test_everything_is_supported(self):
        for find in ALL_FINDERS:
            self.assertEqual(find(TWELVE, Probe(TWELVE)), "1.0.0")
            self.assertEqual(find(["7.0.0"], Probe(["7.0.0"])), "7.0.0")

    def test_only_the_last_version(self):
        for find in ALL_FINDERS:
            self.assertEqual(find(TWELVE, Probe({"3.1.1"})), "3.1.1")

    def test_same_version_written_twice(self):
        # The first text stands for both, and it is the only one that is checked.
        versions = ["1.00.1", "1.0.1", "1.0.0", "01.0.0"]
        for find in ALL_FINDERS:
            probe = Probe({"1.00.1", "1.0.1"})
            self.assertEqual(find(versions, probe), "1.00.1")
            self.assertFalse({"1.0.1", "01.0.0"} & set(probe.calls))

    def test_input_list_is_not_changed(self):
        versions = TWELVE[::-1]
        for find in (*ALL_FINDERS, find_all_supported):
            find(versions, Probe(TWELVE))
            self.assertEqual(versions, TWELVE[::-1])


class TestCallBudget(unittest.TestCase):
    def test_every_kind_of_answer_in_a_large_list(self):
        # 16 majors with 8 minors with 8 patches: at most 5 + 3 + 3 calls, for 1,024 versions.
        versions = [f"{a}.{b}.{c}" for a in range(16) for b in range(8) for c in range(8)]
        for start in versions[::7]:
            probe = Probe(since(versions, start))
            self.assertEqual(find_earliest_with_few_calls(versions, probe), start)
            self.assertLessEqual(len(probe.calls), 11)
            self.assertEqual(len(probe.calls), len(set(probe.calls)))
        nothing = Probe([])
        self.assertIsNone(find_earliest_with_few_calls(versions, nothing))
        self.assertLessEqual(len(nothing.calls), 5)

    def test_gaps_need_one_call_per_group(self):
        versions = [f"{a}.{b}.{c}" for a in range(6) for b in range(6) for c in range(6)]
        probe = Probe({"5.5.5"})
        self.assertEqual(find_earliest_with_gaps(versions, probe), "5.5.5")
        self.assertLessEqual(len(probe.calls), 16)
        self.assertEqual(len(probe.calls), len(set(probe.calls)))


class TestRandom(unittest.TestCase):
    def test_few_calls_against_brute_force(self):
        rng = random.Random(79)
        breaks = 0
        for _ in range(1500):
            tree = random_tree(rng)
            supported = set()
            majors = list(tree)
            for major in majors[rng.randint(0, len(majors)):]:
                minors = list(tree[major])
                for minor in minors[rng.randrange(len(minors)):]:
                    patches = tree[major][minor]
                    for patch in patches[rng.randrange(len(patches)):]:
                        supported.add(f"{major}.{minor}.{patch}")
            versions = texts(tree)
            pattern = [text in supported for text in versions]
            breaks += any(a and not b for a, b in zip(pattern, pattern[1:]))
            rng.shuffle(versions)
            want = brute_force(versions, supported)
            for find in ALL_FINDERS:
                probe = Probe(supported)
                self.assertEqual(find(versions, probe), want)
                self.assertEqual(len(probe.calls), len(set(probe.calls)))
            probe = Probe(supported)
            find_earliest_with_few_calls(versions, probe)
            budget = len(tree).bit_length()
            if want is not None:
                major, minor, _ = numbers(want)
                budget += (len(tree[major]) - 1).bit_length()
                budget += (len(tree[major][minor]) - 1).bit_length()
            self.assertLessEqual(len(probe.calls), budget)
        self.assertGreater(breaks, 300)

    def test_gaps_against_brute_force(self):
        rng = random.Random(790)
        for _ in range(1500):
            tree = random_tree(rng)
            versions = texts(tree)
            supported = {text for text in versions if rng.random() < rng.choice((0.05, 0.4))}
            for major, minors in tree.items():
                for minor, patches in minors.items():
                    if any(f"{major}.{minor}.{patch}" in supported for patch in patches):
                        supported.add(f"{major}.{minor}.{patches[-1]}")
                if any(text.startswith(f"{major}.") for text in supported):
                    minor = list(minors)[-1]
                    supported.add(f"{major}.{minor}.{minors[minor][-1]}")
            rng.shuffle(versions)
            probe = Probe(supported)
            self.assertEqual(find_earliest_with_gaps(versions, probe), brute_force(versions, supported))
            self.assertEqual(len(probe.calls), len(set(probe.calls)))

    def test_scan_and_list_for_any_pattern(self):
        for bits in itertools.product((False, True), repeat=6):
            versions = ["1.0.0", "1.0.10", "1.0.9", "1.2.0", "10.0.0", "9.0.0"]
            supported = {text for text, bit in zip(versions, bits) if bit}
            self.assertEqual(find_earliest_supported_version(versions, Probe(supported)),
                             brute_force(versions, supported))
            self.assertEqual(find_all_supported(versions, Probe(supported)),
                             sorted(supported, key=numbers))


class TestReleaseKey(unittest.TestCase):
    def test_order(self):
        ordered = ["v1.9", "1.10.0-alpha", "1.10.0-alpha.1", "1.10.0-alpha.beta", "1.10.0-beta",
                   "1.10.0-beta.2", "1.10.0-beta.11", "1.10.0-rc.1", "1.10.0", "v2.1-beta", "2.1.0"]
        for first, second in zip(ordered, ordered[1:]):
            self.assertLess(release_key(first), release_key(second))

    def test_the_patch_number_counts(self):
        # The pre-release of a later patch is newer than the release before it.
        ordered = ["2.1.1-rc.1", "v2.1.1", "2.1.2-alpha", "2.1.2", "2.1.10"]
        for first, second in zip(["2.1", *ordered], ordered):
            self.assertLess(release_key(first), release_key(second))

    def test_equal_keys(self):
        for first, second in (("v2.1", "2.1.0"), ("2.1.0+build7", "2.1.0"),
                              ("2.1-rc.1+x.y", "2.01.0-rc.01")):
            self.assertEqual(release_key(first), release_key(second))

    def test_malformed(self):
        for text in ("", "2", "2.1-", "2.1.0.0", "2.1+", "2.1-a..b", "2.1-b\u00e9ta", "V2.1", "2.1 -a"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                release_key(text)


class TestRetries(unittest.TestCase):
    def flaky(self, failures, error=TimeoutError):
        left = {"failures": failures, "calls": 0}

        def check(version):
            left["calls"] += 1
            if left["failures"]:
                left["failures"] -= 1
                raise error("no answer")
            return version == "1.0.0"

        return check, left

    def test_success_after_timeouts(self):
        check, state = self.flaky(2)
        waits = []
        self.assertTrue(with_retries(check, attempts=3, first_delay=1.0, sleep=waits.append)("1.0.0"))
        self.assertEqual(waits, [1.0, 2.0])
        self.assertEqual(state["calls"], 3)

    def test_last_timeout_is_raised(self):
        check, state = self.flaky(3)
        waits = []
        with self.assertRaises(TimeoutError):
            with_retries(check, attempts=3, sleep=waits.append)("1.0.0")
        self.assertEqual((len(waits), state["calls"]), (2, 3))

    def test_other_errors_are_not_retried(self):
        check, state = self.flaky(1, PermissionError)
        with self.assertRaises(PermissionError):
            with_retries(check, sleep=self.fail)("1.0.0")
        self.assertEqual(state["calls"], 1)

    def test_false_is_an_answer(self):
        check, state = self.flaky(0)
        self.assertFalse(with_retries(check, sleep=self.fail)("2.0.0"))
        self.assertEqual(state["calls"], 1)

    def test_default_and_smallest_settings(self):
        check, state = self.flaky(2)
        waits = []
        self.assertTrue(with_retries(check, sleep=waits.append)("1.0.0"))
        self.assertEqual((waits, state["calls"]), ([0.5, 1.0], 3))
        check, state = self.flaky(1)
        with self.assertRaises(TimeoutError):
            with_retries(check, attempts=1, first_delay=0, sleep=self.fail)("1.0.0")
        self.assertEqual(state["calls"], 1)

    def test_bad_settings(self):
        for settings in ({"attempts": 0}, {"first_delay": -1.0}):
            with self.assertRaises(ValueError):
                with_retries(bool, **settings)


if __name__ == "__main__":
    unittest.main()
