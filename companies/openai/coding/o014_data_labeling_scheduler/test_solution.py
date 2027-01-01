import random
import time
import unittest
from collections import Counter
from itertools import combinations, product

from solution import (
    DailyScheduler,
    assign_annotators,
    assign_models,
    build_balanced_schedule,
    build_basic_schedule,
    build_pairwise_schedule,
    build_schedule,
    job_at,
    schedule_every_answer,
    schedule_with_overlap,
)


def gap(values, universe):
    """Largest count minus smallest count over the whole universe."""
    counts = Counter(values)
    sizes = [counts[x] for x in universe]
    return max(sizes) - min(sizes) if sizes else 0


def models_are_fair(jobs, m):
    if any(model not in range(m) for _, model, _ in jobs):
        return False
    if gap([model for _, model, _ in jobs], range(m)) > 1:
        return False
    for position in (0, 2):  # by task, then by human
        for key in {job[position] for job in jobs}:
            if gap([j[1] for j in jobs if j[position] == key], range(m)) > 1:
                return False
    return True


def brute_force_fair(pairs, m):
    """Every fair way to add a model to each pair, by trying all of them."""
    found = set()
    for models in product(range(m), repeat=len(pairs)):
        jobs = tuple((t, x, h) for (t, h), x in zip(pairs, models))
        if models_are_fair(jobs, m):
            found.add(jobs)
    return found


def full_pairs(t, h):
    return [(task, human) for task in range(t) for human in range(h)]


BAD_SIZES = [(-1, 2, 2), (2, 0, 2), (2, 2, 0), (2, -1, 2), (2, 2, -3),
             (2.0, 2, 2), (2, "2", 2), (2, 2, None), (True, 2, 2), (2, True, 2)]


class Tally:
    """Counts of labeled rows, updated job by job, with the largest gap in a row."""

    def __init__(self, rows, columns):
        self.counts = [[0] * columns for _ in range(rows)]

    def add(self, row, column):
        self.counts[row][column] += 1
        return max(self.counts[row]) - min(self.counts[row])

    def table_gap(self):
        cells = [c for row in self.counts for c in row]
        return max(cells) - min(cells)


def part_two_problem(jobs, t, m, h, k):
    """The first broken rule of Part 2, or None when the schedule is valid."""
    by_model, by_human = Tally(t, m), Tally(t, h)
    load = [0] * h
    for n, (task, model, human) in enumerate(jobs):
        if task not in range(t) or model not in range(m) or human not in range(h):
            return f"job {n} has a number out of range"
        if by_human.counts[task][human]:
            return f"job {n} repeats a (task, human) pair"
        load[human] += 1
        if by_human.add(task, human) > 1:
            return f"humans of task {task} are out of balance after job {n}"
        if by_model.add(task, model) > 1:
            return f"models of task {task} are out of balance after job {n}"
    if min(load) < k:
        return "a human has too few tasks"
    if len(jobs) != h * k:
        return "the schedule has the wrong length"
    return None


class PartCheckerTests(unittest.TestCase):
    """The Part 2 checker must accept the source example and reject bad lists."""

    SOURCE = [(0, 0, 0), (1, 0, 1), (2, 0, 2), (0, 1, 3),
              (1, 1, 0), (2, 1, 1), (0, 0, 2), (1, 0, 3)]

    def test_source_example(self):
        self.assertIsNone(part_two_problem(self.SOURCE, 3, 2, 4, 2))

    def test_bad_lists(self):
        swapped = list(self.SOURCE)
        swapped[3] = (0, 0, 3)  # task 0 would use model 0 twice before model 1
        for jobs, word in [(self.SOURCE[:-1], "few"), (swapped, "models"),
                           (self.SOURCE + [(2, 0, 0)], "length"),
                           ([(0, 0, 0), (0, 1, 0)], "repeats"), ([(3, 0, 0)], "range")]:
            self.assertIn(word, part_two_problem(jobs, 3, 2, 4, 2))


class PartOneTests(unittest.TestCase):
    def test_small_sizes(self):
        for t, m, h in product(range(1, 6), range(1, 4), range(1, 6)):
            for k in range(1, t + 1):
                jobs = build_basic_schedule(t, m, h, k)
                self.assertEqual(len({(a, c) for a, _, c in jobs}), len(jobs))
                self.assertTrue(all(a in range(t) and b in range(m) and c in range(h)
                                    for a, b, c in jobs))
                load = Counter(c for _, _, c in jobs)
                self.assertTrue(all(load[c] >= k for c in range(h)), (t, m, h, k))


