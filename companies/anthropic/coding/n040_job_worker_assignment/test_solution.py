import random
import unittest

from solution import WorkerPool, assign_jobs, busiest_worker, min_workers, solve


def brute_assign(jobs):
    """Scan the workers in ID order and take the first one that is free."""
    ends, out = [], [0] * len(jobs)
    for start, index in sorted((job[0], i) for i, job in enumerate(jobs)):
        for w, end in enumerate(ends):
            if end <= start:
                break
        else:
            w = len(ends)
            ends.append(0)
        ends[w] = start + jobs[index][1]
        out[index] = w + 1
    return len(ends), out


def peak(jobs):
    """Count the running jobs at every start time."""
    return max((sum(s <= t < s + d for s, d in jobs) for t, _ in jobs), default=0)


def brute_busiest(jobs, k):
    """Move the clock one step at a time."""
    queue = [jobs[i] for i in sorted(range(len(jobs)), key=lambda i: (jobs[i][0], i))]
    ends, done, t, head = [0] * k, [0] * k, 0, 0
    while head < len(queue):
        while head < len(queue) and queue[head][0] <= t:
            free = [w for w in range(k) if ends[w] <= t]
            if not free:
                break
            ends[free[0]] = t + queue[head][1]
            done[free[0]] += 1
            head += 1
        t += 1
    return done.index(max(done)) + 1


class SourceExamples(unittest.TestCase):
    def test_first_example(self):
        self.assertEqual(solve("4\n1030 30\n1040 20\n1060 10\n1060 20\n"), "2\n1\n2\n1\n2")
        self.assertEqual(assign_jobs([(1030, 30), (1040, 20), (1060, 10), (1060, 20)]),
                         (2, [1, 2, 1, 2]))

    def test_second_example(self):
        self.assertEqual(solve("1\n1030 30"), "1\n1")


class Rules(unittest.TestCase):
    def test_touching_jobs_share_a_worker_and_output_keeps_input_order(self):
        self.assertEqual(assign_jobs([(5, 5), (0, 5)]), (1, [1, 1]))

    def test_one_unit_overlap_needs_two(self):
        self.assertEqual(assign_jobs([(0, 6), (5, 5)]), (2, [1, 2]))

    def test_equal_starts_keep_input_order_not_duration_order(self):
        self.assertEqual(assign_jobs([(0, 10), (0, 3), (3, 1)]), (2, [1, 2, 2]))

    def test_smallest_id_wins_over_earliest_end(self):
        self.assertEqual(assign_jobs([(0, 9), (0, 1), (10, 1)]), (2, [1, 2, 1]))
        self.assertEqual(assign_jobs([(0, 9), (1, 1), (2, 1), (10, 1)]), (2, [1, 2, 2, 1]))

    def test_every_finished_worker_is_released(self):
        # Worker 1 ends last, so releasing only one worker would pick worker 2 or 3.
        self.assertEqual(assign_jobs([(0, 5), (0, 3), (0, 4), (6, 1)]), (3, [1, 2, 3, 1]))

    def test_large_values_and_empty(self):
        self.assertEqual(assign_jobs([(10**9, 10**9), (0, 10**9)]), (1, [1, 1]))
        self.assertEqual(assign_jobs([]), (0, []))
        self.assertEqual(solve("0"), "0")
        self.assertEqual(min_workers([]), 0)

    def test_full_size_input(self):
        n = 200_000
        self.assertEqual(assign_jobs([(i, n) for i in range(n)]), (n, list(range(1, n + 1))))


class BadInput(unittest.TestCase):
    def test_bad_jobs(self):
        for bad in [(-1, 1), (0, 0), (0, -2), (True, 1), (0, 1.0), (1,), (1, 2, 3), 5]:
            for call in (assign_jobs, min_workers, lambda jobs: busiest_worker(jobs, 2)):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call([bad])

    def test_bad_text(self):
        for text in ["", "  \n", "2\n0 1", "1\n0 1 2", "1\n-1 2", "1\n+1 2", "1\n0 0",
                     "1\n0 1_0", "1\n0 \u0661", "a"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class Adversarial(unittest.TestCase):
    def test_digit_like_characters_and_huge_numbers_are_rejected(self):
        for token in ("\uff11", "\u00b2", "1.0", "0x1", "9" * 5000):
            with self.subTest(token=token[:8]), self.assertRaises(ValueError):
                solve(f"1\n0 {token}")
        self.assertEqual(solve("\r\n2\r\n007 001\r\n8 1\r\n"), "1\n1\n1")

    def test_waiting_jobs_run_in_order_of_original_start(self):
        # Listed out of order. The job with start 1 must wait less than the one
        # with start 2, so worker 2 takes it and later runs one more job.
        jobs = [(2, 1), (0, 10), (1, 8), (0, 3), (11, 1)]
        self.assertEqual(busiest_worker(jobs, 2), brute_busiest(jobs, 2))
        self.assertEqual(busiest_worker([(1, 1), (0, 5), (0, 2)], 2), 2)

    def test_many_workers_free_at_once_in_reverse_end_order(self):
        jobs = [(0, 50 - i) for i in range(50)] + [(50, 1)] * 50
        self.assertEqual(assign_jobs(jobs), (50, list(range(1, 51)) * 2))
        self.assertEqual(min_workers(jobs), 50)


class Arrivals(unittest.TestCase):
    def test_ids_and_count(self):
        pool = WorkerPool()
        self.assertEqual(pool.worker_count, 0)
        self.assertEqual([pool.assign(0, 4), pool.assign(1, 4), pool.assign(4, 1)], [1, 2, 1])
        self.assertEqual(pool.worker_count, 2)

    def test_rejected_call_changes_nothing(self):
        pool = WorkerPool()
        pool.assign(5, 5)
        for start, duration in [(4, 1), (20, 0), (-1, 1)]:
            with self.assertRaises(ValueError):
                pool.assign(start, duration)
        self.assertEqual(pool.worker_count, 1)
        self.assertEqual(pool.assign(5, 1), 2)


class FixedWorkers(unittest.TestCase):
    def test_delayed_job_keeps_duration(self):
        self.assertEqual(busiest_worker([(0, 10), (1, 5), (2, 7), (3, 4)], 2), 1)
        # The third job waits for worker 2 and runs from 2 to 7, not from 2 to 6.
        # At time 6 both workers are therefore busy, and both end at 7.
        self.assertEqual(busiest_worker([(0, 7), (0, 2), (1, 5), (6, 1)], 2), 1)

    def test_edges(self):
        self.assertEqual(busiest_worker([], 3), 1)
        self.assertEqual(busiest_worker([(0, 1), (0, 1)], 10**12), 1)
        for bad in (0, -1, True, 2.0):
            with self.assertRaises(ValueError):
                busiest_worker([(0, 1)], bad)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(40)
        for _ in range(2000):
            jobs = [(rng.randrange(12), rng.randrange(1, 7)) for _ in range(rng.randrange(9))]
            count, workers = assign_jobs(jobs)
            self.assertEqual((count, workers), brute_assign(jobs), jobs)
            self.assertEqual(count, peak(jobs), jobs)
            self.assertEqual(min_workers(jobs), peak(jobs), jobs)
            k = rng.randrange(1, 5)
            self.assertEqual(busiest_worker(jobs, k), brute_busiest(jobs, k), (jobs, k))


if __name__ == "__main__":
    unittest.main()
