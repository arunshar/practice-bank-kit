"""Tests for m022: schedule dish steps across three chefs."""
import random
import time
import unittest

from solution import (
    baseline_schedule,
    best_reordering,
    finish_time,
    finish_time_floor,
    improved_schedule,
    is_valid_schedule,
    optimal_schedule,
    simulate_plan,
)

CHEFS = [
    {"chop": 2, "fry": 6, "plate": 3},
    {"chop": 5, "fry": 4, "plate": 4},
    {"chop": 6, "fry": 7, "plate": 1},
]
ORDER_A = [["fry", "chop"], ["chop", "fry"], ["chop", "plate"]]
ORDER_B = [["fry", "chop", "plate"], ["chop", "plate"], ["chop", "fry"]]

# (dishes, baseline finish time, best finish time)
EXAMPLES = [
    (ORDER_A, 12, 8),
    (ORDER_B, 14, 8),
    ([["fry"], ["fry"], ["fry"], ["fry"]], 16, 8),
    ([["chop"], ["chop"], ["chop"], ["chop"]], 8, 6),
    ([["fry", "chop", "plate"]], 7, 7),
    ([], 0, 0),
]

# Orders where a good but inexact method tends to miss the best finish time.
# "bc ca" means two dishes with steps b, c and c, a. Each chef lists the minutes
# for stations a, b and c. A separate exhaustive search confirmed the last number.
HARD = [
    ("bc ca c", [(1, 9, 8), (5, 2, 4), (1, 4, 8)], 8),
    ("ca cb aac", [(9, 5, 3), (7, 3, 4), (5, 8, 5)], 13),
    ("acb cb", [(3, 4, 6), (4, 6, 9), (2, 2, 2)], 7),
    ("ca aa c", [(3, 1, 3), (2, 7, 3), (7, 5, 8)], 6),
    ("ccb cbb c", [(9, 8, 5), (6, 3, 2), (5, 9, 9)], 12),
    ("ac b c aac", [(9, 9, 8), (7, 5, 3), (1, 4, 4)], 8),
    ("bcb abc c", [(7, 9, 5), (3, 8, 3), (3, 6, 8)], 15),
    ("bab c c", [(5, 1, 7), (2, 8, 7), (7, 9, 5)], 7),
    ("aaa aca c", [(2, 2, 2), (9, 5, 5), (7, 3, 7)], 10),
    ("cb bb cbc", [(1, 5, 9), (4, 7, 2), (4, 5, 4)], 11),
    ("aaa b cba", [(8, 7, 8), (4, 4, 5), (3, 4, 5)], 12),
    ("cb ab b ab", [(5, 2, 6), (5, 7, 5), (7, 6, 5)], 11),
    ("bcb aaa ac", [(4, 2, 7), (9, 1, 5), (2, 8, 5)], 9),
    ("aca c c", [(2, 2, 9), (8, 2, 7), (2, 3, 4)], 9),
]

BUILDERS = [
    ("baseline_schedule", baseline_schedule),
    ("improved_schedule", improved_schedule),
    ("optimal_schedule", optimal_schedule),
]


def brute_finish(dishes, chefs):
    """Try every order of the steps with every chef, and keep the best finish."""
    best = [None]

    def place(progress, free, ready):
        if all(s == len(dish) for s, dish in zip(progress, dishes)):
            finish = max(free)
            if best[0] is None or finish < best[0]:
                best[0] = finish
            return
        for d, dish in enumerate(dishes):
            s = progress[d]
            if s == len(dish):
                continue
            for c, chef in enumerate(chefs):
                if dish[s] in chef:
                    end = max(free[c], ready[d]) + chef[dish[s]]
                    place(
                        progress[:d] + [s + 1] + progress[d + 1:],
                        free[:c] + [end] + free[c + 1:],
                        ready[:d] + [end] + ready[d + 1:],
                    )

    place([0] * len(dishes), [0] * len(chefs), [0] * len(dishes))
    return best[0]