class PartTwoTests(unittest.TestCase):
    def test_source_sizes(self):
        jobs = build_balanced_schedule(3, 2, 4, 2)
        self.assertIsNone(part_two_problem(jobs, 3, 2, 4, 2))
        self.assertEqual(len(jobs), 8)

    def test_all_small_sizes(self):
        for t, m, h in product(range(1, 8), range(1, 6), range(1, 8)):
            for k in range(1, t + 1):
                jobs = build_balanced_schedule(t, m, h, k)
                self.assertIsNone(part_two_problem(jobs, t, m, h, k), (t, m, h, k))

    def test_random_larger_sizes(self):
        rng = random.Random(19)
        for _ in range(30):
            t, m, h = rng.randint(1, 40), rng.randint(1, 12), rng.randint(1, 40)
            k = rng.randint(1, t)
            jobs = build_balanced_schedule(t, m, h, k)
            self.assertIsNone(part_two_problem(jobs, t, m, h, k), (t, m, h, k))

    def test_feasibility_and_length_against_brute_force(self):
        # Try every set of (task, human) pairs and keep the smallest one that gives
        # each human at least k tasks. No schedule can use fewer jobs than that.
        for t, h in product(range(1, 4), range(1, 4)):
            grid = full_pairs(t, h)
            smallest = {}
            for size in range(len(grid) + 1):
                for chosen in combinations(grid, size):
                    load = Counter(human for _, human in chosen)
                    for k in range(min(load[human] for human in range(h)) + 1):
                        smallest.setdefault(k, size)
            for k in range(t + 3):
                jobs = build_balanced_schedule(t, 2, h, k)
                self.assertEqual(None if jobs is None else len(jobs), smallest.get(k))
                self.assertEqual(build_basic_schedule(t, 2, h, k) is None, k not in smallest)

    def test_large_input_is_fast(self):
        start = time.perf_counter()
        jobs = build_balanced_schedule(1000, 7, 600, 500)
        self.assertLess(time.perf_counter() - start, 4)
        self.assertEqual(len(jobs), 300000)


class PairwiseTests(unittest.TestCase):
    def check(self, t, m, h, k):
        jobs = build_pairwise_schedule(t, m, h, k)
        self.assertIsNone(part_two_problem(jobs, t, m, h, k), (t, m, h, k))
        tables = [(Tally(t, m), 0, 1), (Tally(h, m), 2, 1), (Tally(t, h), 0, 2)]
        for job in jobs:
            for tally, row, column in tables:
                tally.add(job[row], job[column])
                self.assertLessEqual(tally.table_gap(), 1, (t, m, h, k))

    def test_all_small_sizes(self):
        for t, m, h in product(range(1, 6), range(1, 5), range(1, 6)):
            for k in range(1, t + 1):
                self.check(t, m, h, k)

    def test_sizes_where_a_greedy_choice_gets_stuck(self):
        self.check(2, 3, 3, 2)
        self.check(3, 3, 3, 3)

    def test_random_larger_sizes(self):
        rng = random.Random(20)
        for _ in range(12):
            t = rng.randint(1, 14)
            self.check(t, rng.randint(1, 8), rng.randint(1, 14), rng.randint(1, t))

    def test_sizes_with_shared_factors(self):
        # A plain counter over the grid repeats its pattern on sizes like these.
        for sizes in [(6, 4, 8, 6), (8, 6, 4, 8), (9, 6, 12, 7), (12, 8, 6, 12), (4, 9, 2, 3)]:
            self.check(*sizes)

    def test_few_tasks_are_enough_for_the_looser_reading(self):
        # Using only tasks 0..k-1 also keeps each row balanced at every prefix.
        for t, m, h in product(range(1, 6), range(1, 5), range(1, 6)):
            for k in range(1, t + 1):
                jobs, by_human = build_schedule(k, m, h), Tally(h, m)
                self.assertIsNone(part_two_problem(jobs, t, m, h, k))
                self.assertTrue(all(by_human.add(c, b) <= 1 for _, b, c in jobs))


