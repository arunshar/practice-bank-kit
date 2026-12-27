import random
import unittest

from solution import (
    all_function_times,
    target_times,
    target_times_every_call,
    target_times_keep_grandchildren,
    target_times_so_far,
    target_times_whole_units,
)

NESTED = ["main:start:0", "parse:start:2", "parse:end:5", "main:end:9"]
RECURSIVE = [
    "f:start:0", "f:start:2", "g:start:3", "g:end:6", "f:end:7", "f:end:10",
]
TWICE = [
    "a:start:0", "a:end:3", "b:start:5", "a:start:6", "a:end:8", "b:end:9",
]
PAGE = [
    "AB:start:0", "CD:start:3", "EF:start:5", "EF:end:6", "CD:end:8",
    "AB:end:9",
]
UNFINISHED = ["main:start:0", "parse:start:2", "parse:end:5", "load:start:7"]


def random_events(rng, names, steps, min_length):
    """Return (name, event, instant) triples of a properly nested run."""
    events, stack, time = [], [], rng.randint(0, 3)
    for _ in range(steps):
        time += rng.choice([0, 0, 1, 2, 3])
        if stack and rng.random() < 0.5:
            name, started = stack.pop()
            time = max(time, started + min_length)
            events.append((name, "end", time))
        else:
            name = rng.choice(names)
            stack.append((name, time))
            events.append((name, "start", time))
    open_count = len(stack)
    while stack:
        name, started = stack.pop()
        time = max(time + rng.randint(0, 2), started + min_length)
        events.append((name, "end", time))
    return events, open_count


def to_lines(events, end_shift=0):
    return [
        f"{name}:{event}:{time - (end_shift if event == 'end' else 0)}"
        for name, event, time in events
    ]


def brute(events, target, stop):
    """Replay the log for each unit of time and look at the open calls.

    Return (inclusive counted once, inclusive for every call, exclusive,
    exclusive when only a direct child's own running is left out).
    """
    once = every = own = kept = 0
    for unit in range(stop):
        stack = []
        for name, event, time in events:
            if time > unit:
                break
            if event == "start":
                stack.append(name)
            else:
                stack.pop()
        once += target in stack
        every += stack.count(target)
        own += bool(stack) and stack[-1] == target
        child = len(stack) > 1 and stack[-2] == target and stack[-1] != target
        kept += target in stack and not child
    return once, every, own, kept


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(target_times_whole_units(PAGE, "AB"), (10, 4))
        self.assertEqual(target_times(PAGE, "AB"), (9, 4))

    def test_keep_grandchildren(self):
        self.assertEqual(target_times_keep_grandchildren(PAGE, "AB"), (9, 5))
        self.assertEqual(target_times_keep_grandchildren(PAGE, "CD"), (5, 4))
        self.assertEqual(target_times_keep_grandchildren(NESTED, "main"), (9, 6))
        self.assertEqual(target_times_keep_grandchildren(RECURSIVE, "f"), (10, 7))

    def test_example_1(self):
        self.assertEqual(target_times(NESTED, "main"), (9, 6))
        self.assertEqual(target_times(NESTED, "parse"), (3, 3))

    def test_example_2(self):
        self.assertEqual(target_times(RECURSIVE, "f"), (10, 7))
        self.assertEqual(target_times(RECURSIVE, "g"), (3, 3))

    def test_example_3(self):
        self.assertEqual(target_times(TWICE, "a"), (5, 5))
        self.assertEqual(target_times(TWICE, "b"), (4, 2))
        self.assertEqual(target_times(TWICE, "c"), (0, 0))

    def test_every_call(self):
        self.assertEqual(target_times_every_call(RECURSIVE, "f"), (15, 7))
        self.assertEqual(target_times_every_call(TWICE, "a"), (5, 5))

    def test_whole_units(self):
        self.assertEqual(target_times_whole_units(NESTED, "main"), (10, 6))
        self.assertEqual(target_times_whole_units(NESTED, "parse"), (4, 4))

    def test_all_functions(self):
        self.assertEqual(
            all_function_times(NESTED), {"main": (9, 6), "parse": (3, 3)})
        self.assertEqual(
            all_function_times(RECURSIVE), {"f": (10, 7), "g": (3, 3)})
        self.assertEqual(all_function_times(TWICE), {"a": (5, 5), "b": (4, 2)})

    def test_so_far(self):
        self.assertEqual(target_times_so_far(UNFINISHED, "main", 12), (12, 4))
        self.assertEqual(target_times_so_far(UNFINISHED, "load", 12), (5, 5))
        self.assertEqual(target_times_so_far(UNFINISHED, "parse", 12), (3, 3))