def check_rules(case, dishes, chefs, schedule):
    """Check a schedule with simple code that does not use the solution."""
    wanted = [(d, s) for d, dish in enumerate(dishes) for s in range(len(dish))]
    case.assertEqual(sorted(item[:2] for item in schedule), wanted)
    case.assertEqual(schedule, sorted(schedule, key=lambda x: (x[3], x[2])))
    for d, s, c, start, finish in schedule:
        case.assertIn(c, range(len(chefs)))
        case.assertGreaterEqual(start, 0)
        case.assertEqual(finish - start, chefs[c][dishes[d][s]])
    for a in schedule:
        for b in schedule:
            if a[2] == b[2] and a[:2] != b[:2]:
                case.assertTrue(a[4] <= b[3] or b[4] <= a[3], "a chef is double booked")
            if a[0] == b[0] and a[1] < b[1]:
                case.assertLessEqual(a[4], b[3], "a dish is out of order")


def random_case(rng, max_steps=5, chef_count=3, missing=0.2):
    stations = ["a", "b", "c"]
    chefs = [
        {s: rng.randint(1, 9) for s in stations if rng.random() >= missing}
        for _ in range(chef_count)
    ]
    for s in stations:  # every station needs at least one chef
        if not any(s in chef for chef in chefs):
            rng.choice(chefs)[s] = rng.randint(1, 9)
    dishes = [[] for _ in range(rng.randint(1, 3))]
    for _ in range(rng.randint(0, max_steps)):
        rng.choice(dishes).append(rng.choice(stations))
    return dishes, chefs


class TestExamples(unittest.TestCase):
    def test_baseline_and_best(self):
        for dishes, baseline, best in EXAMPLES:
            with self.subTest(dishes=dishes):
                first = baseline_schedule(dishes, CHEFS)
                exact = optimal_schedule(dishes, CHEFS)
                check_rules(self, dishes, CHEFS, first)
                check_rules(self, dishes, CHEFS, exact)
                self.assertEqual(finish_time(first), baseline)
                self.assertEqual(finish_time(exact), best)

    def test_improved_beats_baseline_on_the_examples(self):
        for dishes, baseline, best in EXAMPLES[:4]:
            with self.subTest(dishes=dishes):
                got = improved_schedule(dishes, CHEFS)
                check_rules(self, dishes, CHEFS, got)
                self.assertLess(finish_time(got), baseline)
                self.assertGreaterEqual(finish_time(got), best)

    def test_baseline_schedule_exactly(self):
        self.assertEqual(
            baseline_schedule(ORDER_A, CHEFS),
            [
                (0, 0, 1, 0, 4),
                (0, 1, 0, 4, 6),
                (1, 0, 0, 6, 8),
                (2, 0, 0, 8, 10),
                (1, 1, 1, 8, 12),
                (2, 1, 2, 10, 11),
            ],
        )


