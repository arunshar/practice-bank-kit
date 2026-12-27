"""Tests for x018. They import only from the module named solution."""

import random
import sqlite3
import unittest
from contextlib import closing

from solution import (
    CompletionTracker,
    answer_from_text,
    count_by_bucket,
    count_by_latest,
    count_by_many_buckets,
    count_sorted_stream,
    count_with_sql,
    movies_by_finishers,
)

CUTS = [30, 50, 80]
EVENTS = [
    (1, 10, 20), (1, 10, 85), (2, 10, 50), (3, 10, 29), (1, 7, 30),
    (2, 7, 100), (2, 7, 40), (3, 7, 80), (4, 7, 0),
]
ROWS = [(7, 1, 1, 0, 2), (10, 1, 0, 1, 1)]
TEXT = "30 50 80\n9\n" + "\n".join(" ".join(map(str, e)) for e in EVENTS) + "\n"


def brute(cuts, events):
    """Rescan the whole log for every movie and user, with the rules spelled out."""
    result = []
    for movie in sorted({e[1] for e in events}):
        row = [0] * (len(cuts) + 1)
        for user in {e[0] for e in events if e[1] == movie}:
            pct = max(e[2] for e in events if e[0] == user and e[1] == movie)
            bucket = 0
            for position, cut in enumerate(cuts):
                if pct >= cut:
                    bucket = position + 1
            row[bucket] += 1
        result.append((movie, *row))
    return result


def random_case(rng, cut_count=3):
    top = rng.choice([4, 10, 100])
    cuts = sorted(rng.sample(range(top + 1), cut_count))
    events = [
        (rng.randrange(5), rng.randrange(4), rng.randint(0, top))
        for _ in range(rng.randrange(30))
    ]
    return cuts, events


def run_sql(cuts, events):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE watch_event (user_id INT, movie_id INT, pct INT)")
        db.executemany("INSERT INTO watch_event VALUES (?, ?, ?)", events)
        return count_with_sql(db, cuts)


BAD_CUTS = [
    [], [30, 50], [30, 50, 80, 90], [30, 30, 80], [30, 80, 80], [50, 30, 80],
    [30, 80, 50], [-1, 50, 80], [30, 50, 101], [30.0, 50, 80], [True, 50, 80],
    ["30", 50, 80],
]
BAD_EVENTS = [
    (-1, 1, 50), (1, -1, 50), (1, 1, -1), (1, 1, 101), (10**9 + 1, 1, 50),
    (1, 10**9 + 1, 50), (1, 1, 50.0), (1, 1, True), ("1", 1, 50), (1, None, 50),
    (1, 1), (1, 1, 50, 2), "123",
]


class BaseTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(count_by_bucket(CUTS, EVENTS), ROWS)

    def test_example_2_zero_and_hundred_thresholds(self):
        events = [(1, 5, 0), (2, 5, 99), (3, 5, 100)]
        self.assertEqual(count_by_bucket([0, 50, 100], events), [(5, 0, 1, 1, 1)])

    def test_example_3_repeats_are_one_user(self):
        self.assertEqual(count_by_bucket(CUTS, [(8, 0, 80)] * 3), [(0, 0, 0, 0, 1)])

    def test_each_boundary(self):
        for pct, bucket in [
            (0, 0), (29, 0), (30, 1), (49, 1), (50, 2), (79, 2), (80, 3), (100, 3)
        ]:
            with self.subTest(pct=pct):
                expected = [0, 0, 0, 0]
                expected[bucket] = 1
                self.assertEqual(count_by_bucket(CUTS, [(1, 1, pct)]), [(1, *expected)])

    def test_empty_log(self):
        self.assertEqual(count_by_bucket(CUTS, []), [])

    def test_largest_wins_in_any_order(self):
        for pcts in ([10, 60, 90], [90, 60, 10], [60, 90, 10]):
            events = [(1, 1, pct) for pct in pcts]
            self.assertEqual(count_by_bucket(CUTS, events), [(1, 0, 0, 0, 1)])

    def test_numeric_order_and_extreme_ids(self):
        events = [(10**9, 10**9, 1), (0, 9, 1), (0, 10, 1), (0, 0, 1)]
        self.assertEqual(
            [row[0] for row in count_by_bucket(CUTS, events)], [0, 9, 10, 10**9]
        )

    def test_user_and_movie_are_not_swapped(self):
        events = [(1, 2, 10), (2, 1, 90)]
        self.assertEqual(
            count_by_bucket(CUTS, events), [(1, 0, 0, 0, 1), (2, 1, 0, 0, 0)]
        )

    def test_accepts_generator_and_keeps_input(self):
        self.assertEqual(count_by_bucket(CUTS, (e for e in EVENTS)), ROWS)
        cuts, events = [30, 50, 80], [[1, 1, 90], [1, 1, 10]]
        count_by_bucket(cuts, events)
        self.assertEqual((cuts, events), ([30, 50, 80], [[1, 1, 90], [1, 1, 10]]))

    def test_bad_thresholds(self):
        for cuts in BAD_CUTS:
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                count_by_bucket(cuts, EVENTS)

    def test_bad_events(self):
        for event in BAD_EVENTS:
            with self.subTest(event=event), self.assertRaises(ValueError):
                count_by_bucket(CUTS, [(1, 1, 50), event])

    def test_random_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(1500):
            cuts, events = random_case(rng)
            self.assertEqual(count_by_bucket(cuts, events), brute(cuts, events))

    def test_neighboring_thresholds(self):
        events = [(pct, 1, pct) for pct in (0, 1, 2, 99, 100)]
        self.assertEqual(count_by_bucket([0, 1, 2], events), [(1, 0, 1, 1, 3)])
        self.assertEqual(count_by_bucket([98, 99, 100], events), [(1, 3, 0, 1, 1)])

    def test_one_user_can_reach_a_different_bucket_in_each_movie(self):
        events = [(5, movie, pct) for movie, pct in ((3, 100), (0, 0), (2, 50), (1, 30))]
        events += [(5, movie, 0) for movie in range(4)]
        self.assertEqual(count_by_bucket(CUTS, events), [
            (0, 1, 0, 0, 0), (1, 0, 1, 0, 0), (2, 0, 0, 1, 0), (3, 0, 0, 0, 1)])

    def test_full_size(self):
        n = 200_000
        events = [(i, i % 1000, i // 1000 % 100) for i in range(n)]
        # Each movie gets 200 users, and each pct from 0 to 99 occurs twice.
        expected = [(movie, 60, 40, 60, 40) for movie in range(1000)]
        self.assertEqual(count_by_bucket(CUTS, events), expected)


class TextTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(answer_from_text(TEXT), "7 1 1 0 2\n10 1 0 1 1")

    def test_windows_endings_spaces_and_blank_end(self):
        text = TEXT.replace("\n", "\r\n").replace(" ", "  ") + "\r\n \n"
        self.assertEqual(answer_from_text(text), "7 1 1 0 2\n10 1 0 1 1")

    def test_zero_events(self):
        self.assertEqual(answer_from_text("30 50 80\n0\n"), "")

    def test_bad_text(self):
        for text in [
            "", "\n", "30 50 80", "30 50\n0", "30 50 80 90\n0", "30 50 80\nx",
            "30 50 80\n1 1\n1 1 1", "30 50 80\n2\n1 1 1", "30 50 80\n1\n1 1 1\n2 2 2",
            "30 50 80\n1\n1 1", "30 50 80\n1\n1 1 1 1", "30 50 80\n1\n1 1 -1",
            "30 50 80\n1\n1 1 5.0", "30 50 80\n1\n1 1 101", "30 50 80\n1\n1 1 +5",
            "30 50 80\n1\n1 1 \u0665", "30 50 80\n1\n1 1 \u00b2", "30 50 80\n-1",
            "80 50 30\n0", "30 50 80\n1\n\n1 1 1", "30 50 80\n1\n1\u00a01 1",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                answer_from_text(text)


class RankTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(movies_by_finishers(CUTS, EVENTS), [7, 10])

    def test_ties_use_numeric_id(self):
        events = [(1, 10, 90), (1, 9, 90), (1, 3, 0), (1, 20, 90), (2, 20, 80), (1, 2, 79)]
        self.assertEqual(movies_by_finishers(CUTS, events), [20, 9, 10, 2, 3])

    def test_empty(self):
        self.assertEqual(movies_by_finishers(CUTS, []), [])

    def test_random(self):
        rng = random.Random(181)
        for _ in range(300):
            cuts, events = random_case(rng)
            expected = [
                row[0] for row in sorted(brute(cuts, events), key=lambda r: (-r[4], r[0]))
            ]
            self.assertEqual(movies_by_finishers(cuts, events), expected)


class ManyBucketTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            count_by_many_buckets([50], EVENTS), [(7, (2, 2)), (10, (1, 2))]
        )

    def test_every_percentage_is_a_threshold(self):
        events = [(pct, 1, pct) for pct in range(101)]
        self.assertEqual(
            count_by_many_buckets(list(range(101)), events), [(1, (0,) + (1,) * 101)]
        )

    def test_bad_thresholds(self):
        for cuts in ([], [5, 5], [6, 5], [-1], [101], [True]):
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                count_by_many_buckets(cuts, EVENTS)

    def test_random(self):
        rng = random.Random(182)
        for _ in range(400):
            cuts, events = random_case(rng, rng.randint(1, 5))
            expected = [(row[0], row[1:]) for row in brute(cuts, events)]
            self.assertEqual(count_by_many_buckets(cuts, events), expected)


class TrackerTests(unittest.TestCase):
    def test_moves_up_and_never_down(self):
        tracker = CompletionTracker(CUTS)
        self.assertEqual(tracker.counts(4), (0, 0, 0, 0))
        self.assertEqual(tracker.rows(), [])
        for pct, expected in [
            (0, (1, 0, 0, 0)), (29, (1, 0, 0, 0)), (50, (0, 0, 1, 0)),
            (30, (0, 0, 1, 0)), (80, (0, 0, 0, 1)), (80, (0, 0, 0, 1)),
        ]:
            tracker.record(1, 4, pct)
            self.assertEqual(tracker.counts(4), expected)
        self.assertEqual(tracker.rows(), [(4, 0, 0, 0, 1)])

    def test_unknown_movie_stays_absent(self):
        tracker = CompletionTracker(CUTS)
        tracker.counts(4)
        self.assertEqual(tracker.rows(), [])

    def test_bad_input_changes_nothing(self):
        for cuts in BAD_CUTS:
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                CompletionTracker(cuts)
        tracker = CompletionTracker(CUTS)
        tracker.record(1, 1, 50)
        for event in [(1, 1, 101), (1, 2, -1), (-1, 1, 5), (1, -1, 5), (1, 3, True)]:
            with self.subTest(event=event), self.assertRaises(ValueError):
                tracker.record(*event)
        with self.assertRaises(ValueError):
            tracker.counts(-1)
        self.assertEqual(tracker.rows(), [(1, 0, 0, 1, 0)])

    def test_random_after_every_event(self):
        rng = random.Random(183)
        for _ in range(150):
            cuts, events = random_case(rng)
            tracker = CompletionTracker(cuts)
            for end, event in enumerate(events, start=1):
                tracker.record(*event)
                expected = brute(cuts, events[:end])
                self.assertEqual(tracker.rows(), expected)
                by_movie = {row[0]: row[1:] for row in expected}
                self.assertEqual(tracker.counts(event[1]), by_movie[event[1]])


class LatestTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            count_by_latest(CUTS, [(5, 1, 2, 10), (3, 1, 2, 90)]), [(2, 1, 0, 0, 0)]
        )

    def test_equal_times_use_larger_percentage(self):
        for events in ([(5, 1, 2, 10), (5, 1, 2, 90)], [(5, 1, 2, 90), (5, 1, 2, 10)]):
            self.assertEqual(count_by_latest(CUTS, events), [(2, 0, 0, 0, 1)])

    def test_time_zero_and_percentage_zero(self):
        self.assertEqual(count_by_latest(CUTS, [(0, 0, 0, 0)]), [(0, 1, 0, 0, 0)])

    def test_bad_events(self):
        for event in [(1, 1, 50), (-1, 1, 1, 50), (1.0, 1, 1, 50), (True, 1, 1, 50),
                      (1, -1, 1, 50), (1, 1, -1, 50), (1, 1, 1, 101)]:
            with self.subTest(event=event), self.assertRaises(ValueError):
                count_by_latest(CUTS, [event])

    def test_random(self):
        rng = random.Random(184)
        for _ in range(400):
            cuts, plain = random_case(rng)
            events = [(rng.randrange(6), *event) for event in plain]
            final = []
            for user, movie in {(e[1], e[2]) for e in events}:
                mine = [e for e in events if (e[1], e[2]) == (user, movie)]
                last = max(e[0] for e in mine)
                final.append((user, movie, max(e[3] for e in mine if e[0] == last)))
            self.assertEqual(count_by_latest(cuts, events), brute(cuts, final))


class SortedStreamTests(unittest.TestCase):
    def test_example(self):
        events = sorted(EVENTS, key=lambda e: (e[1], e[0]))
        self.assertEqual(list(count_sorted_stream(CUTS, events)), ROWS)
        self.assertEqual(list(count_sorted_stream(CUTS, [])), [])

    def test_same_user_in_neighboring_movies(self):
        events = [(1, 1, 90), (1, 2, 10)]
        self.assertEqual(
            list(count_sorted_stream(CUTS, events)), [(1, 0, 0, 0, 1), (2, 1, 0, 0, 0)]
        )

    def test_rows_arrive_before_the_log_ends(self):
        read = []

        def log():
            for movie in range(100):
                read.append(movie)
                yield (1, movie, 60)

        rows = count_sorted_stream(CUTS, log())
        self.assertEqual(next(rows), (0, 0, 0, 1, 0))
        self.assertLessEqual(len(read), 2)

    def test_highest_event_first_and_repeated_last_user(self):
        events = [(1, 1, 80), (1, 1, 0), (2, 1, 0), (2, 1, 50), (2, 1, 49)]
        self.assertEqual(list(count_sorted_stream(CUTS, events)), [(1, 0, 0, 1, 1)])

    def test_wrong_order(self):
        for events in ([(1, 2, 5), (1, 1, 5)], [(2, 1, 5), (1, 1, 5)]):
            with self.subTest(events=events), self.assertRaises(ValueError):
                list(count_sorted_stream(CUTS, events))

    def test_bad_input(self):
        for cuts in BAD_CUTS:
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                count_sorted_stream(cuts, [])
        with self.assertRaises(ValueError):
            list(count_sorted_stream(CUTS, [(1, 1, 101)]))

    def test_random(self):
        rng = random.Random(185)
        for _ in range(500):
            cuts, events = random_case(rng)
            events.sort(key=lambda e: (e[1], e[0]))
            self.assertEqual(
                list(count_sorted_stream(cuts, iter(events))), brute(cuts, events)
            )


class SqlTests(unittest.TestCase):
    def test_example_and_empty(self):
        self.assertEqual(run_sql(CUTS, EVENTS), ROWS)
        self.assertEqual(run_sql(CUTS, []), [])

    def test_bad_thresholds(self):
        for cuts in BAD_CUTS:
            with self.subTest(cuts=cuts), self.assertRaises(ValueError):
                run_sql(cuts, EVENTS)

    def test_random(self):
        rng = random.Random(186)
        for _ in range(200):
            cuts, events = random_case(rng)
            self.assertEqual(run_sql(cuts, events), brute(cuts, events))


if __name__ == "__main__":
    unittest.main()