class EdgeTests(unittest.TestCase):
    def test_keep_grandchildren_under_recursion(self):
        # g is a child of the inner f, and h runs below that child.
        log = [
            "f:start:0", "f:start:1", "g:start:2", "h:start:4", "h:end:8",
            "g:end:9", "f:end:11", "f:end:12",
        ]
        self.assertEqual(target_times(log, "f"), (12, 5))
        self.assertEqual(target_times_keep_grandchildren(log, "f"), (12, 9))

    def test_keep_grandchildren_when_the_target_returns_lower_down(self):
        # The inner f is a grandchild, and the k that it calls is a child.
        log = [
            "f:start:0", "g:start:1", "f:start:3", "k:start:6", "k:end:10",
            "f:end:11", "g:end:13", "f:end:14",
        ]
        self.assertEqual(target_times(log, "f"), (14, 6))
        self.assertEqual(target_times_keep_grandchildren(log, "f"), (14, 6))

    def test_empty_log(self):
        self.assertEqual(target_times([], "f"), (0, 0))
        self.assertEqual(target_times_every_call([], "f"), (0, 0))
        self.assertEqual(target_times_keep_grandchildren([], "f"), (0, 0))
        self.assertEqual(target_times_whole_units([], "f"), (0, 0))
        self.assertEqual(target_times_so_far([], "f", 7), (0, 0))
        self.assertEqual(all_function_times([]), {})

    def test_zero_length_call(self):
        log = ["f:start:4", "f:end:4"]
        self.assertEqual(target_times(log, "f"), (0, 0))
        self.assertEqual(all_function_times(log), {"f": (0, 0)})
        self.assertEqual(target_times_whole_units(log, "f"), (1, 1))

    def test_first_line_after_time_zero(self):
        self.assertEqual(target_times(["f:start:100", "f:end:103"], "f"), (3, 3))

    def test_touching_calls(self):
        log = ["f:start:0", "f:end:4", "f:start:4", "f:end:6"]
        self.assertEqual(target_times(log, "f"), (6, 6))
        with self.assertRaises(ValueError):
            target_times_whole_units(log, "f")
        apart = ["f:start:0", "f:end:4", "f:start:5", "f:end:6"]
        self.assertEqual(target_times_whole_units(apart, "f"), (7, 7))

    def test_nested_calls_end_together(self):
        log = ["f:start:0", "g:start:2", "g:end:5", "f:end:5"]
        self.assertEqual(target_times(log, "f"), (5, 2))
        self.assertEqual(target_times_whole_units(log, "f"), (6, 2))

    def test_child_starts_with_its_caller(self):
        log = ["f:start:3", "g:start:3", "g:end:5", "f:end:8"]
        self.assertEqual(target_times(log, "f"), (5, 3))
        self.assertEqual(target_times_whole_units(log, "f"), (6, 3))

    def test_target_through_another_function(self):
        log = [
            "f:start:0", "g:start:1", "f:start:2", "f:end:4", "g:end:5",
            "f:end:6",
        ]
        self.assertEqual(target_times(log, "f"), (6, 4))
        self.assertEqual(target_times_every_call(log, "f"), (8, 4))
        self.assertEqual(all_function_times(log), {"f": (6, 4), "g": (4, 2)})

    def test_ids_with_colons_and_exact_match(self):
        log = ["net::send:start:4", "0:start:5", "0:end:6", "net::send:end:9"]
        self.assertEqual(target_times(log, "net::send"), (5, 4))
        self.assertEqual(target_times(log, "0"), (1, 1))
        self.assertEqual(target_times(log, "00"), (0, 0))
        self.assertEqual(target_times(["é:start:0", "é:end:2"], "é"), (2, 2))

    def test_accepts_any_iterable(self):
        self.assertEqual(target_times(iter(NESTED), "main"), (9, 6))

    def test_so_far_limits(self):
        self.assertEqual(target_times_so_far(UNFINISHED, "load", 7), (0, 0))
        self.assertEqual(target_times_so_far(NESTED, "main", 50), (9, 6))
        self.assertEqual(target_times_so_far(["f:start:1", "f:start:3"], "f", 9),
                         (8, 8))
        for bad in (6, -1, 7.5, "12", True, None):
            with self.subTest(now=bad), self.assertRaises(ValueError):
                target_times_so_far(UNFINISHED, "load", bad)
        with self.assertRaises(ValueError):
            target_times_so_far([], "f", True)

    def test_deep_nesting(self):
        depth = 100_000
        log = [f"f:start:{i}" for i in range(depth)]
        log += [f"f:end:{depth + i}" for i in range(depth)]
        total = 2 * depth - 1
        self.assertEqual(target_times(log, "f"), (total, total))
        self.assertEqual(
            target_times_keep_grandchildren(log, "f"), (total, total))
        self.assertEqual(all_function_times(log), {"f": (total, total)})
        # Call i is open from i to 2 * depth - 1 - i.
        every = sum(2 * depth - 1 - 2 * i for i in range(depth))
        self.assertEqual(target_times_every_call(log, "f"), (every, total))


