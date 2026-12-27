"""Tests for w005. They import only from the module `solution`."""
import itertools
import random
import unittest

from solution import Problem, ReadinessTracker, find_problems, is_vehicle_ready, ready_at


def oil(*pairs):
    """Build an oil-only log from (action letter, time) pairs."""
    return [["open" if a == "o" else "end", t, "oil"] for a, t in pairs]


def brute_ready(events, tie_rule):
    """Try every way to pair opens with ends, and check each pairing for overlaps.

    Times are replaced by positions so that every tie rule becomes one question:
    do all the closed ranges [open position, end position] stay apart?
    """
    first = {"end_first": "end", "open_first": "open"}.get(tie_rule)
    spots = []
    for index, (action, time, kind) in enumerate(events):
        if first is None:
            spot = (time, index)
        else:
            spot = (time, 0 if action == first else 1)
        spots.append((action, spot, kind))
    for kind in {k for _, _, k in spots}:
        opens = [s for a, s, k in spots if k == kind and a == "open"]
        ends = [s for a, s, k in spots if k == kind and a == "end"]
        if len(opens) != len(ends):
            return False
        if not any(
            all(s <= e for s, e in zip(opens, order))
            and all(e1 < s2 or e2 < s1
                    for (s1, e1), (s2, e2) in itertools.combinations(list(zip(opens, order)), 2))
            for order in itertools.permutations(ends)
        ):
            return False
    return True


def random_log(rng, most=8, top=6):
    kinds = ["oil", "brake", "tire"][: rng.randint(1, 3)]
    if rng.random() < 0.5:  # pure noise
        return [[rng.choice(["open", "end"]), rng.randint(0, top), rng.choice(kinds)]
                for _ in range(rng.randint(0, most))]
    log = []  # mostly well-formed jobs, so that True answers are common
    for kind in kinds:
        now = rng.randint(0, 2)
        for _ in range(rng.randint(0, 2)):
            stop = now + rng.randint(0, 3)
            log += [["open", now, kind], ["end", stop, kind]]
            now = stop + rng.randint(0, 2)
    if rng.random() < 0.6:
        rng.shuffle(log)
    return log


class TestExamples(unittest.TestCase):
    def test_question_table(self):
        cases = [
            ([["open", 1, "oil"], ["end", 4, "oil"]], True),
            ([["open", 1, "oil"], ["end", 4, "oil"], ["open", 6, "brake"]], False),
            ([["open", 1, "oil"], ["open", 2, "oil"], ["end", 3, "oil"], ["end", 4, "oil"]], False),
            ([["end", 2, "brake"]], False),
            ([["open", 1, "oil"], ["open", 2, "brake"], ["end", 3, "oil"], ["end", 5, "brake"]], True),
            ([["open", 1, "oil"], ["end", 3, "oil"], ["open", 7, "oil"], ["end", 9, "oil"]], True),
        ]
        for events, expected in cases:
            with self.subTest(events=events):
                self.assertIs(is_vehicle_ready(events), expected)


class TestReady(unittest.TestCase):
    def test_empty_log(self):
        self.assertIs(is_vehicle_ready([]), True)

    def test_unsorted_input(self):
        self.assertIs(is_vehicle_ready(oil(("e", 4), ("o", 1))), True)
        # The list looks fine, but the times put the end first.
        self.assertIs(is_vehicle_ready(oil(("o", 4), ("e", 1))), False)

    def test_input_is_not_changed(self):
        events = oil(("e", 4), ("o", 1))
        is_vehicle_ready(events)
        self.assertEqual(events, [["end", 4, "oil"], ["open", 1, "oil"]])

    def test_end_of_another_type_does_not_match(self):
        self.assertIs(is_vehicle_ready([["open", 1, "oil"], ["end", 2, "brake"]]), False)

    def test_double_open_with_one_end(self):
        self.assertIs(is_vehicle_ready(oil(("o", 1), ("o", 2), ("e", 3))), False)

    def test_double_end(self):
        self.assertIs(is_vehicle_ready(oil(("o", 1), ("e", 2), ("e", 3))), False)

    def test_early_problem_is_not_forgiven(self):
        self.assertIs(is_vehicle_ready(oil(("e", 0), ("o", 1), ("e", 2))), False)

    def test_types_are_exact_and_times_may_be_negative(self):
        self.assertIs(is_vehicle_ready([["open", 1, "Oil"], ["end", 2, "oil"]]), False)
        self.assertIs(is_vehicle_ready([("open", -5, "new part"), ("end", -2, "new part")]), True)

    def test_types_that_look_alike_stay_apart(self):
        # A trailing space or an accent written as two characters makes a different type.
        for other in ("oil ", "OIL", "o\u0131l"):
            with self.subTest(other=other):
                self.assertIs(is_vehicle_ready([["open", 1, "oil"], ["end", 2, other]]), False)
        self.assertIs(is_vehicle_ready([["open", 1, "caf\u00e9"], ["end", 2, "cafe\u0301"]]), False)

    def test_very_large_times_are_compared_exactly(self):
        # These two times become equal when they are converted to float.
        big = 2 ** 60
        self.assertIs(is_vehicle_ready(oil(("e", big + 1), ("o", big))), True)
        self.assertIs(is_vehicle_ready(oil(("o", big + 1), ("e", big))), False)

    def test_large_log(self):
        events = []
        for i in range(50_000):
            events += [["open", 2 * i, "oil"], ["end", 2 * i + 1, "oil"]]
        random.Random(1).shuffle(events)
        self.assertIs(is_vehicle_ready(events), True)


