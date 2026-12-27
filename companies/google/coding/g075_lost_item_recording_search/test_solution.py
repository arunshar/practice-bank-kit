import math
import random
import unittest

from solution import (
    CostModel,
    RecordingArchive,
    find_all_missing_intervals,
    find_boundary,
    find_disappearance,
    find_disappearance_cold,
    flat_binary_search,
    from_index,
    make_flip_predicate,
    parallel_find,
    to_index,
)

FULL = 30 * 24 * 60


def brute_first_absent(present, days, hours, minutes):
    """Reference answer: scan every minute in order."""
    for d in range(days):
        for h in range(hours):
            for m in range(minutes):
                if not present(d, h, m):
                    return (d, h, m)
    return None


def brute_runs(present, days, hours, minutes):
    runs, start, prev = [], None, None
    for d in range(days):
        for h in range(hours):
            for m in range(minutes):
                here = present(d, h, m)
                if not here and start is None:
                    start = (d, h, m)
                elif here and start is not None:
                    runs.append((start, prev))
                    start = None
                prev = (d, h, m)
    if start is not None:
        runs.append((start, prev))
    return runs


def archive_for(k, days=30, hours=24, minutes=60, **kw):
    return RecordingArchive(make_flip_predicate(k, hours, minutes), days, hours, minutes, **kw)


class TestIndexing(unittest.TestCase):
    def test_round_trip(self):
        for t in (0, 59, 60, 1439, 1440, FULL - 1):
            self.assertEqual(to_index(from_index(t)), t)
        self.assertEqual(from_index(1440 + 61), (1, 1, 1))


class TestBase(unittest.TestCase):
    def test_record_example_shape(self):
        # The record gives no concrete flip time. Use a mid-window example:
        # gone at day 17, 13:42.
        k = to_index((17, 13, 42))
        a = archive_for(k)
        self.assertEqual(find_disappearance(a), (17, 13, 42))
        self.assertLessEqual(a.probes, 16)

    def test_never_missing(self):
        a = archive_for(FULL)
        self.assertIsNone(find_disappearance(a))
        self.assertLessEqual(a.probes, 5)

    def test_missing_from_first_minute(self):
        self.assertEqual(find_disappearance(archive_for(0)), (0, 0, 0))

    def test_missing_at_last_minute(self):
        self.assertEqual(find_disappearance(archive_for(FULL - 1)), (29, 23, 59))

    def test_day_and_hour_edges(self):
        for target in [(5, 0, 0), (5, 23, 59), (0, 23, 59), (29, 0, 0), (12, 7, 0), (12, 7, 59)]:
            a = archive_for(to_index(target))
            self.assertEqual(find_disappearance(a), target)

    def test_single_minute_window(self):
        self.assertEqual(find_disappearance(archive_for(0, 1, 1, 1)), (0, 0, 0))
        self.assertIsNone(find_disappearance(archive_for(1, 1, 1, 1)))

    def test_exhaustive_small(self):
        D, H, M = 3, 4, 5
        for k in range(D * H * M + 1):
            p = make_flip_predicate(k, H, M)
            a = RecordingArchive(p, D, H, M)
            self.assertEqual(find_disappearance(a), brute_first_absent(p, D, H, M))

    def test_probe_bound_and_cost_bound_full(self):
        rng = random.Random(75)
        bound = math.ceil(math.log2(31)) + math.ceil(math.log2(24)) + math.ceil(math.log2(60))
        worst = 0.0
        for k in [rng.randrange(FULL + 1) for _ in range(400)] + [0, FULL, FULL - 1]:
            a = archive_for(k)
            find_disappearance(a)
            self.assertLessEqual(a.probes, bound)
            self.assertLessEqual(a.folder_opens, 6)
            worst = max(worst, a.elapsed)
        # 5 day probes * 2.6 + 2.6 + 4 * 0.6 + 0.6 + 5 * 0.1 = 19.1 seconds
        self.assertLessEqual(worst, 19.1 + 1e-9)

    def test_beats_linear_scan(self):
        a = archive_for(to_index((29, 23, 30)))
        find_disappearance(a)
        linear_cost = 30 * 2.0 + 30 * 24 * 0.5 + FULL * 0.1
        self.assertLess(a.elapsed, linear_cost / 100)

    def test_flat_binary_search_agrees(self):
        rng = random.Random(1)
        for _ in range(200):
            k = rng.randrange(FULL + 1)
            self.assertEqual(flat_binary_search(archive_for(k)), find_disappearance(archive_for(k)))

    def test_out_of_range_check(self):
        with self.assertRaises(IndexError):
            archive_for(5).check(30, 0, 0)

    def test_randomized_against_brute(self):
        rng = random.Random(2026)
        for _ in range(300):
            D, H, M = rng.randint(1, 6), rng.randint(1, 6), rng.randint(1, 8)
            k = rng.randint(0, D * H * M)
            p = make_flip_predicate(k, H, M)
            self.assertEqual(find_disappearance(RecordingArchive(p, D, H, M)),
                             brute_first_absent(p, D, H, M))