class InvalidTests(unittest.TestCase):
    def assert_all_reject(self, log):
        calls = {
            "base": lambda: target_times(log, "f"),
            "every": lambda: target_times_every_call(log, "f"),
            "keep": lambda: target_times_keep_grandchildren(log, "f"),
            "units": lambda: target_times_whole_units(log, "f"),
            "so_far": lambda: target_times_so_far(log, "f", 10**6),
            "all": lambda: all_function_times(log),
        }
        for label, call in calls.items():
            with self.subTest(log=log, function=label):
                with self.assertRaises(ValueError):
                    call()

    def test_broken_lines(self):
        for line in (
            "", "f", "f:start", ":start:0", "f:begin:0", "f:START:0",
            "f:start:", "f:start:-1", "f:start:+1", "f:start: 1", "f:start:1 ",
            "f:start:1.5", "f:start:1_0", "f:start:\u0663", "f:start:\u00b2",
            7, None, ("f", "start", 0),
        ):
            self.assert_all_reject([line, "f:end:20"])

    def test_broken_logs(self):
        for log in (
            ["f:end:3"],
            ["f:start:0", "g:end:3"],
            ["f:start:0", "g:start:1", "f:end:2", "g:end:3"],
            ["f:start:0", "f:end:1", "f:end:2"],
            ["f:start:5", "f:end:4"],
            ["f:start:5", "f:end:6", "g:start:4", "g:end:8"],
            ["g:start:0", "g:end:9", "h:end:9"],
        ):
            self.assert_all_reject(log)

    def test_open_call_is_rejected(self):
        for call in (target_times, target_times_every_call,
                     target_times_whole_units, target_times_keep_grandchildren):
            with self.subTest(call=call.__name__), self.assertRaises(ValueError):
                call(UNFINISHED, "parse")
        with self.assertRaises(ValueError):
            all_function_times(UNFINISHED)

    def test_bad_target(self):
        for bad in ("", None, 0):
            for call in (target_times, target_times_every_call,
                         target_times_whole_units,
                         target_times_keep_grandchildren):
                with self.subTest(target=bad, call=call.__name__):
                    with self.assertRaises(ValueError):
                        call(NESTED, bad)
            with self.assertRaises(ValueError):
                target_times_so_far(NESTED, bad, 20)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(16)
        names = ["a", "b", "c"]
        for _ in range(400):
            events, _ = random_events(rng, names, rng.randint(0, 14), 0)
            log = to_lines(events)
            stop = events[-1][2] if events else 0
            table = all_function_times(log)
            self.assertEqual(set(table), {name for name, _, _ in events})
            for name in names:
                once, every, own, kept = brute(events, name, stop)
                self.assertEqual(
                    target_times_keep_grandchildren(log, name), (once, kept), log)
                self.assertEqual(target_times(log, name), (once, own), log)
                self.assertEqual(
                    target_times_every_call(log, name), (every, own), log)
                self.assertEqual(table.get(name, (0, 0)), (once, own), log)

    def test_whole_units_against_brute_force(self):
        rng = random.Random(636)
        names = ["a", "b", "c"]
        for _ in range(300):
            events, _ = random_events(rng, names, rng.randint(1, 14), 1)
            log = to_lines(events, end_shift=1)
            for name in names:
                once, _, own, _ = brute(events, name, events[-1][2])
                self.assertEqual(
                    target_times_whole_units(log, name), (once, own), log)

    def test_so_far_against_brute_force(self):
        rng = random.Random(2)
        names = ["a", "b"]
        for _ in range(300):
            events, open_count = random_events(rng, names, rng.randint(1, 14), 0)
            events = events[: len(events) - open_count]
            now = events[-1][2] + rng.randint(0, 4)
            for name in names:
                once, _, own, _ = brute(events, name, now)
                self.assertEqual(
                    target_times_so_far(to_lines(events), name, now), (once, own))