class TestTies(unittest.TestCase):
    def test_touching_jobs(self):
        end_listed_first = oil(("o", 1), ("e", 5), ("o", 5), ("e", 9))
        open_listed_first = oil(("o", 1), ("o", 5), ("e", 5), ("e", 9))
        for events in (end_listed_first, open_listed_first):
            self.assertIs(is_vehicle_ready(events), True)
            self.assertIs(is_vehicle_ready(events, tie_rule="end_first"), True)
            self.assertIs(is_vehicle_ready(events, tie_rule="open_first"), False)
        self.assertIs(is_vehicle_ready(end_listed_first, tie_rule="input_order"), True)
        self.assertIs(is_vehicle_ready(open_listed_first, tie_rule="input_order"), False)

    def test_zero_length_job(self):
        events = oil(("o", 5), ("e", 5))
        self.assertIs(is_vehicle_ready(events), False)
        self.assertIs(is_vehicle_ready(events, tie_rule="open_first"), True)
        self.assertIs(is_vehicle_ready(events, tie_rule="input_order"), True)
        self.assertIs(is_vehicle_ready(events[::-1], tie_rule="input_order"), False)

    def test_tie_between_types_is_harmless(self):
        events = [["open", 1, "oil"], ["open", 1, "brake"], ["end", 2, "brake"], ["end", 2, "oil"]]
        for rule in ("end_first", "open_first", "input_order"):
            self.assertIs(is_vehicle_ready(events, tie_rule=rule), True)

    def test_unknown_rule(self):
        for call in (is_vehicle_ready, find_problems):
            for rule in ("random", "", None, [], "END_FIRST"):
                with self.subTest(call=call.__name__, rule=rule), self.assertRaises(ValueError):
                    call([], tie_rule=rule)


