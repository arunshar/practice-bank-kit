"""Tests for m130. They import only the public names of the module solution."""

import json
import random
import unittest

from solution import find_broken_parts, find_broken_parts_as_of, solve

SOURCE_JSON = (
    '{"1":{"dev-A":["S1","S2"],"dev-B":["S3","S4"],"dev-C":["S5"]},'
    '"2":{"dev-A":["S1","S2"],"dev-B":["S3","S4"],"dev-C":["S5"]},'
    '"3":{"dev-A":["S1"],"dev-B":["S3"]},'
    '"4":{"dev-A":["S1"],"dev-B":["S3"]},'
    '"5":{"dev-A":["S1"],"dev-B":["S2"]}}'
)


def brute_force(snapshots: dict, k: int) -> list:
    """Apply the written rules serial by serial, with no shared bookkeeping."""
    if not snapshots:
        return []
    final_day = max(int(d) for d in snapshots)
    serials = {
        s for devs in snapshots.values() for parts in devs.values() for s in parts
    }
    broken = []
    for serial in serials:
        seen = [
            (int(day), device)
            for day, devs in snapshots.items()
            for device, parts in devs.items()
            if serial in parts
        ]
        d, home = max(seen)
        missed = any(int(day) > d and home in devs for day, devs in snapshots.items())
        if missed and final_day - d >= k:
            broken.append(serial)
    return sorted(broken)


def random_snapshots(rng: random.Random) -> dict:
    """Build small histories with gaps, moves, silent devices and empty sets."""
    devices = ["a", "b", "c"]
    serials = [f"S{i}" for i in range(rng.randint(0, 6))]
    days = rng.sample(range(0, 15), rng.randint(0, 7))  # unsorted, with holes
    snapshots = {}
    for day in days:
        reporting = [d for d in devices if rng.random() < 0.65]
        table = {d: [] for d in reporting}
        for serial in serials:
            if reporting and rng.random() < 0.6:
                table[rng.choice(reporting)].append(serial)
        snapshots[str(day)] = table
    return snapshots


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve("0\n" + SOURCE_JSON), "S3 S4")

    def test_source_example_with_k_two(self):
        self.assertEqual(solve("2\n" + SOURCE_JSON + "\n"), "S4")

    def test_source_example_as_of_each_day(self):
        snapshots = json.loads(SOURCE_JSON)
        expected = {
            0: [],
            1: [],
            2: [],
            3: ["S2", "S4"],
            4: ["S2", "S4"],
            5: ["S3", "S4"],
            99: ["S3", "S4"],
        }
        for day, broken in expected.items():
            with self.subTest(day=day):
                self.assertEqual(find_broken_parts_as_of(snapshots, day), broken)

    def test_own_small_examples(self):
        self.assertEqual(find_broken_parts({1: {"a": ["x"]}, 2: {"a": []}}), ["x"])
        self.assertEqual(find_broken_parts({1: {"a": ["x"]}, 2: {"b": []}}), [])


class RuleTests(unittest.TestCase):
    def test_no_data(self):
        self.assertEqual(find_broken_parts({}), [])
        self.assertEqual(solve("0\n{}"), "")

    def test_single_day(self):
        self.assertEqual(find_broken_parts({1: {"a": ["x"]}}), [])

    def test_silent_device_proves_nothing(self):
        self.assertEqual(find_broken_parts({1: {"a": ["x"]}, 2: {}}), [])

    def test_move_is_judged_on_the_new_device(self):
        history = {1: {"a": ["x"], "b": []}, 3: {"a": [], "b": ["x"]}}
        self.assertEqual(find_broken_parts(history), [])
        history[4] = {"a": []}
        self.assertEqual(find_broken_parts(history), [])
        history[5] = {"b": []}
        self.assertEqual(find_broken_parts(history), ["x"])

    def test_part_that_returns_is_healthy(self):
        history = {1: {"a": ["x"]}, 2: {"a": []}, 3: {"a": ["x"]}}
        self.assertEqual(find_broken_parts(history), [])

    def test_k_boundary_is_inclusive(self):
        history = {10: {"a": ["x"]}, 11: {"a": []}, 14: {"b": []}}
        self.assertEqual(find_broken_parts(history, 4), ["x"])
        self.assertEqual(find_broken_parts(history, 5), [])

    def test_k_uses_day_numbers_not_positions(self):
        history = {1: {"a": ["x"]}, 100: {"a": []}}
        self.assertEqual(find_broken_parts(history, 99), ["x"])

    def test_final_day_may_have_no_devices(self):
        history = {1: {"a": ["x"]}, 2: {"a": []}, 9: {}}
        self.assertEqual(find_broken_parts(history, 8), ["x"])
        self.assertEqual(find_broken_parts(history, 9), [])

    def test_k_zero_and_one_agree(self):
        history = {1: {"a": ["x"]}, 2: {"a": []}}
        self.assertEqual(find_broken_parts(history, 0), ["x"])
        self.assertEqual(find_broken_parts(history, 1), ["x"])

    def test_days_may_arrive_in_any_order(self):
        history = {5: {"a": []}, 1: {"a": ["x"], "b": []}, 3: {"b": ["x"]}}
        self.assertEqual(find_broken_parts(history), [])

    def test_string_days_are_compared_as_numbers(self):
        history = {"10": {"a": []}, "9": {"a": ["x"]}, "2": {"a": []}}
        self.assertEqual(find_broken_parts(history), ["x"])

    def test_day_zero(self):
        self.assertEqual(find_broken_parts({0: {"a": ["x"]}, 1: {"a": []}}), ["x"])

    def test_output_is_lexicographic(self):
        history = {1: {"a": ["S2", "S10", "b", "B"]}, 2: {"a": []}}
        self.assertEqual(find_broken_parts(history), ["B", "S10", "S2", "b"])

    def test_repeated_serial_on_one_device_is_one_part(self):
        history = {1: {"a": ["x", "x"]}, 2: {"a": set()}}
        self.assertEqual(find_broken_parts(history), ["x"])

    def test_input_is_not_changed(self):
        history = {"1": {"a": ["y", "x"]}, "2": {"a": []}}
        find_broken_parts(history)
        self.assertEqual(history, {"1": {"a": ["y", "x"]}, "2": {"a": []}})