class TestRules(unittest.TestCase):
    def test_baseline_tie_goes_to_the_lowest_chef(self):
        chefs = [{"x": 9}, {"x": 3}, {"x": 3}]
        self.assertEqual(
            baseline_schedule([["x"], ["x"]], chefs), [(0, 0, 1, 0, 3), (1, 0, 1, 3, 6)]
        )

    def test_dishes_without_steps(self):
        for name, build in BUILDERS:
            with self.subTest(name):
                self.assertEqual(build([], CHEFS), [])
                self.assertEqual(build([[], []], CHEFS), [])
                got = build([[], ["fry"], []], CHEFS)
                self.assertEqual(got, [(1, 0, 1, 0, 4)])

    def test_finish_time(self):
        self.assertEqual(finish_time([]), 0)
        self.assertEqual(finish_time([(0, 0, 1, 0, 9), (1, 0, 0, 3, 5)]), 9)

    def test_one_dish_is_already_best_with_the_baseline(self):
        dishes = [["chop", "fry", "plate", "chop"]]
        for name, build in BUILDERS:
            with self.subTest(name):
                self.assertEqual(finish_time(build(dishes, CHEFS)), 9)

    def test_best_may_need_a_slower_chef(self):
        # The fastest chef alone needs 6, and sharing the work needs 4.
        chefs = [{"x": 3}, {"x": 4}, {"y": 1}]
        self.assertEqual(finish_time(optimal_schedule([["x"], ["x"]], chefs)), 4)

    def test_inputs_stay_unchanged(self):
        dishes = [list(dish) for dish in ORDER_A]
        chefs = [dict(chef) for chef in CHEFS]
        for _, build in BUILDERS:
            build(dishes, chefs)
        self.assertEqual(dishes, ORDER_A)
        self.assertEqual(chefs, CHEFS)

    def test_other_numbers_of_chefs(self):
        dishes = [["x", "x"], ["x"], ["x"]]
        for count, best in [(1, 8), (2, 4), (4, 4)]:
            with self.subTest(count):
                got = optimal_schedule(dishes, [{"x": 2}] * count)
                self.assertEqual(finish_time(got), best)

    def test_chef_who_cannot_work_at_a_station(self):
        chefs = [{"x": 1}, {"y": 5}, {"x": 9, "y": 6}]
        for name, build in BUILDERS:
            with self.subTest(name):
                check_rules(self, [["y", "x"], ["y"]], chefs, build([["y", "x"], ["y"]], chefs))


class TestFloor(unittest.TestCase):
    def test_values(self):
        self.assertEqual(finish_time_floor([], CHEFS), 0)
        self.assertEqual(finish_time_floor([["fry", "chop", "plate"]], CHEFS), 7)
        self.assertEqual(finish_time_floor(ORDER_A, CHEFS), 6)
        # The total is 8 over 3 chefs, so the division rounds up to 3.
        self.assertEqual(finish_time_floor([["chop"]] * 4, CHEFS), 3)


class TestChecker(unittest.TestCase):
    # Two dishes: ["chop", "fry"] and ["chop"].
    DISHES = [["chop", "fry"], ["chop"]]
    GOOD = [(0, 0, 0, 0, 2), (1, 0, 0, 2, 4), (0, 1, 1, 2, 6)]

    def verdict(self, schedule):
        return is_valid_schedule(self.DISHES, CHEFS, schedule)

    def test_good_schedule_in_any_order(self):
        # Work that touches at time 2 is allowed for the chef and for the dish.
        self.assertIs(self.verdict(self.GOOD), True)
        self.assertIs(self.verdict(self.GOOD[::-1]), True)
        self.assertIs(is_valid_schedule([], CHEFS, []), True)

    def test_idle_time_is_allowed(self):
        self.assertTrue(self.verdict(self.GOOD[:2] + [(0, 1, 1, 50, 54)]))

    def test_broken_schedules(self):
        a, b, c = self.GOOD
        broken = {
            "missing step": [a, b],
            "step cooked twice": [a, b, c, c],
            "chef double booked": [a, (1, 0, 0, 1, 3), c],
            "dish out of order": [a, b, (0, 1, 1, 1, 5)],
            "wrong duration": [a, b, (0, 1, 1, 2, 5)],
            "negative start": [(0, 0, 0, -1, 1), b, c],
            "negative dish": [a, (-1, 0, 0, 2, 4), c],
            "negative step": [a, b, (0, -1, 1, 2, 6)],
            "negative chef": [a, b, (0, 1, -2, 2, 6)],
            "dish too large": [a, (2, 0, 0, 2, 4), c],
            "step too large": [a, b, (0, 2, 1, 2, 6)],
            "chef too large": [a, b, (0, 1, 3, 2, 6)],
            "wrong length": [a, b, (0, 1, 1, 2)],
            "not an integer": [a, b, (0, 1, 1, 2.0, 6.0)],
            "boolean label": [a, (True, 0, 0, 2, 4), c],
        }
        for name, schedule in broken.items():
            with self.subTest(name):
                self.assertIs(self.verdict(schedule), False)

    def test_chef_cannot_work_there(self):
        chefs = [{"x": 2}, {"y": 2}]
        self.assertIs(is_valid_schedule([["x"]], chefs, [(0, 0, 1, 0, 2)]), False)