class TestBoundaryVariant(unittest.TestCase):
    def test_middle(self):
        self.assertEqual(find_boundary(archive_for(to_index((3, 0, 0)))), ((2, 23, 59), (3, 0, 0)))

    def test_first_minute(self):
        self.assertEqual(find_boundary(archive_for(0)), (None, (0, 0, 0)))

    def test_never_missing(self):
        self.assertEqual(find_boundary(archive_for(FULL)), ((29, 23, 59), None))


class TestReappearVariant(unittest.TestCase):
    def test_two_gaps(self):
        D, H, M = 2, 3, 4
        absent = {5, 6, 7, 15, 23}

        def p(d, h, m):
            return ((d * H + h) * M + m) not in absent

        a = RecordingArchive(p, D, H, M)
        self.assertEqual(find_all_missing_intervals(a), brute_runs(p, D, H, M))
        self.assertEqual(a.folder_opens, D)

    def test_no_gaps_and_all_gaps(self):
        self.assertEqual(find_all_missing_intervals(RecordingArchive(lambda d, h, m: True, 2, 2, 2)), [])
        self.assertEqual(find_all_missing_intervals(RecordingArchive(lambda d, h, m: False, 2, 2, 2)),
                         [((0, 0, 0), (1, 1, 1))])

    def test_randomized(self):
        rng = random.Random(7)
        for _ in range(100):
            D, H, M = rng.randint(1, 3), rng.randint(1, 3), rng.randint(1, 4)
            bits = {t: rng.random() < 0.5 for t in range(D * H * M)}

            def p(d, h, m, bits=bits, H=H, M=M):
                return bits[(d * H + h) * M + m]

            self.assertEqual(find_all_missing_intervals(RecordingArchive(p, D, H, M)),
                             brute_runs(p, D, H, M))


class TestColdStorage(unittest.TestCase):
    def test_hot_answer_never_touches_cold(self):
        for target in [(0, 0, 0), (10, 4, 4), (19, 23, 59), (19, 0, 0), (18, 23, 59)]:
            a = archive_for(to_index(target), cold_days=10)
            self.assertEqual(find_disappearance_cold(a), target)
            self.assertEqual(a.cold_retrievals, 0)
            self.assertLess(a.elapsed, 600)

    def test_plain_search_can_touch_cold_needlessly(self):
        a = archive_for(to_index((17, 0, 0)), cold_days=10)
        find_disappearance(a)
        self.assertEqual(a.cold_retrievals, 1)

    def test_cold_answer_pays_once(self):
        for target in [(20, 0, 0), (25, 12, 30), (29, 23, 59)]:
            a = archive_for(to_index(target), cold_days=10)
            self.assertEqual(find_disappearance_cold(a), target)
            self.assertEqual(a.cold_retrievals, 1)

    def test_never_missing_with_cold(self):
        a = archive_for(FULL, cold_days=10)
        self.assertIsNone(find_disappearance_cold(a))
        self.assertEqual(a.cold_retrievals, 1)

    def test_per_day_cold_bounded(self):
        costs = CostModel(cold_per_day=True)
        a = archive_for(to_index((24, 5, 5)), cold_days=10, costs=costs)
        self.assertEqual(find_disappearance_cold(a), (24, 5, 5))
        self.assertLessEqual(a.cold_retrievals, math.ceil(math.log2(11)) + 1)

    def test_all_cold_and_no_cold(self):
        for cold in (0, 30):
            a = archive_for(to_index((9, 9, 9)), cold_days=cold)
            self.assertEqual(find_disappearance_cold(a), (9, 9, 9))

    def test_randomized(self):
        rng = random.Random(10)
        for _ in range(300):
            D, H, M = rng.randint(1, 8), rng.randint(1, 4), rng.randint(1, 5)
            cold = rng.randint(0, D)
            k = rng.randint(0, D * H * M)
            p = make_flip_predicate(k, H, M)
            a = RecordingArchive(p, D, H, M, cold_days=cold)
            expected = brute_first_absent(p, D, H, M)
            self.assertEqual(find_disappearance_cold(a), expected)
            hot = D - cold
            if expected is not None and expected[0] < hot:
                self.assertEqual(a.cold_retrievals, 0)


