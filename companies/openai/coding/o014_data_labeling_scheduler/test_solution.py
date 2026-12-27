import random
import time
import unittest
from collections import Counter
from itertools import product

from solution import (
    assign_models,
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


class CheckerTests(unittest.TestCase):
    """The checker itself must reject bad schedules."""

    def test_accepts_examples_and_rejects_bad_ones(self):
        self.assertTrue(models_are_fair([(0, 0, 0), (0, 1, 1), (1, 1, 0), (1, 0, 1)], 2))
        self.assertTrue(models_are_fair([(0, 0, 0), (0, 1, 1), (1, 2, 0), (1, 3, 1)], 4))
        # Example 3: human 0 sees only model 0.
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
