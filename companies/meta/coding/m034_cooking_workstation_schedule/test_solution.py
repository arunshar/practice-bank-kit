"""Tests for m034. The checker and the brute force below do not use the solution."""
import random
import unittest

from solution import (Assignment, SearchLimitError, Step, build_schedule, can_finish,
                      constrained_makespan, constrained_schedule, is_valid_schedule,
                      makespan_lower_bound, minimum_makespan)

ONE_EACH = {"A": 1, "B": 1}
TWO_DISHES = [[Step("A", 1), Step("B", 1, (0,))], [Step("A", 1), Step("B", 1, (2,))]]
FOUR_OF_A = [[Step("A", 5), Step("A", 5)], [Step("A", 5), Step("A", 5)]]
CYCLE = [[Step("A", 1, (1,)), Step("B", 1, (0,))]]
# The longest step can start at once, but the best plan lets station A wait for step 2.
WAITING_PAYS = [[Step("A", 10)], [Step("B", 1), Step("A", 1, (1,)), Step("B", 10, (2,))]]
FIVE_STEPS = [[Step("A", 3), Step("A", 3), Step("A", 2), Step("A", 2), Step("A", 2)]]
GAP_COSTS = [[Step("A", 1), Step("B", 1, (0,))], [Step("A", 2)], [Step("B", 2)]]


def problems(dishes, counts, rows, same_station=(), back_to_back=()):
    """List every broken rule. This is separate from is_valid_schedule on purpose."""
    steps = [s for dish in dishes for s in dish]
    found = []
    if [row[0] for row in rows] != list(range(len(steps))):
        return ["rows do not match the steps"]
    for i, (_, (kind, index), start, end) in enumerate(rows):
        if kind != steps[i].station_type or not 0 <= index < counts.get(kind, 0):
            found.append(f"step {i}: wrong workstation")
        if start < 0 or end - start != steps[i].duration:
            found.append(f"step {i}: wrong times")
        for before in steps[i].prerequisites:
            if rows[before][3] > start:
                found.append(f"step {i}: starts before {before} ends")
        for other in range(i):
            if rows[other][1] == (kind, index) and rows[other][2] < end and start < rows[other][3]:
                found.append(f"steps {other} and {i} overlap")
    for group in same_station:
        if len({rows[i][1] for i in group}) > 1:
            found.append(f"group {group} is split")
    for a, b in back_to_back:
        if rows[a][3] != rows[b][2]:
            found.append(f"pair {(a, b)} has a gap")
    return found


def brute_feasible(dishes, counts):
    """Complete any step that can run until nothing changes."""
    steps = [s for dish in dishes for s in dish]
    done = set()
    for _ in steps:
        for i, step in enumerate(steps):
            if counts.get(step.station_type, 0) > 0 and all(p in done for p in step.prerequisites):
                done.add(i)
    return len(done) == len(steps)


def brute_makespan(dishes, counts, same_station=(), back_to_back=()):
    """Try every start moment and workstation for each limit T = 0, 1, 2, ...

    The total work is a large enough last limit. If nothing runs at some moment, all later
    steps can move one unit earlier, and this breaks no rule.
    """
    steps = [s for dish in dishes for s in dish]
    placed = []

    def fits(i, station, start):
        end = start + steps[i].duration
        for j, (other_station, s, e) in enumerate(placed):
            if other_station == station and s < end and start < e:
                return False
            if j in steps[i].prerequisites and e > start:
                return False
            if i in steps[j].prerequisites and end > s:
                return False
            if any(i in g and j in g for g in same_station) and other_station != station:
                return False
            if (i, j) in back_to_back and end != s:
                return False
            if (j, i) in back_to_back and e != start:
                return False
        return i not in steps[i].prerequisites and (i, i) not in back_to_back

    def place(limit):
        i = len(placed)
        if i == len(steps):
            return True
        kind = steps[i].station_type
        for index in range(counts.get(kind, 0)):
            for start in range(limit - steps[i].duration + 1):
                if fits(i, (kind, index), start):
                    placed.append(((kind, index), start, start + steps[i].duration))
                    if place(limit):
                        return True
                    placed.pop()
        return False

    for limit in range(sum(s.duration for s in steps) + 1):
        placed.clear()
        if place(limit):
            return limit
    return -1