class ValidationTests(unittest.TestCase):
    def test_bad_k(self):
        for k in (-1, 1.5, True, None, "-1", "\u0662"):
            with self.subTest(k=k), self.assertRaises(ValueError):
                find_broken_parts({}, k)

    def test_bad_day(self):
        for day in (-1, "-1", "", " 1", "1.0", "\u0661", "\u00b2", False):
            with self.subTest(day=day), self.assertRaises(ValueError):
                find_broken_parts({day: {}})
            with self.subTest(as_of=day), self.assertRaises(ValueError):
                find_broken_parts_as_of({}, day)

    def test_day_given_twice(self):
        with self.assertRaises(ValueError):
            find_broken_parts({"1": {}, "01": {}})
        with self.assertRaises(ValueError):
            solve('0\n{"1":{},"1":{}}')

    def test_device_given_twice_in_text(self):
        with self.assertRaises(ValueError):
            solve('0\n{"1":{"a":["x"],"a":[]}}')

    def test_serial_on_two_devices_on_one_day(self):
        with self.assertRaises(ValueError):
            find_broken_parts({1: {"a": ["x"], "b": ["x"]}})

    def test_bad_shapes_and_serials(self):
        bad = [
            [],
            {1: []},
            {1: {"a": "S1"}},
            {1: {"a": None}},
            {1: {"a": [""]}},
            {1: {"a": ["a b"]}},
            {1: {"a": [7]}},
        ]
        for snapshots in bad:
            with self.subTest(snapshots=snapshots), self.assertRaises(ValueError):
                find_broken_parts(snapshots)

    def test_bad_text(self):
        for text in ("", "x\n{}", "-1\n{}", "0\n", "0\nnot json", "0\n[]"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_windows_line_endings(self):
        self.assertEqual(solve("2\r\n" + SOURCE_JSON + "\r\n"), "S4")


class RandomAndSizeTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(130)
        non_empty = 0
        for trial in range(3000):
            snapshots = random_snapshots(rng)
            k = rng.randint(0, 6)
            expected = brute_force(snapshots, k)
            non_empty += bool(expected)
            with self.subTest(trial=trial, snapshots=snapshots, k=k):
                self.assertEqual(find_broken_parts(snapshots, k), expected)
                day = rng.randint(0, 15)
                known = {d: v for d, v in snapshots.items() if int(d) <= day}
                self.assertEqual(
                    find_broken_parts_as_of(snapshots, day, k), brute_force(known, k)
                )
        self.assertGreater(non_empty, 300)  # the generator must exercise reports

    def test_largest_input(self):
        serials = [f"P{i:06d}" for i in range(99_000)]
        snapshots = {"1": {"a": serials}}
        for day in range(2, 1001):
            snapshots[str(day)] = {"a": serials[:1]}
        self.assertEqual(find_broken_parts(snapshots), serials[1:])


class AdversarialTests(unittest.TestCase):
    def test_deeply_nested_text_is_a_value_error(self):
        with self.assertRaises(ValueError):
            solve("0\n" + "[" * 200_000)

    def test_non_ascii_names(self):
        history = {1: {"\u00e9": ["\u00df1", "z"]}, 2: {"\u00e9": []}}
        self.assertEqual(find_broken_parts(history), ["z", "\u00df1"])

if __name__ == "__main__":
    unittest.main()
