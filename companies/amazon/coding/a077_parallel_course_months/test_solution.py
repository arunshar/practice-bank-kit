import random
import unittest

from solution import (
    bottleneck_courses,
    courses_worth_shortening,
    earliest_times,
    minimum_time,
    minimum_time_from_line,
    spare_months,
)

ALL_FUNCTIONS = (
    minimum_time,
    earliest_times,
    spare_months,
    bottleneck_courses,
    courses_worth_shortening,
)

DIAMOND = (4, [[1, 2], [1, 3], [2, 4], [3, 4]], [2, 6, 1, 3])
TWO_CHAINS = (4, [[1, 2], [3, 4]], [1, 9, 9, 1])
SOURCE = (3, [[1, 3], [2, 3]], [3, 2, 5])


def brute_total(n, relations, time):
    """Simulate month by month. A duration of 0 is allowed here."""
    left = list(time)
    done = set()
    month = 0
    while True:
        # Settle everything that is finished or takes no time at this moment.
        changed = True
        while changed:
            changed = False
            for c in range(1, n + 1):
                open_now = all(u in done for u, v in relations if v == c)
                if c not in done and open_now and left[c - 1] == 0:
                    done.add(c)
                    changed = True
        if len(done) == n:
            return month
        running = [
            c for c in range(1, n + 1)
            if c not in done and all(u in done for u, v in relations if v == c)
        ]
        for c in running:
            left[c - 1] -= 1
        month += 1


def changed_time(time, course, delta):
    copy = list(time)
    copy[course - 1] += delta
    return copy


def random_case(rng, largest_n=6, largest_time=5):
    n = rng.randint(1, largest_n)
    names = list(range(1, n + 1))
    rng.shuffle(names)  # Edges must not always go from a small label to a large one.
    density = rng.random()
    relations = [
        [names[i], names[j]]
        for i in range(n) for j in range(i + 1, n) if rng.random() < density
    ]
    rng.shuffle(relations)
    return n, relations, [rng.randint(1, largest_time) for _ in range(n)]


class MinimumTimeTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(minimum_time(*SOURCE), 8)

    def test_bank_examples(self):
        self.assertEqual(minimum_time(*DIAMOND), 11)
        self.assertEqual(minimum_time(*TWO_CHAINS), 10)
        self.assertEqual(minimum_time(3, [], [4, 7, 2]), 7)

    def test_single_course(self):
        self.assertEqual(minimum_time(1, [], [5]), 5)

    def test_edges_against_label_order(self):
        self.assertEqual(minimum_time(3, [[3, 2], [2, 1]], [1, 2, 4]), 7)

    def test_shortcut_edge_does_not_win(self):
        self.assertEqual(minimum_time(3, [[1, 3], [1, 2], [2, 3]], [1, 5, 1]), 7)

    def test_longest_course_can_be_off_the_last_course(self):
        self.assertEqual(minimum_time(3, [[1, 2]], [1, 1, 9]), 9)

    def test_start_equals_prerequisite_finish(self):
        self.assertEqual(minimum_time(2, [[1, 2]], [1, 1]), 2)

    def test_late_prerequisite_is_taken_first(self):
        # Course 4 hears from course 1 first, but course 3 finishes later,
        # and course 2 finishes last although nothing needs it.
        relations = [[1, 4], [1, 3], [3, 4], [1, 2]]
        self.assertEqual(minimum_time(4, relations, [5, 9, 2, 1]), 14)
        self.assertEqual(minimum_time(4, relations, [5, 1, 2, 1]), 8)

    def test_repeated_pair_has_no_effect(self):
        self.assertEqual(minimum_time(3, [[1, 3], [1, 3], [2, 3]], [3, 2, 5]), 8)

    def test_inputs_are_not_changed(self):
        relations, time = [[1, 3], [2, 3]], [3, 2, 5]
        for function in ALL_FUNCTIONS:
            function(3, relations, time)
        self.assertEqual((relations, time), ([[1, 3], [2, 3]], [3, 2, 5]))

    def test_long_chain_at_the_limits(self):
        n = 50_000
        chain = [[i, i + 1] for i in range(1, n)]
        self.assertEqual(minimum_time(n, chain, [10_000] * n), 500_000_000)
        self.assertEqual(spare_months(n, chain, [10_000] * n), [0] * n)

    def test_wide_graph_at_the_limits(self):
        n = 50_000
        star = [[i, n] for i in range(1, n)]
        self.assertEqual(minimum_time(n, star, list(range(1, n)) + [7]), n - 1 + 7)

    def test_random_against_simulation(self):
        rng = random.Random(77)
        for _ in range(1500):
            case = random_case(rng)
            with self.subTest(case=case):
                self.assertEqual(minimum_time(*case), brute_total(*case))


class ValidationTests(unittest.TestCase):
    def assert_rejected(self, n, relations, time):
        for function in ALL_FUNCTIONS:
            with self.subTest(function=function.__name__, n=n, relations=relations):
                with self.assertRaises(ValueError):
                    function(n, relations, time)

    def test_bad_labels(self):
        for label in (0, -1, 3, True, 1.0, "1", None):
            self.assert_rejected(2, [[label, 2]], [1, 1])
            self.assert_rejected(2, [[1, label]], [1, 1])

    def test_bad_pair_shape(self):
        for entry in ([1], [1, 2, 2], [], 5):
            self.assert_rejected(2, [entry], [1, 1])

    def test_bad_n(self):
        for n in (0, -1):
            self.assert_rejected(n, [], [])
        self.assert_rejected(True, [], [1])
        self.assert_rejected(1.0, [], [1])

    def test_bad_time(self):
        for time in ([1], [1, 1, 1], [1, 0], [1, -2], [1, 1.5], [1, True]):
            self.assert_rejected(2, [], time)

    def test_cycles(self):
        self.assert_rejected(1, [[1, 1]], [1])
        self.assert_rejected(2, [[1, 2], [2, 1]], [1, 1])
        self.assert_rejected(4, [[1, 2], [2, 3], [3, 2], [3, 4]], [1, 1, 1, 1])