class TestParallel(unittest.TestCase):
    def test_hundred_workers_three_rounds(self):
        rng = random.Random(100)
        for k in [rng.randrange(FULL + 1) for _ in range(60)] + [0, FULL, FULL - 1]:
            r = parallel_find(make_flip_predicate(k), 100)
            expected = None if k == FULL else from_index(k)
            self.assertEqual(r.answer, expected)
            self.assertLessEqual(r.rounds, 3)
            self.assertLessEqual(r.wall_time, 3 * 2.6 + 1e-9)

    def test_one_worker_is_binary_search(self):
        r = parallel_find(make_flip_predicate(12345), 1)
        self.assertEqual(r.answer, from_index(12345))
        self.assertLessEqual(r.rounds, math.ceil(math.log2(FULL + 1)))

    def test_more_workers_than_minutes(self):
        r = parallel_find(make_flip_predicate(7, 2, 3), 1000, days=2, hours=2, minutes=3)
        self.assertEqual(r.answer, from_index(7, 2, 3))
        self.assertEqual(r.rounds, 1)

    def test_bad_worker_count(self):
        with self.assertRaises(ValueError):
            parallel_find(make_flip_predicate(1), 0)

    def test_randomized(self):
        rng = random.Random(55)
        for _ in range(300):
            D, H, M = rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 6)
            w = rng.randint(1, 12)
            n = D * H * M
            k = rng.randint(0, n)
            p = make_flip_predicate(k, H, M)
            r = parallel_find(p, w, D, H, M)
            self.assertEqual(r.answer, brute_first_absent(p, D, H, M))
            self.assertLessEqual(r.rounds, math.ceil(math.log(n + 1, w + 1) - 1e-9) + 1)


class TestAdversarialReview(unittest.TestCase):
    """Added in adversarial review: hot/cold seam and hour seams inside one day."""

    def test_flip_exactly_at_hot_cold_seam(self):
        # Present through day 19, absent from the first minute of day 20.
        a = archive_for(to_index((20, 0, 0)), cold_days=10)
        self.assertEqual(find_disappearance_cold(a), (20, 0, 0))
        self.assertEqual(a.cold_retrievals, 1)
        # Absent from the last minute of day 19: hot answer, no retrieval.
        b = archive_for(to_index((19, 23, 59)), cold_days=10)
        self.assertEqual(find_disappearance_cold(b), (19, 23, 59))
        self.assertEqual(b.cold_retrievals, 0)

    def test_every_hour_seam_in_one_day(self):
        for hour in range(24):
            for minute in (0, 59):
                target = (11, hour, minute)
                a = archive_for(to_index(target))
                self.assertEqual(find_disappearance(a), target)
                self.assertLessEqual(a.probes, 16)
                self.assertLessEqual(a.elapsed, 19.1 + 1e-9)

    def test_parallel_hundred_workers_dense_sweep(self):
        for k in range(0, FULL + 1, 997):
            r = parallel_find(make_flip_predicate(k), 100)
            self.assertEqual(r.answer, None if k == FULL else from_index(k))
            self.assertLessEqual(r.wall_time, 7.8 + 1e-9)


if __name__ == "__main__":
    unittest.main()