class NoScheduleTests(unittest.TestCase):
    BUILDERS = (build_basic_schedule, build_balanced_schedule, build_pairwise_schedule)

    def test_none_and_empty(self):
        for build in self.BUILDERS:
            with self.subTest(build=build.__name__):
                for sizes in [(3, 2, 4, 4), (0, 2, 4, 1), (3, 0, 4, 1), (3, 2, 0, 1),
                              (-1, 2, 4, 1), (3, -2, 4, 1), (3, 2, -4, 1),
                              (0, 2, 4, 0), (3, 0, 4, 0), (3, 2, 0, 0)]:
                    self.assertIsNone(build(*sizes), sizes)
                self.assertEqual(build(3, 2, 4, 0), [])
                self.assertEqual(len(build(3, 2, 4, 3)), 12)  # k == t is allowed

    def test_bad_values(self):
        for build in self.BUILDERS:
            for sizes in [(3, 2, 4, -1), (0, 2, 4, -1), (3.0, 2, 4, 1), (3, "2", 4, 1),
                          (3, 2, None, 1), (3, 2, 4, 1.0), (True, 2, 4, 1), (3, 2, 4, True)]:
                with self.subTest(build=build.__name__, sizes=sizes):
                    with self.assertRaises(ValueError):
                        build(*sizes)


def simulate_days(m, h, arrivals):
    """Follow the daily rule directly, and count the earlier labels every time."""
    history, days, tasks = [], [], 0
    for new_tasks in arrivals:
        tasks += new_tasks
        today = []
        for human in range(h):
            options = [(sum(a == task for a, _, _ in history), task) for task in range(tasks)
                       if not any((a, c) == (task, human) for a, _, c in history)]
            if options:
                labels, task = min(options)
                today.append((task, labels % m, human))
                history.append(today[-1])
        days.append(today)
    return days


class DailySchedulerTests(unittest.TestCase):
    def test_small_example(self):
        plan = DailyScheduler(2, 3)
        self.assertEqual(plan.next_day(2), [(0, 0, 0), (1, 0, 1), (0, 1, 2)])
        self.assertEqual(plan.next_day(1), [(2, 0, 0), (2, 1, 1), (1, 1, 2)])
        self.assertEqual(plan.next_day(0), [(1, 0, 0), (0, 0, 1), (2, 0, 2)])
        self.assertEqual(plan.next_day(0), [])

    def test_no_tasks(self):
        plan = DailyScheduler(1, 2)
        self.assertEqual(plan.next_day(0), [])
        self.assertEqual(plan.next_day(1), [(0, 0, 0), (0, 0, 1)])

    def test_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(60):
            m, h = rng.randint(1, 4), rng.randint(1, 5)
            arrivals = [rng.choice([0, 0, 1, 2, 4]) for _ in range(rng.randint(1, 8))]
            plan = DailyScheduler(m, h)
            days = [plan.next_day(new_tasks) for new_tasks in arrivals]
            self.assertEqual(days, simulate_days(m, h, arrivals))
            by_model, pairs = Tally(max(1, sum(arrivals)), m), set()
            for jobs in days:
                self.assertEqual(len({human for _, _, human in jobs}), len(jobs))
                for task, model, human in jobs:
                    self.assertNotIn((task, human), pairs)
                    pairs.add((task, human))
                    self.assertLessEqual(by_model.add(task, model), 1)

    def test_a_burst_after_idle_days_goes_to_the_least_labeled_tasks(self):
        # Everybody finishes task 0 and waits. The new tasks must then spread evenly,
        # and each task must start its models from the beginning.
        plan = DailyScheduler(2, 4)
        self.assertEqual(plan.next_day(1), [(0, 0, 0), (0, 1, 1), (0, 0, 2), (0, 1, 3)])
        self.assertEqual([plan.next_day(0), plan.next_day(0)], [[], []])
        self.assertEqual(plan.next_day(3), [(1, 0, 0), (2, 0, 1), (3, 0, 2), (1, 1, 3)])
        self.assertEqual(plan.next_day(0), [(2, 1, 0), (3, 1, 1), (1, 0, 2), (2, 0, 3)])

    def test_bad_values(self):
        for m, h in [(0, 1), (1, 0), (-1, 1), (1.0, 1), (1, True)]:
            with self.subTest(m=m, h=h), self.assertRaises(ValueError):
                DailyScheduler(m, h)
        plan = DailyScheduler(1, 1)
        for new_tasks in (-1, 1.0, True, None):
            with self.subTest(new_tasks=new_tasks), self.assertRaises(ValueError):
                plan.next_day(new_tasks)
        self.assertEqual(plan.next_day(1), [(0, 0, 0)])  # the bad calls changed nothing