def random_case(rng, size, max_duration=3, cyclic=False):
    """Random steps with shuffled numbers, so prerequisites point both ways."""
    label = list(range(size))
    rng.shuffle(label)
    steps = [None] * size
    for i in range(size):
        before = [label[j] for j in range(size if cyclic else i) if j != i and rng.random() < 0.3]
        steps[label[i]] = Step(rng.choice("AB"), rng.randint(1, max_duration), tuple(before))
    cut = rng.randint(0, size)
    return [steps[:cut], steps[cut:]], {"A": rng.randint(1, 2), "B": rng.randint(1, 2)}


class SourceExamples(unittest.TestCase):
    def test_two_dishes_a_then_b(self):
        self.assertTrue(can_finish(TWO_DISHES, ONE_EACH))
        self.assertEqual(minimum_makespan(TWO_DISHES, ONE_EACH), 3)

    def test_four_independent_steps(self):
        self.assertTrue(can_finish(FOUR_OF_A, {"A": 1}))
        self.assertEqual(minimum_makespan(FOUR_OF_A, {"A": 1}), 20)

    def test_cycle(self):
        self.assertFalse(can_finish(CYCLE, ONE_EACH))
        self.assertEqual(minimum_makespan(CYCLE, ONE_EACH), -1)
        self.assertIsNone(build_schedule(CYCLE, ONE_EACH))
        self.assertEqual(makespan_lower_bound(CYCLE, ONE_EACH), -1)
        self.assertEqual(constrained_makespan(CYCLE, ONE_EACH), -1)


class Feasibility(unittest.TestCase):
    def test_missing_or_zero_station(self):
        self.assertFalse(can_finish([[Step("C", 1)]], ONE_EACH))
        self.assertFalse(can_finish([[Step("A", 1)]], {"A": 0}))
        self.assertEqual(minimum_makespan([[Step("A", 1)]], {"A": 0}), -1)
        self.assertIsNone(constrained_schedule([[Step("A", 1)]], {"A": 0}))

    def test_unused_type_may_have_zero_stations(self):
        self.assertTrue(can_finish([[Step("A", 1)]], {"A": 1, "B": 0}))

    def test_step_that_waits_for_itself(self):
        self.assertFalse(can_finish([[Step("A", 1, (0,))]], ONE_EACH))

    def test_prerequisite_in_a_later_dish(self):
        dishes = [[Step("A", 2, (1,))], [Step("B", 3)]]
        self.assertEqual(minimum_makespan(dishes, ONE_EACH), 5)

    def test_cycle_across_dishes_with_free_steps(self):
        dishes = [[Step("A", 1), Step("A", 1, (2,))], [Step("B", 1, (1,))]]
        self.assertFalse(can_finish(dishes, ONE_EACH))

    def test_random(self):
        rng = random.Random(1)
        seen = set()
        for _ in range(400):
            dishes, counts = random_case(rng, rng.randint(1, 6), cyclic=rng.random() < 0.5)
            counts["B"] = rng.randint(0, 2)
            want = brute_feasible(dishes, counts)
            seen.add(want)
            self.assertEqual(can_finish(dishes, counts), want)
            self.assertEqual(build_schedule(dishes, counts) is not None, want)
        self.assertEqual(seen, {True, False})