class AdversarialTests(unittest.TestCase):
    def test_ids_that_look_like_other_fields(self):
        log = ["start:end:start:007", ":start:8", ":end:9", "start:end:end:10"]
        with self.assertRaises(ValueError):  # ":start:8" has an empty id
            target_times(log, "start:end")
        log = ["start:end:start:007", "::start:8", "::end:9", "start:end:end:10"]
        self.assertEqual(target_times(log, "start:end"), (3, 2))
        self.assertEqual(target_times(log, ":"), (1, 1))

    def test_ties_between_siblings_and_recursive_calls(self):
        log = [
            "f:start:0", "f:start:0", "f:end:3", "g:start:3", "g:end:3",
            "f:start:3", "f:end:5", "f:end:5",
        ]
        self.assertEqual(target_times(log, "f"), (5, 5))
        self.assertEqual(target_times_every_call(log, "f"), (10, 5))
        self.assertEqual(all_function_times(log), {"f": (5, 5), "g": (0, 0)})

    def test_error_after_the_target_has_finished(self):
        good = ["f:start:0", "f:end:4"]
        for tail in (["g:start:3", "g:end:9"], ["g:end:5"], ["g:start:5"], ["bad"]):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                target_times(good + tail, "f")

    def test_whole_units_reject_a_shared_unit_inside_a_caller(self):
        log = ["f:start:0", "g:start:1", "g:end:2", "h:start:2", "h:end:3", "f:end:4"]
        self.assertEqual(target_times(log, "f"), (4, 2))
        with self.assertRaises(ValueError):
            target_times_whole_units(log, "f")

    def test_huge_timestamps(self):
        big = 10**30
        log = [f"f:start:{big}", f"f:end:{big + 7}"]
        self.assertEqual(target_times(log, "f"), (7, 7))
        self.assertEqual(target_times_whole_units(log, "f"), (8, 8))


class BoundaryAdversarialTests(unittest.TestCase):
    def test_many_calls_at_one_instant(self):
        log = ["g:start:5"] + ["f:start:5", "f:end:5"] * 500 + ["g:end:6"]
        self.assertEqual(target_times(log, "f"), (0, 0))
        self.assertEqual(target_times(log, "g"), (1, 1))
        with self.assertRaises(ValueError):
            target_times_whole_units(log, "f")

    def test_end_without_a_start_in_an_unfinished_log(self):
        for log in (["f:end:0"], ["f:start:0", "F:end:1"], ["f:start:0", "f :end:1"]):
            with self.subTest(log=log), self.assertRaises(ValueError):
                target_times_so_far(log, "f", 9)


if __name__ == "__main__":
    unittest.main()