class JsonLineTests(unittest.TestCase):
    def test_source_line(self):
        line = '{"n":3,"relations":[[1,3],[2,3]],"time":[3,2,5]}'
        self.assertEqual(minimum_time_from_line(line), 8)
        self.assertEqual(minimum_time_from_line(line + "\n"), 8)

    def test_bad_lines(self):
        for line in (
            "", "nope", "[]", "3", "{}",
            '{"n":1,"relations":[]}',
            '{"n":1,"relations":null,"time":[1]}',
            '{"n":"1","relations":[],"time":[1]}',
            '{"n":2,"relations":[[0,1]],"time":[1,1]}',
        ):
            with self.subTest(line=line), self.assertRaises(ValueError):
                minimum_time_from_line(line)

    def test_deeply_nested_text(self):
        # Middle depths parse, but printing the value would overflow the stack.
        for depth in (1000, 60_000, 90_000, 1_000_000):
            nested = "[" * depth + "]" * depth
            for text in (nested, '{"n":2,"relations":[[' + nested + ',1]],"time":[1,1]}'):
                with self.subTest(depth=depth), self.assertRaises(ValueError):
                    minimum_time_from_line(text)


class VariantTests(unittest.TestCase):
    def test_earliest_times(self):
        self.assertEqual(earliest_times(*SOURCE), [(0, 3), (0, 2), (3, 8)])
        self.assertEqual(earliest_times(*DIAMOND), [(0, 2), (2, 8), (2, 3), (8, 11)])

    def test_spare_months(self):
        self.assertEqual(spare_months(*SOURCE), [0, 1, 0])
        self.assertEqual(spare_months(*DIAMOND), [0, 0, 5, 0])
        self.assertEqual(spare_months(3, [], [4, 7, 2]), [3, 0, 5])

    def test_bottleneck_courses(self):
        self.assertEqual(bottleneck_courses(*SOURCE), [1, 3])
        self.assertEqual(bottleneck_courses(*DIAMOND), [1, 2, 4])
        self.assertEqual(bottleneck_courses(*TWO_CHAINS), [1, 2, 3, 4])

    def test_courses_worth_shortening(self):
        self.assertEqual(courses_worth_shortening(*SOURCE), [1, 3])
        self.assertEqual(courses_worth_shortening(*DIAMOND), [1, 2, 4])
        self.assertEqual(courses_worth_shortening(*TWO_CHAINS), [])
        # Courses 2 and 3 tie, so only the shared ends help.
        tied = (4, [[1, 2], [1, 3], [2, 4], [3, 4]], [2, 6, 6, 3])
        self.assertEqual(courses_worth_shortening(*tied), [1, 4])
        # Course 1 runs beside the whole chain 2, 3, 4, even after course 3 ends.
        beside = (4, [[2, 3], [3, 4]], [4, 1, 1, 2])
        self.assertEqual(courses_worth_shortening(*beside), [])
        # The result is sorted by label and not by start month.
        self.assertEqual(courses_worth_shortening(2, [[2, 1]], [1, 1]), [1, 2])

    def test_worth_shortening_when_courses_only_touch(self):
        # Course 3 runs from month 0 to 9 beside the chain 1, 2 and ends with it.
        beside = (4, [[1, 2], [2, 4], [3, 4]], [4, 5, 9, 1])
        self.assertEqual(bottleneck_courses(*beside), [1, 2, 3, 4])
        self.assertEqual(courses_worth_shortening(*beside), [4])
        # One month less for course 3 leaves a single critical chain.
        self.assertEqual(
            courses_worth_shortening(4, beside[1], [4, 5, 8, 1]), [1, 2, 4]
        )

    def test_random_variants(self):
        rng = random.Random(2050)
        for _ in range(400):
            n, relations, time = case = random_case(rng, 6, 4)
            total = brute_total(*case)
            spare, longer, shorter, times = [], [], [], []
            for c in range(1, n + 1):
                # A delayed start has the same effect as extra months on the course.
                delay = 0
                while brute_total(n, relations, changed_time(time, c, delay + 1)) == total:
                    delay += 1
                spare.append(delay)
                if delay == 0:
                    longer.append(c)
                if brute_total(n, relations, changed_time(time, c, -1)) == total - 1:
                    shorter.append(c)
                # Keep only the courses that lead to c to find when c can finish.
                needed = {c}
                for _ in range(n):
                    needed |= {u for u, v in relations if v in needed}
                only = [t if i + 1 in needed else 0 for i, t in enumerate(time)]
                kept = [r for r in relations if r[0] in needed and r[1] in needed]
                finish = brute_total(n, kept, only)
                times.append((finish - time[c - 1], finish))
            with self.subTest(case=case):
                self.assertEqual(earliest_times(*case), times)
                self.assertEqual(spare_months(*case), spare)
                self.assertEqual(bottleneck_courses(*case), longer)
                self.assertEqual(courses_worth_shortening(*case), shorter)


if __name__ == "__main__":
    unittest.main()