class EdgeCases(unittest.TestCase):
    def test_no_steps(self):
        for dishes in ([], [[]], [[], []]):
            self.assertTrue(can_finish(dishes, {}))
            self.assertEqual(minimum_makespan(dishes, {}), 0)
            self.assertEqual(build_schedule(dishes, {}), [])
            self.assertEqual(constrained_makespan(dishes, {}), 0)

    def test_repeated_prerequisite_counts_once(self):
        dishes = [[Step("A", 1), Step("B", 1, (0, 0))]]
        self.assertEqual(minimum_makespan(dishes, ONE_EACH), 2)
        self.assertEqual(constrained_makespan(dishes, ONE_EACH), 2)

    def test_station_is_free_at_the_end_moment(self):
        rows = build_schedule([[Step("A", 2), Step("A", 3)]], {"A": 1})
        self.assertEqual(sorted((r.start, r.end) for r in rows), [(0, 3), (3, 5)])

    def test_bad_input(self):
        bad = [
            ([[Step("A", 0)]], {"A": 1}),
            ([[Step("A", -1)]], {"A": 1}),
            ([[Step("A", 1.5)]], {"A": 1}),
            ([[Step("A", True)]], {"A": 1}),
            ([[Step("A", 1, (-1,))]], {"A": 1}),
            ([[Step("A", 1, (1,))]], {"A": 1}),
            ([[Step("A", 1)]], {"A": -1}),
            ([[Step("A", 1)]], {"A": 1, "B": -1}),
        ]
        for dishes, counts in bad:
            for call in (can_finish, minimum_makespan, build_schedule, constrained_makespan,
                         makespan_lower_bound):
                with self.subTest(dishes=dishes, call=call.__name__):
                    with self.assertRaises(ValueError):
                        call(dishes, counts)

    def test_bad_extra_constraints(self):
        for group in ([-1, 0], [0, 4]):
            with self.assertRaises(ValueError):
                constrained_makespan(TWO_DISHES, ONE_EACH, same_station=[group])
            with self.assertRaises(ValueError):
                constrained_makespan(TWO_DISHES, ONE_EACH, back_to_back=[tuple(group)])
        with self.assertRaises(ValueError):
            constrained_makespan(TWO_DISHES, ONE_EACH, back_to_back=[(0, 1, 2)])


class Makespan(unittest.TestCase):
    def test_waiting_can_be_better(self):
        self.assertEqual(minimum_makespan(WAITING_PAYS, ONE_EACH), 12)

    def test_longest_first_is_not_enough(self):
        self.assertEqual(minimum_makespan(FIVE_STEPS, {"A": 2}), 6)

    def test_more_stations_than_steps(self):
        self.assertEqual(minimum_makespan(FIVE_STEPS, {"A": 10 ** 9}), 3)

    def test_exact_schedule_matches_the_minimum(self):
        for dishes, counts, want in ((WAITING_PAYS, ONE_EACH, 12), (FIVE_STEPS, {"A": 2}, 6)):
            rows = build_schedule(dishes, counts, exact=True)
            self.assertEqual(problems(dishes, counts, rows), [])
            self.assertEqual(max(r.end for r in rows), want)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(250):
            dishes, counts = random_case(rng, rng.randint(1, 5))
            want = brute_makespan(dishes, counts)
            self.assertEqual(minimum_makespan(dishes, counts), want, (dishes, counts))
            self.assertLessEqual(makespan_lower_bound(dishes, counts), want)

    def test_two_exact_methods_agree(self):
        rng = random.Random(3)
        for _ in range(150):
            dishes, counts = random_case(rng, rng.randint(6, 8), max_duration=9)
            self.assertEqual(minimum_makespan(dishes, counts),
                             constrained_makespan(dishes, counts), (dishes, counts))

    def test_no_silent_guess(self):
        """With little effort allowed, a call proves the true minimum or raises the error."""
        many = WAITING_PAYS + [[Step("C", 1)] * 46]
        cases = [(FIVE_STEPS, {"A": 2}, 1, 6),
                 (WAITING_PAYS, ONE_EACH, 1, 12),
                 (many, {"A": 1, "B": 1, "C": 46}, 1000, 12)]
        for dishes, counts, effort, want in cases:
            for call in (minimum_makespan, constrained_makespan):
                with self.subTest(call=call.__name__, steps=sum(map(len, dishes))):
                    try:
                        value = call(dishes, counts, max_states=effort)
                    except SearchLimitError:
                        continue
                    self.assertEqual(value, want)


