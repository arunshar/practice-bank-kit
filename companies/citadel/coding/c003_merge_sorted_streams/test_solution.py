import random
import unittest

from solution import (ListStream, MergedStream, Stream, absolute_prices,
                      merge_by_timestamp, merge_sorted)


def flatten_in_order(feeds):
    """Brute force: tag every event, then sort by (timestamp, feed, position)."""
    tagged = [(timestamp, feed_index, position, value)
              for feed_index, feed in enumerate(feeds)
              for position, (timestamp, value) in enumerate(feed)]
    tagged.sort(key=lambda row: row[:3])
    return [(row[0], row[3]) for row in tagged]


def brute_prices(feeds):
    events = flatten_in_order(feeds)
    return [sum(value for _, value in events[:end + 1]) for end in range(len(events))]


def brute_groups(feeds):
    events = flatten_in_order(feeds)
    return [(t, [value for other, value in events if other == t])
            for t in sorted({timestamp for timestamp, _ in events})]


def random_feeds(rng):
    feeds = []
    for _ in range(rng.randint(0, 6)):
        times = sorted(rng.randint(-4, 4) for _ in range(rng.randint(0, 7)))
        feeds.append([(t, rng.randint(-20, 20)) for t in times])
    return feeds


class CountingStream(Stream):
    """An endless stream start, start + step, ... that counts how often it advances."""

    def __init__(self, start, step):
        self.value = start
        self.step = step
        self.advances = 0

    def has_next(self):
        return True

    def peek(self):
        return self.value

    def next(self):
        value = self.value
        self.value += self.step
        self.advances += 1
        return value


class ListStreamTest(unittest.TestCase):
    def test_walk(self):
        stream = ListStream([3, 3, 8])
        self.assertTrue(stream.has_next())
        self.assertEqual(stream.peek(), 3)
        self.assertEqual(stream.peek(), 3)
        self.assertEqual([stream.next(), stream.next(), stream.next()], [3, 3, 8])
        self.assertFalse(stream.has_next())

    def test_exhausted_raises(self):
        stream = ListStream([])
        self.assertFalse(stream.has_next())
        with self.assertRaises(IndexError):
            stream.peek()
        with self.assertRaises(IndexError):
            stream.next()


class MergedStreamTest(unittest.TestCase):
    def test_example_1_by_iteration(self):
        merged = MergedStream([ListStream([1, 4, 9]), ListStream([2, 4]),
                               ListStream([]), ListStream([0, 10])])
        self.assertIsInstance(merged, Stream)
        self.assertEqual(list(merged), [0, 1, 2, 4, 4, 9, 10])
        self.assertFalse(merged.has_next())

    def test_peek_does_not_consume(self):
        merged = MergedStream([ListStream([5, 7]), ListStream([6])])
        self.assertEqual([merged.peek(), merged.peek(), merged.next()], [5, 5, 5])
        self.assertEqual([merged.peek(), merged.next(), merged.next()], [6, 6, 7])

    def test_exhausted_raises(self):
        for merged in (MergedStream([]), MergedStream([ListStream([]), ListStream([])])):
            self.assertFalse(merged.has_next())
            with self.assertRaises(IndexError):
                merged.peek()
            with self.assertRaises(IndexError):
                merged.next()

    def test_containers_nest(self):
        inner = MergedStream([ListStream([1, 6]), ListStream([3])])
        self.assertEqual(list(MergedStream([inner, ListStream([2, 5])])), [1, 2, 3, 5, 6])

    def test_endless_sources_advance_once_per_output(self):
        evens, odds = CountingStream(0, 2), CountingStream(1, 2)
        merged = MergedStream([evens, odds])
        self.assertEqual((evens.advances, odds.advances), (0, 0))
        self.assertEqual([merged.next() for _ in range(5)], [0, 1, 2, 3, 4])
        self.assertEqual((evens.advances, odds.advances), (3, 2))

    def test_same_object_twice_is_rejected(self):
        shared = ListStream([1, 2])
        with self.assertRaises(ValueError):
            MergedStream([shared, shared])

    def test_two_streams_may_share_one_array(self):
        values = [1, 2]
        self.assertEqual(list(MergedStream([ListStream(values), ListStream(values)])), [1, 1, 2, 2])
        self.assertEqual(values, [1, 2])