def careful_greedy(a, m, q, n):
    """Build the annotator list by always taking a combination with the lowest counts."""
    pairs, seen = Counter(), [[0] * m for _ in range(a)]
    jobs = []
    for _ in range(n):
        lowest = min(pairs[model, question] for model in range(m) for question in range(q))
        choices = [(annotator, model, question)
                   for annotator in range(a) for model in range(m) for question in range(q)
                   if pairs[model, question] == lowest
                   and seen[annotator][model] == min(seen[annotator])]
        if not choices:
            return None
        annotator, model, question = choices[0]
        pairs[model, question] += 1
        seen[annotator][model] += 1
        jobs.append(choices[0])
    return jobs


class AnnotatorTests(unittest.TestCase):
    def assert_balanced(self, jobs, a, m, q):
        pairs, by_annotator = Tally(m, q), Tally(a, m)
        for annotator, model, question in jobs:
            pairs.add(model, question)
            self.assertLessEqual(pairs.table_gap(), 1, (a, m, q))
            self.assertLessEqual(by_annotator.add(annotator, model), 1, (a, m, q))

    def test_all_small_sizes(self):
        for a, m, q in product(range(1, 6), range(1, 5), range(1, 6)):
            full = assign_annotators(a, m, q, a * m * q)
            self.assertEqual(sorted(full), list(product(range(a), range(m), range(q))))
            self.assert_balanced(full, a, m, q)
            part = a * m * q // 2
            self.assertEqual(len(assign_annotators(a, m, q, part)), part)

    def test_lowest_count_choice_never_gets_stuck(self):
        for a, m, q in product(range(1, 4), range(1, 4), range(1, 4)):
            jobs = careful_greedy(a, m, q, 2 * a * m * q)
            self.assertIsNotNone(jobs, (a, m, q))
            self.assert_balanced(jobs, a, m, q)

    def test_bounds(self):
        self.assertEqual(assign_annotators(2, 2, 2, 0), [])
        self.assertEqual(len(assign_annotators(2, 2, 2, 8)), 8)
        for sizes in [(2, 2, 2, 9), (2, 2, 2, -1), (0, 2, 2, 0), (2, 0, 2, 0), (2, 2, 0, 0),
                      (2, 2, 2, 1.0), (True, 2, 2, 1)]:
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                assign_annotators(*sizes)


# ------------------------------------------- practice variants (the bank's own)


class CheckerTests(unittest.TestCase):
    """The checker itself must reject bad schedules."""

    def test_accepts_examples_and_rejects_bad_ones(self):
        self.assertTrue(models_are_fair([(0, 0, 0), (0, 1, 1), (1, 1, 0), (1, 0, 1)], 2))
        self.assertTrue(models_are_fair([(0, 0, 0), (0, 1, 1), (1, 2, 0), (1, 3, 1)], 4))
        # Human 0 sees only model 0.
        self.assertFalse(models_are_fair([(0, 0, 0), (0, 1, 1), (1, 0, 0), (1, 1, 1)], 2))
        # Fair per task and per human, but model 3 is unused and model 1 has two.
        self.assertFalse(models_are_fair([(0, 0, 0), (0, 1, 1), (1, 1, 0), (1, 2, 1)], 4))