class Schedule(unittest.TestCase):
    def test_lower_bound_values(self):
        self.assertEqual(makespan_lower_bound(TWO_DISHES, ONE_EACH), 2)
        self.assertEqual(makespan_lower_bound(FIVE_STEPS, {"A": 2}), 6)
        self.assertEqual(makespan_lower_bound(FIVE_STEPS, {"A": 5}), 3)
        self.assertEqual(makespan_lower_bound([[Step("A", 2), Step("A", 1)]], {"A": 2}), 2)
        self.assertEqual(makespan_lower_bound([[Step("A", 2)] * 3], {"A": 2}), 3)
        self.assertEqual(makespan_lower_bound([[Step("A", 1)] * 3], {"A": 2}), 2)

    def test_random_schedules_are_valid_and_not_too_long(self):
        rng = random.Random(4)
        for _ in range(300):
            dishes, counts = random_case(rng, rng.randint(1, 8), max_duration=9)
            rows = build_schedule(dishes, counts)
            self.assertEqual(problems(dishes, counts, rows), [])
            self.assertTrue(is_valid_schedule(dishes, counts, rows))
            types = len({s.station_type for dish in dishes for s in dish})
            best = minimum_makespan(dishes, counts)
            finish = max(r.end for r in rows)
            self.assertLessEqual(best, finish)
            self.assertLessEqual(finish, (types + 1) * best)

    def test_full_size_input(self):
        rng = random.Random(5)
        steps = []
        for i in range(20_000):
            before = {rng.randrange(max(0, i - 300), i) for _ in range(2)} if i else set()
            steps.append(Step(rng.choice("ABCDE"), rng.randint(1, 10 ** 6), tuple(before)))
        counts = dict.fromkeys("ABCDE", 3)
        rows = build_schedule([steps], counts)
        self.assertTrue(is_valid_schedule([steps], counts, rows))
        self.assertGreaterEqual(max(r.end for r in rows), makespan_lower_bound([steps], counts))

    def test_long_chain(self):
        steps = [Step("AB"[i % 2], 1, (i - 1,) if i else ()) for i in range(20_000)]
        self.assertEqual(minimum_makespan([steps], ONE_EACH), 20_000)


class ExtraConstraints(unittest.TestCase):
    def test_same_station_costs_time(self):
        counts = {"A": 2}
        self.assertEqual(constrained_makespan(FIVE_STEPS, counts, same_station=[(0, 1)]), 6)
        rows = constrained_schedule(FIVE_STEPS, counts, same_station=[(0, 2)])
        self.assertEqual(problems(FIVE_STEPS, counts, rows, same_station=[(0, 2)]), [])
        self.assertEqual(max(r.end for r in rows), 7)

    def test_groups_that_share_a_step_are_joined(self):
        dishes = [[Step("A", 1), Step("A", 1), Step("A", 1)]]
        self.assertEqual(constrained_makespan(dishes, {"A": 3}, [(0, 1), (1, 2)]), 3)
        self.assertEqual(constrained_makespan(dishes, {"A": 3}, [(0, 1)]), 2)

    def test_group_with_two_types_is_infeasible(self):
        self.assertEqual(constrained_makespan(TWO_DISHES, ONE_EACH, same_station=[(0, 1)]), -1)

    def test_empty_and_single_groups_change_nothing(self):
        self.assertEqual(constrained_makespan(TWO_DISHES, ONE_EACH, same_station=[(), (0,)]), 3)

    def test_back_to_back_costs_time(self):
        self.assertEqual(minimum_makespan(GAP_COSTS, ONE_EACH), 3)
        rows = constrained_schedule(GAP_COSTS, ONE_EACH, back_to_back=[(0, 1)])
        self.assertEqual(problems(GAP_COSTS, ONE_EACH, rows, back_to_back=[(0, 1)]), [])
        self.assertEqual(max(r.end for r in rows), 4)

    def test_back_to_back_can_be_infeasible(self):
        dishes = [[Step("B", 1), Step("A", 1), Step("A", 1)]]
        pairs = [(0, 1), (0, 2)]
        self.assertEqual(constrained_makespan(dishes, ONE_EACH, back_to_back=pairs), -1)
        self.assertEqual(constrained_makespan(dishes, {"A": 2, "B": 1}, back_to_back=pairs), 2)
        self.assertEqual(constrained_makespan(dishes, ONE_EACH, back_to_back=[(0, 0)]), -1)
        self.assertEqual(constrained_makespan(dishes, ONE_EACH, back_to_back=[(0, 1), (1, 0)]), -1)

    def test_random_against_brute_force(self):
        rng = random.Random(6)
        infeasible = 0
        for _ in range(250):
            size = rng.randint(2, 4)
            dishes, counts = random_case(rng, size)
            groups = [tuple(rng.sample(range(size), 2)) for _ in range(rng.randint(0, 1))]
            pairs = [tuple(rng.sample(range(size), 2)) for _ in range(rng.randint(0, 2))]
            want = brute_makespan(dishes, counts, groups, pairs)
            rows = constrained_schedule(dishes, counts, groups, pairs)
            infeasible += want == -1
            self.assertEqual(constrained_makespan(dishes, counts, groups, pairs), want,
                             (dishes, counts, groups, pairs))
            if rows is not None:
                self.assertEqual(problems(dishes, counts, rows, groups, pairs), [])
                self.assertTrue(is_valid_schedule(dishes, counts, rows, groups, pairs))
        self.assertGreater(infeasible, 10)


