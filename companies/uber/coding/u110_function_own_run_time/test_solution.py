import random
import unittest

from solution import exclusive_time, exclusive_time_points, inclusive_time

FUNCTIONS = (exclusive_time, exclusive_time_points, inclusive_time)
SOURCE = ["0:start:0", "1:start:2", "1:end:5", "0:end:6"]


def random_calls(rng, n, steps, whole_units):
    """Return the lines of a properly nested run, with ties as often as allowed."""
    lines, open_calls, instant = [], [], rng.randint(0, 3)
    shortest = 1 if whole_units else 0
    for step in range(steps):
        instant += rng.choice([0, 0, 0, 1, 2])
        if open_calls and rng.random() < 0.5:
            function, started = open_calls.pop()
            instant = max(instant, started + shortest)
            lines.append(f"{function}:end:{instant - shortest}")
        else:
            function = rng.randrange(n)
            open_calls.append((function, instant))
            lines.append(f"{function}:start:{instant}")
    while open_calls:
        function, started = open_calls.pop()
        instant = max(instant + rng.choice([0, 1]), started + shortest)
        lines.append(f"{function}:end:{instant - shortest}")
    return lines


def call_ranges(lines, whole_units):
    """Return (function, first unit, unit after the last) per call, in start order."""
    ranges = []
    for i, line in enumerate(lines):
        function, event, time = line.split(":")
        if event == "end":
            continue
        depth = 1
        for later in lines[i + 1:]:
            depth += 1 if later.split(":")[1] == "start" else -1
            if depth == 0:
                break
        stop = int(later.split(":")[2]) + (1 if whole_units else 0)
        ranges.append((int(function), int(time), stop))
    return ranges


def brute(n, lines, whole_units):
    """Mark every unit with the call that started last. Return (own, open) lists."""
    owner, covered = {}, [set() for _ in range(n)]
    for function, start, stop in call_ranges(lines, whole_units):
        for unit in range(start, stop):
            owner[unit] = function
            covered[function].add(unit)
    own = [0] * n
    for function in owner.values():
        own[function] += 1
    return own, [len(units) for units in covered]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(exclusive_time(2, SOURCE), [3, 4])

    def test_recursive_call(self):
        logs = ["0:start:0", "0:start:2", "0:end:4", "0:end:5"]
        self.assertEqual(exclusive_time(1, logs), [6])
        self.assertEqual(inclusive_time(1, logs), [6])

    def test_calls_with_no_gap(self):
        logs = ["0:start:0", "0:end:0", "1:start:1", "1:end:3", "0:start:4", "0:end:4"]
        self.assertEqual(exclusive_time(2, logs), [2, 3])

    def test_idle_time_and_unused_function(self):
        logs = ["2:start:5", "2:end:6", "0:start:9", "0:end:9"]
        self.assertEqual(exclusive_time(3, logs), [1, 0, 2])

    def test_inner_call_uses_every_unit(self):
        logs = ["0:start:3", "1:start:3", "1:end:4", "0:end:4"]
        self.assertEqual(exclusive_time(2, logs), [0, 2])

    def test_variant_examples(self):
        self.assertEqual(inclusive_time(2, SOURCE), [7, 4])
        self.assertEqual(exclusive_time_points(2, SOURCE), [3, 3])