class BuildScheduleTests(unittest.TestCase):
    def check(self, t, m, h):
        jobs = build_schedule(t, m, h)
        self.assertEqual([(a, c) for a, _, c in jobs], full_pairs(t, h))
        self.assertTrue(models_are_fair(jobs, m), (t, m, h))

    def test_examples(self):
        for t, m, h in [(2, 2, 2), (2, 4, 2)]:
            jobs = tuple(build_schedule(t, m, h))
            self.assertIn(jobs, brute_force_fair(full_pairs(t, h), m))

    def test_edges(self):
        self.assertEqual(build_schedule(0, 3, 2), [])
        self.assertEqual(build_schedule(1, 1, 1), [(0, 0, 0)])
        self.assertEqual(build_schedule(2, 1, 2),
                         [(0, 0, 0), (0, 0, 1), (1, 0, 0), (1, 0, 1)])

    def test_all_small_sizes(self):
        for t, m, h in product(range(10), range(1, 10), range(1, 10)):
            self.check(t, m, h)

    def test_against_brute_force(self):
        rng = random.Random(14)
        for _ in range(60):
            t, h, m = rng.randint(1, 3), rng.randint(1, 3), rng.randint(1, 4)
            if m ** (t * h) > 20000:
                m = 2
            jobs = tuple(build_schedule(t, m, h))
            self.assertIn(jobs, brute_force_fair(full_pairs(t, h), m))

    def test_random_larger_sizes(self):
        rng = random.Random(15)
        for _ in range(40):
            self.check(rng.randint(1, 40), rng.randint(1, 30), rng.randint(1, 30))

    def test_bad_sizes(self):
        for sizes in BAD_SIZES:
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                build_schedule(*sizes)

    def test_large_input_is_fast(self):
        start = time.perf_counter()
        jobs = build_schedule(2000, 7, 150)
        self.assertLess(time.perf_counter() - start, 4)
        self.assertEqual(len(jobs), 300000)
        self.assertLessEqual(gap([job[1] for job in jobs], range(7)), 1)


class JobAtTests(unittest.TestCase):
    def test_every_prefix_is_fair(self):
        for t, m, h in product(range(1, 9), range(1, 8), range(1, 8)):
            total, load = [0] * m, [0] * h
            by_task = [[0] * m for _ in range(t)]
            by_human = [[0] * m for _ in range(h)]
            seen = set()
            for n in range(t * h):
                task, model, human = job_at(n, t, m, h)
                self.assertIn(task, range(t))
                self.assertIn(model, range(m))
                self.assertIn(human, range(h))
                seen.add((task, human))
                load[human] += 1
                for counts in (total, by_task[task], by_human[human]):
                    counts[model] += 1
                for counts in (load, total, by_task[task], by_human[human]):
                    self.assertLessEqual(max(counts) - min(counts), 1, (n, t, m, h))
            self.assertEqual(len(seen), t * h)

    def test_huge_schedule(self):
        t, m, h = 10**12, 6, 10**6
        first = [job_at(n, t, m, h) for n in range(6)]
        self.assertEqual(len({model for _, model, _ in first}), 6)
        job_at(t * h - 1, t, m, h)

    def test_bad_numbers(self):
        for n in (-1, 6, 7, 1.0, True):
            with self.subTest(n=n), self.assertRaises(ValueError):
                job_at(n, 2, 2, 3)
        with self.assertRaises(ValueError):
            job_at(0, 0, 2, 3)
        for t, m, h in BAD_SIZES:
            with self.subTest(sizes=(t, m, h)), self.assertRaises(ValueError):
                job_at(0, t, m, h)


class EveryAnswerTests(unittest.TestCase):
    def test_all_small_sizes(self):
        for t, h in product(range(10), range(1, 10)):
            for m in range(1, h + 1):
                jobs = schedule_every_answer(t, m, h)
                self.assertEqual(sorted((a, b) for a, b, _ in jobs),
                                 list(product(range(t), range(m))))
                self.assertTrue(all(c in range(h) for _, _, c in jobs))
                self.assertEqual(len({(a, c) for a, _, c in jobs}), len(jobs))
                self.assertLessEqual(gap([c for _, _, c in jobs], range(h)), 1)
                for model in range(m):
                    humans = [c for _, b, c in jobs if b == model]
                    self.assertLessEqual(gap(humans, range(h)), 1, (t, m, h))

    def test_too_few_humans(self):
        with self.assertRaises(ValueError):
            schedule_every_answer(1, 3, 2)
        self.assertEqual(schedule_every_answer(0, 3, 2), [])
        self.assertEqual(len(schedule_every_answer(1, 3, 3)), 3)

    def test_bad_sizes(self):
        for sizes in BAD_SIZES:
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                schedule_every_answer(*sizes)