class Checker(unittest.TestCase):
    GOOD = [Assignment(0, ("A", 0), 0, 1), Assignment(1, ("B", 0), 1, 2),
            Assignment(2, ("A", 0), 1, 2), Assignment(3, ("B", 0), 2, 3)]

    def check(self, rows, **extra):
        return is_valid_schedule(TWO_DISHES, ONE_EACH, rows, **extra)

    def swap(self, i, **fields):
        return [row._replace(**fields) if k == i else row for k, row in enumerate(self.GOOD)]

    def test_accepts_a_good_schedule_in_any_row_order(self):
        self.assertTrue(self.check(self.GOOD))
        self.assertTrue(self.check(self.GOOD[::-1]))
        self.assertTrue(self.check(self.GOOD, back_to_back=[(0, 1), (2, 3)]))

    def test_rejects_each_broken_rule(self):
        broken = {
            "missing row": self.GOOD[:3],
            "row twice": self.GOOD + self.GOOD[:1],
            "wrong type": self.swap(0, workstation=("B", 0)),
            "station index too large": self.swap(0, workstation=("A", 1)),
            "negative station index": self.swap(0, workstation=("A", -1)),
            "negative start": self.swap(0, start=-1, end=0),
            "wrong length": self.swap(3, end=4),
            "starts too early": self.swap(3, start=0, end=1),
            "overlap": self.swap(2, start=0, end=1),
        }
        for name, rows in broken.items():
            with self.subTest(name):
                self.assertFalse(self.check(rows))

    def test_rejects_broken_extra_rules(self):
        late = self.swap(3, start=3, end=4)
        self.assertTrue(self.check(late))
        self.assertFalse(self.check(late, back_to_back=[(2, 3)]))
        self.assertFalse(self.check(self.GOOD, same_station=[(0, 1)]))


class Adversarial(unittest.TestCase):
    def test_fast_schedule_never_idles_while_a_step_waits(self):
        """At the moment a step becomes ready, it starts or all its stations stay busy."""
        rng = random.Random(7)
        for _ in range(300):
            dishes, counts = random_case(rng, rng.randint(1, 9), max_duration=6)
            steps = [s for dish in dishes for s in dish]
            rows = build_schedule(dishes, counts)
            for step, row in zip(steps, rows):
                ready = max((rows[p].end for p in step.prerequisites), default=0)
                for now in range(ready, row.start):
                    busy = sum(other.workstation[0] == step.station_type
                               and other.start <= now < other.end for other in rows)
                    self.assertEqual(busy, counts[step.station_type], (dishes, counts))

    def test_checker_rejects_values_that_are_not_integers(self):
        two = [[Step("A", 1), Step("A", 1)]]
        good = [Assignment(0, ("A", 0), 0, 1), Assignment(1, ("A", 0), 1, 2)]
        self.assertTrue(is_valid_schedule(two, {"A": 1}, good))
        for bad in (Assignment(1, ("A", 0.5), 0, 1), Assignment(1, ("A", 0), 1.5, 2.5),
                    Assignment(True, ("A", 0), 1, 2), Assignment(1, ("A", False), 1, 2)):
            with self.subTest(bad=bad):
                self.assertFalse(is_valid_schedule(two, {"A": 1}, [good[0], bad]))

    def test_fast_schedule_can_miss_the_minimum(self):
        # Step 0 is the only step that station A can take at 0, so every schedule that
        # never idles ends at 21. The minimum is 12.
        self.assertEqual(max(r.end for r in build_schedule(WAITING_PAYS, ONE_EACH)), 21)

    def test_back_to_back_against_the_prerequisite_order(self):
        dishes = [[Step("A", 2), Step("B", 3, (0,))]]
        self.assertEqual(constrained_makespan(dishes, ONE_EACH, back_to_back=[(1, 0)]), -1)
        self.assertEqual(constrained_makespan(dishes, ONE_EACH, back_to_back=[(0, 1)]), 5)


if __name__ == "__main__":
    unittest.main()