class TestBadInput(unittest.TestCase):
    def test_value_errors(self):
        bad = {
            "no chefs": ([["chop"]], []),
            "unknown station": ([["bake"]], CHEFS),
            "zero minutes": ([["x"]], [{"x": 0}]),
            "negative minutes": ([["x"]], [{"x": -2}]),
            "fractional minutes": ([["x"]], [{"x": 1.5}]),
            "boolean minutes": ([["x"]], [{"x": True}]),
            "bad time that no dish needs": ([["x"]], [{"x": 1, "y": 0}]),
            "dish given as text": (["xy"], [{"x": 1, "y": 1}]),
        }
        calls = BUILDERS + [
            ("finish_time_floor", finish_time_floor),
            ("is_valid_schedule", lambda dishes, chefs: is_valid_schedule(dishes, chefs, [])),
        ]
        for reason, (dishes, chefs) in bad.items():
            for name, call in calls:
                with self.subTest(reason=reason, name=name):
                    with self.assertRaises(ValueError):
                        call(dishes, chefs)

    def test_bad_rounds(self):
        for rounds in (-1, 2.5, True):
            with self.subTest(rounds), self.assertRaises(ValueError):
                improved_schedule(ORDER_A, CHEFS, rounds=rounds)


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(22)
        for trial in range(250):
            dishes, chefs = random_case(rng, chef_count=rng.choice([2, 3, 3, 3]))
            with self.subTest(trial=trial, dishes=dishes, chefs=chefs):
                best = brute_finish(dishes, chefs)
                baseline = baseline_schedule(dishes, chefs)
                improved = improved_schedule(dishes, chefs, rounds=20)
                exact = optimal_schedule(dishes, chefs)
                for schedule in (baseline, improved, exact):
                    check_rules(self, dishes, chefs, schedule)
                    self.assertTrue(is_valid_schedule(dishes, chefs, schedule))
                self.assertEqual(finish_time(exact), best)
                self.assertLessEqual(best, finish_time(improved))
                self.assertLessEqual(finish_time(improved), finish_time(baseline))
                self.assertLessEqual(finish_time_floor(dishes, chefs), best)
                self.assertLessEqual(finish_time(baseline), len(chefs) * best)

    def test_hard_orders(self):
        for text, table, best in HARD:
            dishes = [list(word) for word in text.split()]
            chefs = [dict(zip("abc", row)) for row in table]
            with self.subTest(text):
                exact = optimal_schedule(dishes, chefs)
                check_rules(self, dishes, chefs, exact)
                self.assertEqual(finish_time(exact), best)

    def test_dishes_with_one_step_against_all_assignments(self):
        # Start times do not matter here, so only the load of each chef counts.
        rng = random.Random(31)
        for trial in range(25):
            chefs = [{s: rng.randint(5, 30) for s in "abcdefg"} for _ in range(3)]
            dishes = [[s] for s in "abcdefg"]
            loads = {(0, 0, 0)}
            for (s,) in dishes:
                loads = {
                    load[:c] + (load[c] + chefs[c][s],) + load[c + 1:]
                    for load in loads
                    for c in range(3)
                }
            with self.subTest(trial=trial, chefs=chefs):
                got = optimal_schedule(dishes, chefs)
                self.assertEqual(finish_time(got), min(max(load) for load in loads))

    def test_improved_never_loses_to_the_baseline(self):
        rng = random.Random(12)
        for trial in range(1500):
            dishes, chefs = random_case(rng, max_steps=8)
            with self.subTest(trial=trial, dishes=dishes, chefs=chefs):
                got = improved_schedule(dishes, chefs, rounds=0)
                self.assertTrue(is_valid_schedule(dishes, chefs, got))
                self.assertLessEqual(
                    finish_time(got), finish_time(baseline_schedule(dishes, chefs))
                )

    def test_checker_agrees_with_simple_rules_on_damaged_schedules(self):
        rng = random.Random(7)
        seen = {True: 0, False: 0}
        for _ in range(400):
            dishes, chefs = random_case(rng)
            schedule = baseline_schedule(dishes, chefs)
            if not schedule:
                continue
            i = rng.randrange(len(schedule))
            d, s, c, start, finish = schedule[i]
            shift = rng.randint(-3, 3)
            schedule[i] = (d, s, c, start + shift, finish + shift)
            schedule.sort(key=lambda x: (x[3], x[2]))
            try:
                check_rules(self, dishes, chefs, schedule)
                expected = True
            except self.failureException:
                expected = False
            seen[expected] += 1
            self.assertIs(is_valid_schedule(dishes, chefs, schedule), expected)
        self.assertGreater(min(seen.values()), 20)