class OverlapTests(unittest.TestCase):
    def check(self, t, m, h, k):
        jobs = schedule_with_overlap(t, m, h, k)
        self.assertEqual(Counter(a for a, _, _ in jobs), Counter({a: k for a in range(t)}))
        self.assertEqual(len({(a, c) for a, _, c in jobs}), t * k)
        self.assertTrue(all(c in range(h) for _, _, c in jobs))
        self.assertLessEqual(gap([c for _, _, c in jobs], range(h)), 1)
        self.assertTrue(models_are_fair(jobs, m), (t, m, h, k))

    def test_small_sizes(self):
        for t, m, h in product(range(7), range(1, 6), range(1, 6)):
            for k in range(1, h + 1):
                self.check(t, m, h, k)

    def test_random_larger_sizes(self):
        rng = random.Random(16)
        for _ in range(30):
            h = rng.randint(1, 15)
            self.check(rng.randint(1, 30), rng.randint(1, 12), h, rng.randint(1, h))

    def test_bad_sizes(self):
        for sizes in BAD_SIZES:
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                schedule_with_overlap(*sizes, 1)
        for k in (0, -1, 3, 1.0, True):
            for t in (0, 2):
                with self.subTest(k=k, t=t), self.assertRaises(ValueError):
                    schedule_with_overlap(t, 2, 2, k)


class AssignModelsTests(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(assign_models([], 3), [])
        self.assertEqual(assign_models([(5, 9)], 1), [(5, 0, 9)])

    def test_against_brute_force(self):
        rng = random.Random(17)
        for _ in range(150):
            grid = full_pairs(rng.randint(1, 4), rng.randint(1, 4))
            pairs = rng.sample(grid, rng.randint(1, min(7, len(grid))))
            m = rng.randint(1, 3)
            self.assertIn(tuple(assign_models(pairs, m)), brute_force_fair(pairs, m))

    def test_random_larger_inputs(self):
        rng = random.Random(18)
        for _ in range(60):
            grid = full_pairs(rng.randint(1, 14), rng.randint(1, 14))
            pairs = rng.sample(grid, rng.randint(1, len(grid)))
            m = rng.randint(1, 9)
            jobs = assign_models(pairs, m)
            self.assertEqual([(a, c) for a, _, c in jobs], pairs)
            self.assertTrue(models_are_fair(jobs, m))
            by_task, by_human = Tally(14, m), Tally(14, m)
            for task, model, human in jobs:
                self.assertLessEqual(by_task.add(task, model), 1)
                self.assertLessEqual(by_human.add(human, model), 1)

    def test_separate_pairs_still_balance_overall(self):
        # No task or human repeats, so only the overall rule forces variety.
        pairs = [(i, i) for i in range(9)]
        jobs = assign_models(pairs, 4)
        self.assertLessEqual(gap([b for _, b, _ in jobs], range(4)), 1)

    def test_long_chain(self):
        pairs = [(i // 2, (i + 1) // 2) for i in range(3000)]
        self.assertTrue(gap([b for _, b, _ in assign_models(pairs, 2)], range(2)) <= 1)

    def test_edges_arrive_in_a_bad_order(self):
        # Dense grids with shuffled pairs force long exchanges, also when m splits the degrees.
        rng = random.Random(41)
        for size, m in product((6, 7, 8), (2, 3, 4, 6, 7, 11)):
            pairs = full_pairs(size, size)
            rng.shuffle(pairs)
            jobs = assign_models(pairs, m)
            self.assertEqual([(a, c) for a, _, c in jobs], pairs)
            self.assertTrue(models_are_fair(jobs, m), (size, m))

    def test_star_and_sparse_numbers(self):
        # One human does everything, and the numbers are large and have gaps.
        pairs = [(10**9 - 7 * i, 10**12) for i in range(10)]
        jobs = assign_models(pairs, 4)
        self.assertTrue(models_are_fair(jobs, 4))
        self.assertEqual(assign_models([list(p) for p in pairs], 4), jobs)

    def test_input_is_not_changed(self):
        pairs = [(1, 0), (0, 0), (0, 1)]
        assign_models(pairs, 2)
        self.assertEqual(pairs, [(1, 0), (0, 0), (0, 1)])

    def test_bad_input(self):
        for pairs, m in [([(0, 0), (0, 0)], 2), ([(-1, 0)], 2), ([(0, -1)], 2),
                         ([(0, 1.0)], 2), ([(True, 0)], 2), ([(0, 0)], 0), ([], 0)]:
            with self.subTest(pairs=pairs, m=m), self.assertRaises(ValueError):
                assign_models(pairs, m)


if __name__ == "__main__":
    unittest.main()