class MergeSortedTest(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(merge_sorted([[1, 4, 9], [2, 4], [], [0, 10]]), [0, 1, 2, 4, 4, 9, 10])

    def test_small_inputs(self):
        self.assertEqual(merge_sorted([]), [])
        self.assertEqual(merge_sorted([[], []]), [])
        self.assertEqual(merge_sorted([[2, 2, 3]]), [2, 2, 3])
        self.assertEqual(merge_sorted([[-1, -1], [-1]]), [-1, -1, -1])

    def test_equal_values_take_the_lower_stream_first(self):
        # 1 == 1.0, so the type shows which stream each value came from.
        self.assertEqual([type(v) for v in merge_sorted([[1, 1], [1.0]])], [int, int, float])
        self.assertEqual([type(v) for v in merge_sorted([[1.0], [1, 1]])], [float, int, int])

    def test_unsorted_input_is_rejected(self):
        for bad in ([[2, 1]], [[0, 5], [1, 3, 2]]):
            with self.assertRaises(ValueError):
                merge_sorted(bad)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(1500):
            lists = [sorted(rng.randint(-9, 9) for _ in range(rng.randint(0, 8)))
                     for _ in range(rng.randint(0, 7))]
            self.assertEqual(merge_sorted(lists), sorted(v for values in lists for v in values))

    def test_many_streams(self):
        lists = [list(range(start, 60000, 2000)) for start in range(2000)]
        self.assertEqual(merge_sorted(lists), list(range(60000)))


class MergeByTimestampTest(unittest.TestCase):
    FEEDS = [[(1, 5), (3, 2)], [(1, -1), (2, 7)], [(3, 4)]]

    def test_example_2_sum(self):
        self.assertEqual(merge_by_timestamp(self.FEEDS), [(1, 4), (2, 7), (3, 6)])

    def test_example_2_group(self):
        self.assertEqual(merge_by_timestamp(self.FEEDS, list), [(1, [5, -1]), (2, [7]), (3, [2, 4])])

    def test_other_reducer(self):
        self.assertEqual(merge_by_timestamp(self.FEEDS, max), [(1, 5), (2, 7), (3, 4)])

    def test_repeats_inside_one_feed_join_the_group(self):
        feeds = [[(1, 10), (1, 20)], [(1, 30)], [(1, 40), (1, 50), (2, 1)]]
        self.assertEqual(merge_by_timestamp(feeds, list), [(1, [10, 20, 30, 40, 50]), (2, [1])])

    def test_zero_sum_and_zero_timestamp_are_kept(self):
        self.assertEqual(merge_by_timestamp([[(0, 5)], [(0, -5)]]), [(0, 0)])
        self.assertEqual(merge_by_timestamp([[(-1, 3), (0, 0)]]), [(-1, 3), (0, 0)])

    def test_empty(self):
        self.assertEqual(merge_by_timestamp([]), [])
        self.assertEqual(merge_by_timestamp([[], []]), [])

    def test_unsorted_input_is_rejected(self):
        with self.assertRaises(ValueError):
            merge_by_timestamp([[(2, 1), (1, 1)]])

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(1500):
            feeds = random_feeds(rng)
            expected = brute_groups(feeds)
            self.assertEqual(merge_by_timestamp(feeds, list), expected)
            self.assertEqual(merge_by_timestamp(feeds), [(t, sum(g)) for t, g in expected])


class AdversarialTest(unittest.TestCase):
    def test_tied_payloads_are_never_compared(self):
        # Two dicts have no order, so comparing them would raise TypeError.
        feeds = [[(1, {"a": 1}), (1, {"b": 2})], [(1, {"c": 3})], [(1, {"d": 4})]]
        self.assertEqual(merge_by_timestamp(feeds, list),
                         [(1, [{"a": 1}, {"b": 2}, {"c": 3}, {"d": 4}])])

    def test_one_shot_iterators(self):
        feeds = (iter(feed) for feed in [[(1, 2), (4, 1)], [], [(1, -5)]])
        self.assertEqual(absolute_prices(feeds), [2, -3, -2])

    def test_groups_do_not_share_a_list(self):
        kept = []
        merge_by_timestamp([[(1, 1), (2, 2)], [(2, 3)]], kept.append)
        self.assertEqual(kept, [[1], [2, 3]])

    def test_lower_feed_that_reaches_a_tie_late_still_goes_first(self):
        feeds = [[(1, 1), (5, 10)], [(5, 100), (5, 200)]]
        self.assertEqual(absolute_prices(feeds), [1, 11, 111, 311])

    def test_infinite_values(self):
        low, high = float("-inf"), float("inf")
        self.assertEqual(merge_sorted([[low, high], [0, high]]), [low, 0, high, high])


class AbsolutePricesTest(unittest.TestCase):
    def test_example_3(self):
        feeds = [[(1, 10), (5, -3), (5, -4)], [(2, -12), (5, 6)], []]
        self.assertEqual(absolute_prices(feeds), [10, -2, -5, -9, -3])

    def test_swapping_feeds_changes_the_path(self):
        self.assertEqual(absolute_prices([[(1, 5)], [(1, -2)]]), [5, 3])
        self.assertEqual(absolute_prices([[(1, -2)], [(1, 5)]]), [-2, 3])

    def test_empty(self):
        self.assertEqual(absolute_prices([]), [])
        self.assertEqual(absolute_prices([[], []]), [])

    def test_zero_change_still_gives_an_output(self):
        self.assertEqual(absolute_prices([[], [(4, 0), (4, 0)]]), [0, 0])

    def test_unsorted_input_is_rejected(self):
        with self.assertRaises(ValueError):
            absolute_prices([[(1, 1), (3, 1), (2, 1)], [(9, 1)]])

    def test_random_against_brute_force(self):
        rng = random.Random(333)
        for _ in range(1500):
            feeds = random_feeds(rng)
            prices = absolute_prices(feeds)
            self.assertEqual(prices, brute_prices(feeds))
            self.assertEqual(len(prices), sum(len(feed) for feed in feeds))


if __name__ == "__main__":
    unittest.main()