class TestOddOrders(unittest.TestCase):
    def test_identical_dishes_and_a_chef_without_skills(self):
        # Two chefs can share the work, and the third one can do nothing.
        chefs = [{"x": 3, "y": 3}, {}, {"x": 3, "y": 3}]
        dishes = [["x", "y"], ["x", "y"], ["x", "y"]]
        for name, build in BUILDERS:
            with self.subTest(name):
                check_rules(self, dishes, chefs, build(dishes, chefs))
        self.assertEqual(finish_time(optimal_schedule(dishes, chefs)), 9)

    def test_station_names_are_exact_labels(self):
        # An empty name and digits from another script are ordinary labels.
        chefs = [{"": 2, "1": 5, "\u0661": 1}]
        dishes = [["", "1"], ["\u0661"]]
        self.assertEqual(finish_time(optimal_schedule(dishes, chefs)), 8)
        with self.assertRaises(ValueError):
            baseline_schedule([["1"]], [{"\u0661": 1}])

    def test_very_large_times(self):
        big = 10**18
        chefs = [{"x": big}, {"x": big + 1}]
        self.assertEqual(finish_time(optimal_schedule([["x"], ["x"]], chefs)), big + 1)
        self.assertEqual(finish_time_floor([["x"], ["x"], ["x"]], chefs), 3 * big // 2)

    def test_checker_rejects_a_step_for_a_dish_without_steps(self):
        self.assertIs(is_valid_schedule([[]], CHEFS, [(0, 0, 0, 0, 2)]), False)


class TestBoundaries(unittest.TestCase):
    def test_checker_rejects_an_overlap_of_one_second(self):
        chefs = [{"x": 5}, {"x": 5}]
        same_chef = [(0, 0, 0, 0, 5), (1, 0, 0, 4, 9)]
        self.assertIs(is_valid_schedule([["x"], ["x"]], chefs, same_chef), False)
        same_dish = [(0, 0, 0, 0, 5), (0, 1, 1, 4, 9)]
        self.assertIs(is_valid_schedule([["x", "x"]], chefs, same_dish), False)

    def test_checker_rejects_a_short_step_inside_a_long_one(self):
        chefs = [{"long": 10, "short": 1}]
        schedule = [(0, 0, 0, 0, 10), (1, 0, 0, 3, 4), (2, 0, 0, 10, 11)]
        dishes = [["long"], ["short"], ["short"]]
        self.assertIs(is_valid_schedule(dishes, chefs, schedule), False)

    def test_one_chef_takes_the_sum_of_all_steps(self):
        dishes = [["a", "b"], [], ["b", "b", "a"]]
        chefs = [{"a": 3, "b": 7}]
        for name, build in BUILDERS + [("best_reordering", best_reordering)]:
            with self.subTest(name):
                got = build(dishes, chefs)
                check_rules(self, dishes, chefs, got)
                self.assertEqual(finish_time(got), 27)
        self.assertEqual(finish_time_floor(dishes, chefs), 27)


class TestLarger(unittest.TestCase):
    def test_same_arguments_give_the_same_schedule(self):
        dishes, chefs = random_case(random.Random(3), max_steps=30)
        self.assertEqual(
            improved_schedule(dishes, chefs, seed=5), improved_schedule(dishes, chefs, seed=5)
        )

    def test_large_order(self):
        rng = random.Random(4)
        chefs = [{s: rng.randint(1, 20) for s in "abcde"} for _ in range(3)]
        dishes = [[rng.choice("abcde") for _ in range(8)] for _ in range(100)]
        begin = time.perf_counter()
        got = improved_schedule(dishes, chefs, rounds=200)
        self.assertLess(time.perf_counter() - begin, 5)
        self.assertTrue(is_valid_schedule(dishes, chefs, got))
        self.assertLess(finish_time(got), finish_time(baseline_schedule(dishes, chefs)))

    def test_one_long_dish(self):
        dishes = [["chop"] * 3000]
        self.assertEqual(finish_time(optimal_schedule(dishes, CHEFS)), 6000)


def baseline_chefs(dishes, chefs):
    """Map each (dish, step) to its fastest chef, with ties to the lowest number."""
    owner = {}
    for d, dish in enumerate(dishes):
        for s, station in enumerate(dish):
            times = [chef.get(station) for chef in chefs]
            owner[d, s] = times.index(min(t for t in times if t is not None))
    return owner


def only_own_stations(chefs):
    """Keep a chef's station only if no other chef is faster there, and no chef
    with a lower number is equally fast."""
    return [
        {
            s: t
            for s, t in chef.items()
            if not any(
                s in other and (other[s], j) < (t, i) for j, other in enumerate(chefs)
            )
        }
        for i, chef in enumerate(chefs)
    ]


class TestThirtySeconds(unittest.TestCase):
    # Our own three-dish order, with times in seconds. The source data is unknown.
    CHEFS = [
        {"chop": 10, "fry": 30, "plate": 15},
        {"chop": 25, "fry": 20, "plate": 20},
        {"chop": 30, "fry": 35, "plate": 5},
    ]

    def test_reordering_saves_thirty_seconds(self):
        first = baseline_schedule(ORDER_B, self.CHEFS)
        better = best_reordering(ORDER_B, self.CHEFS)
        self.assertEqual(finish_time(first), 70)
        self.assertEqual(finish_time(better), 40)
        check_rules(self, ORDER_B, self.CHEFS, better)


class TestSimulatePlan(unittest.TestCase):
    def test_example_plan(self):
        plan = [(0, 1), (1, 0), (2, 0), (0, 0), (1, 1), (2, 2)]
        self.assertEqual(
            simulate_plan(ORDER_A, CHEFS, plan),
            [
                (1, 0, 0, 0, 2),
                (0, 0, 1, 0, 4),
                (2, 0, 0, 2, 4),
                (0, 1, 0, 4, 6),
                (1, 1, 1, 4, 8),
                (2, 1, 2, 4, 5),
            ],
        )

    def test_the_order_of_the_plan_matters(self):
        chefs = [{"x": 2, "y": 2}, {"x": 9, "y": 9}, {"y": 3}]
        dishes = [["x"], ["y", "x"]]
        first = simulate_plan(dishes, chefs, [(0, 0), (1, 2), (1, 0)])
        second = simulate_plan(dishes, chefs, [(1, 2), (1, 0), (0, 0)])
        self.assertEqual(finish_time(first), 5)
        self.assertEqual(finish_time(second), 7)

    def test_empty_order(self):
        self.assertEqual(simulate_plan([], CHEFS, []), [])
        self.assertEqual(simulate_plan([[]], CHEFS, []), [])

    def test_bad_plans(self):
        dishes = [["x", "y"], ["x"]]
        chefs = [{"x": 1, "y": 1}, {"x": 1}]
        good = [(0, 0), (0, 0), (1, 1)]
        self.assertEqual(len(simulate_plan(dishes, chefs, good)), 3)
        bad = {
            "negative dish": [(0, 0), (0, 0), (-1, 1)],
            "negative chef": [(0, 0), (0, -2), (1, 1)],
            "dish too large": [(0, 0), (0, 0), (2, 1)],
            "chef too large": [(0, 0), (0, 0), (1, 2)],
            "chef lacks the station": [(0, 0), (0, 1), (1, 1)],
            "step missing": good[:2],
            "one entry too many": good + [(1, 1)],
            "boolean": [(0, 0), (0, 0), (True, 1)],
            "wrong length": [(0, 0), (0, 0), (1, 1, 0)],
        }
        for name, plan in bad.items():
            with self.subTest(name), self.assertRaises(ValueError):
                simulate_plan(dishes, chefs, plan)
        with self.assertRaises(ValueError):
            simulate_plan([["x"]], [], [(0, 0)])

    def test_random_plans_start_every_step_as_early_as_possible(self):
        rng = random.Random(91)
        for trial in range(200):
            dishes, chefs = random_case(rng, max_steps=8)
            entries = [d for d, dish in enumerate(dishes) for _ in dish]
            rng.shuffle(entries)
            done = [0] * len(dishes)
            plan, expected = [], []
            free, ready = [0] * len(chefs), [0] * len(dishes)
            for d in entries:
                station = dishes[d][done[d]]
                c = rng.choice([c for c, chef in enumerate(chefs) if station in chef])
                start = max(free[c], ready[d])
                free[c] = ready[d] = start + chefs[c][station]
                plan.append((d, c))
                expected.append((d, done[d], c, start, ready[d]))
                done[d] += 1
            with self.subTest(trial=trial):
                got = simulate_plan(dishes, chefs, plan)
                check_rules(self, dishes, chefs, got)
                self.assertEqual(sorted(got), sorted(expected))


class TestBestReordering(unittest.TestCase):
    def test_examples(self):
        for dishes, finish in [(ORDER_A, 8), (ORDER_B, 8), ([["fry"]] * 4, 16),
                               ([["chop"]] * 4, 8), ([["fry", "chop", "plate"]], 7),
                               ([], 0)]:
            with self.subTest(dishes=dishes):
                got = best_reordering(dishes, CHEFS)
                check_rules(self, dishes, CHEFS, got)
                self.assertEqual(finish_time(got), finish)

    def test_tie_keeps_the_lowest_chef(self):
        chefs = [{"x": 9}, {"x": 3}, {"x": 3}]
        got = best_reordering([["x"], ["x"]], chefs)
        check_rules(self, [["x"], ["x"]], chefs, got)
        # Either dish may go first, but both stay with chef 1.
        self.assertEqual([item[2] for item in got], [1, 1])
        self.assertEqual(finish_time(got), 6)

    def test_bad_input(self):
        for dishes, chefs in [([["bake"]], CHEFS), ([["chop"]], []), ([["x"]], [{"x": 0}])]:
            with self.subTest(dishes=dishes), self.assertRaises(ValueError):
                best_reordering(dishes, chefs)

    def test_against_brute_force(self):
        rng = random.Random(58)
        for trial in range(200):
            dishes, chefs = random_case(rng, max_steps=6)
            owner = baseline_chefs(dishes, chefs)
            with self.subTest(trial=trial, dishes=dishes, chefs=chefs):
                got = best_reordering(dishes, chefs)
                check_rules(self, dishes, chefs, got)
                self.assertEqual({(d, s): c for d, s, c, _, _ in got}, owner)
                self.assertEqual(
                    finish_time(got), brute_finish(dishes, only_own_stations(chefs))
                )


if __name__ == "__main__":
    unittest.main()