class EdgeTests(unittest.TestCase):
    def test_empty_log(self):
        for function in FUNCTIONS:
            self.assertEqual(function(3, []), [0, 0, 0])

    def test_single_unit(self):
        logs = ["0:start:4", "0:end:4"]
        self.assertEqual(exclusive_time(1, logs), [1])
        self.assertEqual(inclusive_time(1, logs), [1])
        self.assertEqual(exclusive_time_points(1, logs), [0])

    def test_call_at_the_first_and_last_unit_of_its_caller(self):
        logs = ["0:start:0", "1:start:0", "1:end:0", "1:start:5", "1:end:5", "0:end:5"]
        self.assertEqual(exclusive_time(2, logs), [4, 2])

    def test_function_open_twice_with_another_between(self):
        logs = ["0:start:0", "1:start:1", "0:start:2", "0:end:3", "1:end:4", "0:end:5"]
        self.assertEqual(exclusive_time(2, logs), [4, 2])
        self.assertEqual(inclusive_time(2, logs), [6, 4])

    def test_touching_calls(self):
        touching = ["0:start:0", "0:end:4", "1:start:4", "1:end:6"]
        self.assertEqual(exclusive_time_points(2, touching), [4, 2])
        for function in (exclusive_time, inclusive_time):
            with self.assertRaises(ValueError):
                function(2, touching)

    def test_leading_zeros_largest_id_and_large_times(self):
        big = 10**18
        logs = [f"099:start:{big}", f"99:end:0{big + 1}"]
        self.assertEqual(exclusive_time(100, logs), [0] * 99 + [2])

    def test_any_iterable_is_accepted(self):
        self.assertEqual(exclusive_time(2, iter(SOURCE)), [3, 4])

    def test_deep_recursion(self):
        depth = 20000
        logs = [f"{i % 2}:start:{i}" for i in range(depth)]
        logs += [f"{i % 2}:end:{2 * depth - 1 - i}" for i in reversed(range(depth))]
        self.assertEqual(exclusive_time(2, logs), [depth, depth])
        self.assertEqual(inclusive_time(2, logs), [2 * depth, 2 * depth - 2])


class AdversarialTests(unittest.TestCase):
    def test_three_nested_calls_share_one_unit(self):
        logs = ["0:start:7", "1:start:7", "2:start:7", "2:end:7", "1:end:7", "0:end:7"]
        self.assertEqual(exclusive_time(3, logs), [0, 0, 1])
        self.assertEqual(inclusive_time(3, logs), [1, 1, 1])
        self.assertEqual(exclusive_time_points(3, logs), [0, 0, 0])

    def test_two_digit_id_with_two_neighboring_calls_inside(self):
        logs = ["10:start:0", "2:start:1", "2:end:1", "2:start:2", "2:end:2", "10:end:2"]
        self.assertEqual(exclusive_time(11, logs), [0, 0, 2] + [0] * 7 + [1])
        self.assertEqual(inclusive_time(11, logs), [0, 0, 2] + [0] * 7 + [3])

class InvalidInputTests(unittest.TestCase):
    def check(self, n, logs):
        for function in FUNCTIONS:
            with self.subTest(function=function.__name__, n=n, logs=logs):
                with self.assertRaises(ValueError):
                    function(n, logs)

    def test_bad_n(self):
        for n in (0, -1, 1.0, True, "1", None):
            self.check(n, [])

    def test_broken_lines(self):
        for line in (
            "", "0", "0:start", "0:start:0:1", ":start:0", "0:begin:0", "0:START:0",
            "0:start:", "0:start:-1", "0:start:+1", "0:start: 1", "0:start:1.5",
            "-1:start:0", "1:start:0", "a:start:0", "0:start:\u0663", "\u00b2:start:0",
            7, None, ("0", "start", "0"),
        ):
            self.check(1, [line, "0:end:20"])

    def test_broken_logs(self):
        for logs in (
            ["0:end:3"],
            ["0:start:0"],
            ["0:start:0", "1:end:3"],
            ["0:start:0", "1:start:1", "0:end:2", "1:end:3"],
            ["0:start:0", "0:end:1", "0:end:2"],
            ["0:start:5", "0:end:4"],
            ["0:start:5", "0:end:8", "1:start:6", "1:end:9"],
            ["0:start:0", "1:start:3", "1:end:5", "0:end:4"],
        ):
            self.check(2, logs)


class RandomTests(unittest.TestCase):
    def test_against_unit_marking(self):
        rng = random.Random(110)
        for _ in range(1200):
            n = rng.randint(1, 4)
            logs = random_calls(rng, n, rng.randint(0, 14), whole_units=True)
            own, opened = brute(n, logs, whole_units=True)
            self.assertEqual(exclusive_time(n, logs), own, logs)
            self.assertEqual(inclusive_time(n, logs), opened, logs)

    def test_points_against_unit_marking(self):
        rng = random.Random(1101)
        for _ in range(1200):
            n = rng.randint(1, 4)
            logs = random_calls(rng, n, rng.randint(0, 14), whole_units=False)
            own, _ = brute(n, logs, whole_units=False)
            self.assertEqual(exclusive_time_points(n, logs), own, logs)


if __name__ == "__main__":
    unittest.main()