class TestValidation(unittest.TestCase):
    BAD = [
        ["close", 1, "oil"], ["OPEN", 1, "oil"], ["", 1, "oil"], [None, 1, "oil"],
        ["open", "1", "oil"], ["open", 1.5, "oil"], ["open", True, "oil"], ["open", None, "oil"],
        ["open", 1, ""], ["open", 1, 7], ["open", 1, None],
    ]

    def test_bad_fields(self):
        for bad in self.BAD:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    is_vehicle_ready([bad])
                with self.assertRaises(ValueError):
                    find_problems([bad])
                with self.assertRaises(ValueError):
                    ready_at([bad], [])
                with self.assertRaises(ValueError):
                    ReadinessTracker().record(*bad)

    def test_bad_shape(self):
        for bad in ([], ["open", 1], ["open", 1, "oil", "x"], "open", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                is_vehicle_ready([bad])

    def test_bad_entry_after_a_broken_rule_still_raises(self):
        with self.assertRaises(ValueError):
            is_vehicle_ready([["end", 1, "oil"], ["close", 2, "oil"]])


class TestFindProblems(unittest.TestCase):
    def test_clean_log(self):
        self.assertEqual(find_problems([]), [])
        self.assertEqual(find_problems(oil(("e", 4), ("o", 1))), [])

    def test_every_kind_in_order(self):
        events = [
            ["open", 9, "tire"], ["open", 1, "oil"], ["end", 2, "brake"], ["open", 3, "oil"],
            ["open", 9, "belt"], ["open", 8, "wiper"],
        ]
        self.assertEqual(find_problems(events), [
            Problem("end_without_open", 2, "brake"),
            Problem("double_open", 3, "oil"),
            Problem("never_closed", 1, "oil"),
            Problem("never_closed", 8, "wiper"),
            Problem("never_closed", 9, "belt"),
            Problem("never_closed", 9, "tire"),
        ])

    def test_second_open_is_ignored(self):
        self.assertEqual(find_problems(oil(("o", 1), ("o", 2), ("e", 3))),
                         [Problem("double_open", 2, "oil")])
        self.assertEqual(find_problems(oil(("o", 1), ("o", 2), ("e", 3), ("e", 4))),
                         [Problem("double_open", 2, "oil"), Problem("end_without_open", 4, "oil")])

    def test_tie_rules(self):
        events = oil(("o", 5), ("e", 5))
        self.assertEqual(find_problems(events), [Problem("end_without_open", 5, "oil"),
                                                 Problem("never_closed", 5, "oil")])
        self.assertEqual(find_problems(events, tie_rule="open_first"), [])
        self.assertEqual(find_problems(events, tie_rule="input_order"), [])


class TestReadyAt(unittest.TestCase):
    def test_boundaries(self):
        events = [["end", 5, "oil"], ["open", 2, "oil"], ["open", 4, "brake"], ["end", 7, "brake"]]
        self.assertEqual(ready_at(events, [7, 1, 2, 4, 5, 6, 8, 2]),
                         [True, True, False, False, False, False, True, False])

    def test_touching_jobs_leave_no_gap(self):
        events = oil(("o", 1), ("e", 5), ("o", 5), ("e", 9))
        self.assertEqual(ready_at(events, [0, 5, 9]), [True, False, True])

    def test_unclosed_job_lasts_forever(self):
        self.assertEqual(ready_at(oil(("o", 3)), [2, 3, 10**12]), [True, False, False])

    def test_empty(self):
        self.assertEqual(ready_at([], [0, 5]), [True, True])
        self.assertEqual(ready_at(oil(("o", 1)), []), [])

    def test_undefined_history_and_bad_queries(self):
        for events in (oil(("e", 1)), oil(("o", 1), ("o", 2), ("e", 3)), oil(("o", 5), ("e", 5))):
            with self.subTest(events=events), self.assertRaises(ValueError):
                ready_at(events, [0])
        for query in ("1", 1.5, None, True):
            with self.subTest(query=query), self.assertRaises(ValueError):
                ready_at([], [query])


class TestTracker(unittest.TestCase):
    def test_normal_use(self):
        tracker = ReadinessTracker()
        self.assertIs(tracker.is_ready(), True)
        seen = []
        for event in [("open", 1, "oil"), ("open", 2, "brake"), ("end", 2, "oil"),
                      ("end", 5, "brake"), ("open", 5, "brake"), ("end", 5, "brake")]:
            tracker.record(*event)
            seen.append(tracker.is_ready())
        self.assertEqual(seen, [False, False, False, True, False, True])

    def test_broken_rule_stays_broken(self):
        for events in (oil(("e", 1)), oil(("o", 1), ("o", 2), ("e", 3))):
            tracker = ReadinessTracker()
            for event in events + oil(("o", 8), ("e", 9)):
                tracker.record(*event)
            self.assertIs(tracker.is_ready(), False)

    def test_rejected_call_changes_nothing(self):
        tracker = ReadinessTracker()
        tracker.record("open", 5, "oil")
        for bad in (("end", 4, "oil"), ("close", 9, "oil"), ("end", 9, "")):
            with self.assertRaises(ValueError):
                tracker.record(*bad)
        self.assertIs(tracker.is_ready(), False)
        tracker.record("end", 5, "oil")  # still legal, so the clock never moved to 9
        self.assertIs(tracker.is_ready(), True)


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20261028)
        seen = {}
        for _ in range(4000):
            events = random_log(rng)
            for rule in ("end_first", "open_first", "input_order"):
                expected = brute_ready(events, rule)
                self.assertIs(is_vehicle_ready(events, tie_rule=rule), expected, (events, rule))
                self.assertEqual(find_problems(events, tie_rule=rule) == [], expected, (events, rule))
                seen[rule, expected] = seen.get((rule, expected), 0) + 1
            in_order = sorted(events, key=lambda e: e[1])
            tracker = ReadinessTracker()
            for event in in_order:
                tracker.record(*event)
            self.assertIs(tracker.is_ready(), brute_ready(events, "input_order"), events)
        # Both answers must be common under every rule, or the comparison proves little.
        self.assertEqual(len(seen), 6)
        self.assertGreater(min(seen.values()), 200)

    def test_queries_against_direct_check(self):
        rng = random.Random(5)
        for _ in range(1000):
            jobs, events = [], []
            for kind in ("oil", "brake", "tire"):
                now = rng.randint(-3, 3)
                for _ in range(rng.randint(0, 3)):
                    stop = now + rng.randint(1, 4)
                    jobs.append((now, stop))
                    events += [["open", now, kind], ["end", stop, kind]]
                    now = stop + rng.randint(0, 3)
                if rng.random() < 0.2:
                    jobs.append((now, float("inf")))
                    events.append(["open", now, kind])
            rng.shuffle(events)
            queries = [rng.randint(-5, 25) for _ in range(10)]
            expected = [not any(s <= q < e for s, e in jobs) for q in queries]
            self.assertEqual(ready_at(events, queries), expected, (events, queries))


if __name__ == "__main__":
    unittest.main()
