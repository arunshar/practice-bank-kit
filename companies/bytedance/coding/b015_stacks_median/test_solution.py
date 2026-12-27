"""Tests for b015. They import only from the module `solution`."""
import random
import threading
import time
import tracemalloc
import unittest

from solution import (
    BoundedMedian,
    MaxStack,
    MedianFinder,
    MedianMaxStack,
    MinStack,
    MinStackTwoStacks,
    PopMaxStack,
    PublishedMedian,
    RemovableMedian,
    ReservoirQuantile,
    running_medians,
    running_medians_json,
)


def brute_median(values):
    """Sort everything and read the middle."""
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return float(ordered[middle])
    return (ordered[middle - 1] + ordered[middle]) / 2


def brute_pop_max(values):
    """Remove the maximum nearest the end of the list."""
    largest = max(values)
    index = max(i for i, value in enumerate(values) if value == largest)
    return values.pop(index)


class MinStackTests(unittest.TestCase):
    CLASSES = (MinStack, MinStackTwoStacks)

    def test_example_trace(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for value in (5, 3, 7, 3):
                    stack.push(value)
                self.assertEqual(stack.getMin(), 3)
                self.assertEqual(stack.pop(), 3)
                self.assertEqual((stack.top(), stack.getMin()), (7, 3))
                self.assertEqual(stack.pop(), 7)
                self.assertEqual(stack.pop(), 3)
                self.assertEqual((stack.top(), stack.getMin()), (5, 5))

    def test_equal_minimums_survive_one_pop(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for value in (2, 1, 1):
                    stack.push(value)
                stack.pop()
                self.assertEqual(stack.getMin(), 1)
                stack.pop()
                self.assertEqual(stack.getMin(), 2)

    def test_empty_raises_index_error_and_stack_stays_usable(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for name in ("pop", "top", "getMin"):
                    self.assertRaises(IndexError, getattr(stack, name))
                stack.push(4)
                self.assertEqual(stack.pop(), 4)
                for name in ("pop", "top", "getMin"):
                    self.assertRaises(IndexError, getattr(stack, name))
                stack.push(9)
                self.assertEqual(stack.getMin(), 9)

    def test_rejects_non_int(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for bad in (True, 1.5, "1", None):
                    self.assertRaises(TypeError, stack.push, bad)
                self.assertRaises(IndexError, stack.top)

    def test_random_against_list(self):
        rng = random.Random(15)
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                model = []
                for _ in range(4000):
                    if model and rng.random() < 0.48:
                        self.assertEqual(stack.pop(), model.pop())
                    else:
                        value = rng.randint(-4, 4)
                        stack.push(value)
                        model.append(value)
                    if model:
                        self.assertEqual((stack.top(), stack.getMin()), (model[-1], min(model)))


class MaxStackTests(unittest.TestCase):
    CLASSES = (MaxStack, PopMaxStack, MedianMaxStack)

    def test_example_trace(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for value in (5, 1, 5):
                    stack.push(value)
                self.assertEqual((stack.top(), stack.getMax()), (5, 5))
                self.assertEqual(stack.pop(), 5)
                self.assertEqual((stack.top(), stack.getMax()), (1, 5))

    def test_all_negative(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                stack.push(-7)
                stack.push(-9)
                self.assertEqual(stack.getMax(), -7)

    def test_empty_and_bad_values(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                stack = cls()
                for name in ("pop", "top", "getMax"):
                    self.assertRaises(IndexError, getattr(stack, name))
                self.assertRaises(TypeError, stack.push, False)
                self.assertRaises(TypeError, stack.push, 2.0)
                self.assertRaises(IndexError, stack.top)

    def test_random_against_list(self):
        for cls in self.CLASSES:
            with self.subTest(cls=cls.__name__):
                rng = random.Random(16)
                stack, model = cls(), []
                for _ in range(4000):
                    if model and rng.random() < 0.48:
                        self.assertEqual(stack.pop(), model.pop())
                    else:
                        value = rng.randint(-4, 4)
                        stack.push(value)
                        model.append(value)
                    if model:
                        self.assertEqual((stack.top(), stack.getMax()), (model[-1], max(model)))


class PopMaxStackTests(unittest.TestCase):
    def test_example_trace(self):
        stack = PopMaxStack()
        for value in (5, 1, 5):
            stack.push(value)
        self.assertEqual(stack.popMax(), 5)
        self.assertEqual((stack.top(), stack.peekMax()), (1, 5))
        self.assertEqual(stack.popMax(), 5)
        self.assertEqual((stack.top(), stack.peekMax(), len(stack)), (1, 1, 1))

    def test_tie_removes_copy_nearest_the_top(self):
        stack = PopMaxStack()
        for value in (9, 1, 9, 2):
            stack.push(value)
        self.assertEqual(stack.popMax(), 9)
        # The remaining order from the top is 2, 1, 9.
        self.assertEqual([stack.pop() for _ in range(3)], [2, 1, 9])

    def test_empty(self):
        stack = PopMaxStack()
        self.assertRaises(IndexError, stack.popMax)
        self.assertRaises(IndexError, stack.peekMax)
        stack.push(3)
        stack.popMax()
        self.assertRaises(IndexError, stack.pop)
        self.assertRaises(IndexError, stack.popMax)
        self.assertEqual(len(stack), 0)

    def test_random_against_list(self):
        rng = random.Random(17)
        for push_share in (0.35, 0.5, 0.65):
            stack, model = PopMaxStack(), []
            for _ in range(4000):
                roll = rng.random()
                if not model or roll < push_share:
                    value = rng.randint(-5, 5)
                    stack.push(value)
                    model.append(value)
                elif roll < (1 + push_share) / 2:
                    self.assertEqual(stack.pop(), model.pop())
                else:
                    self.assertEqual(stack.popMax(), brute_pop_max(model))
                self.assertEqual(len(stack), len(model))
                if model:
                    self.assertEqual((stack.top(), stack.peekMax()), (model[-1], max(model)))


class MedianFinderTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(running_medians([1, 2, 3]), [1.0, 1.5, 2.0])
        self.assertEqual(running_medians_json('{"nums":[1,2,3]}'), "[1.0,1.5,2.0]")

    def test_five_value_trace(self):
        self.assertEqual(running_medians([5, 2, 8, 2, -1]), [5.0, 3.5, 5.0, 3.5, 2.0])

    def test_orders_and_duplicates(self):
        self.assertEqual(running_medians([3, 2, 1]), [3.0, 2.5, 2.0])
        self.assertEqual(running_medians([4, 4, 4, 4]), [4.0] * 4)
        self.assertEqual(running_medians([-1, -2]), [-1.0, -1.5])
        self.assertEqual(running_medians([]), [])

    def test_limits(self):
        big = 10**9
        self.assertEqual(running_medians([big, big - 1, -big]), [1e9, 999999999.5, 999999999.0])

    def test_returns_float_and_query_does_not_change_state(self):
        finder = MedianFinder()
        finder.addNum(7)
        self.assertIsInstance(finder.findMedian(), float)
        self.assertEqual([finder.findMedian() for _ in range(3)], [7.0] * 3)

    def test_empty_and_bad_values(self):
        finder = MedianFinder()
        self.assertRaises(ValueError, finder.findMedian)
        for bad in (True, 1.0, "3", None):
            self.assertRaises(TypeError, finder.addNum, bad)
        self.assertRaises(ValueError, finder.findMedian)

    def test_random_against_sorting(self):
        rng = random.Random(18)
        for _ in range(300):
            spread = rng.choice((1, 5, 10**9))
            nums = [rng.randint(-spread, spread) for _ in range(rng.randint(1, 40))]
            expected = [brute_median(nums[: i + 1]) for i in range(len(nums))]
            self.assertEqual(running_medians(nums), expected)

    def test_largest_practice_size(self):
        rng = random.Random(19)
        nums = [rng.randint(-(10**9), 10**9) for _ in range(200_000)]
        start = time.perf_counter()
        medians = running_medians(nums)
        self.assertLess(time.perf_counter() - start, 4)
        self.assertEqual(medians[-1], brute_median(nums))


class RemovableMedianTests(unittest.TestCase):
    def test_remove_from_each_half(self):
        box = RemovableMedian()
        for value in (1, 2, 3, 4):
            box.add(value)
        self.assertEqual(box.findMedian(), 2.5)
        box.remove(1)
        self.assertEqual(box.findMedian(), 3.0)
        box.remove(4)
        self.assertEqual(box.findMedian(), 2.5)
        box.remove(2)
        self.assertEqual((box.findMedian(), len(box)), (3.0, 1))

    def test_buried_value_is_not_counted_later(self):
        box = RemovableMedian()
        for value in (1, 2, 3, 4, 5):
            box.add(value)
        box.remove(1)  # it sits below the top of the lower half
        self.assertEqual(box.findMedian(), 3.5)
        box.add(1)
        self.assertEqual(box.findMedian(), 3.0)

    def test_missing_value_and_empty(self):
        box = RemovableMedian()
        self.assertRaises(ValueError, box.findMedian)
        self.assertRaises(ValueError, box.remove, 1)
        box.add(1)
        self.assertRaises(ValueError, box.remove, 2)
        self.assertEqual(box.findMedian(), 1.0)
        box.remove(1)
        self.assertRaises(ValueError, box.remove, 1)
        self.assertRaises(ValueError, box.findMedian)
        self.assertRaises(TypeError, box.add, True)
        self.assertRaises(TypeError, box.remove, 1.0)

    def test_random_against_list(self):
        rng = random.Random(20)
        for spread in (2, 6, 1000):
            for add_share in (0.4, 0.55):
                box, model = RemovableMedian(), []
                for _ in range(2500):
                    if not model or rng.random() < add_share:
                        value = rng.randint(-spread, spread)
                        box.add(value)
                        model.append(value)
                    else:
                        value = model.pop(rng.randrange(len(model)))
                        box.remove(value)
                    self.assertEqual(len(box), len(model))
                    if model:
                        self.assertEqual(box.findMedian(), brute_median(model))


class MedianMaxStackTests(unittest.TestCase):
    def test_example_trace(self):
        stack = MedianMaxStack()
        for value in (4, 9, 2):
            stack.push(value)
        self.assertEqual((stack.top(), stack.getMax(), stack.findMedian()), (2, 9, 4.0))
        self.assertEqual(stack.popMax(), 9)
        self.assertEqual((stack.top(), stack.getMax(), stack.findMedian()), (2, 4, 3.0))
        self.assertEqual(stack.pop(), 2)
        self.assertEqual(stack.findMedian(), 4.0)

    def test_empty(self):
        stack = MedianMaxStack()
        self.assertRaises(ValueError, stack.findMedian)
        self.assertRaises(IndexError, stack.popMax)
        stack.push(1)
        stack.pop()
        self.assertRaises(ValueError, stack.findMedian)

    def test_random_against_list(self):
        rng = random.Random(21)
        stack, model = MedianMaxStack(), []
        for _ in range(6000):
            roll = rng.random()
            if not model or roll < 0.5:
                value = rng.randint(-8, 8)
                stack.push(value)
                model.append(value)
            elif roll < 0.75:
                self.assertEqual(stack.pop(), model.pop())
            else:
                self.assertEqual(stack.popMax(), brute_pop_max(model))
            if model:
                got = (stack.top(), stack.getMax(), stack.findMedian())
                self.assertEqual(got, (model[-1], max(model), brute_median(model)))


class MemoryTests(unittest.TestCase):
    def assert_small_after(self, build, churn):
        """Run churn many times and check that removed values do not stay in memory."""
        tracemalloc.start()
        try:
            box = build()
            before = tracemalloc.get_traced_memory()[0]
            for _ in range(20_000):
                churn(box)
            self.assertLess(tracemalloc.get_traced_memory()[0] - before, 200_000)
        finally:
            tracemalloc.stop()

    def test_pop_max_stack(self):
        def build():
            stack = PopMaxStack()
            stack.push(1)
            return stack

        def churn(stack):
            stack.push(0)  # always hidden below the maximum in the heap
            stack.pop()

        self.assert_small_after(build, churn)

    def test_removable_median(self):
        def build():
            box = RemovableMedian()
            for value in (4, 5, 6):
                box.add(value)
            return box

        def churn(box):
            box.add(0)
            box.remove(0)
            box.add(9)
            box.remove(9)

        self.assert_small_after(build, churn)


class BoundedMedianTests(unittest.TestCase):
    def test_both_ends_of_the_range(self):
        box = BoundedMedian()
        box.add(0)
        self.assertEqual(box.findMedian(), 0.0)
        box.add(100)
        self.assertEqual(box.findMedian(), 50.0)
        box.add(100)
        self.assertEqual(box.findMedian(), 100.0)
        box.remove(100)
        self.assertEqual(box.findMedian(), 50.0)

    def test_out_of_range_changes_nothing(self):
        box = BoundedMedian()
        for bad in (-1, 101, -101):
            self.assertRaises(ValueError, box.add, bad)
            self.assertRaises(ValueError, box.remove, bad)
        self.assertRaises(ValueError, box.findMedian)
        self.assertRaises(ValueError, box.remove, 5)
        self.assertRaises(TypeError, box.add, True)
        self.assertRaises(ValueError, BoundedMedian, 3, 2)

    def test_random_against_sorting(self):
        rng = random.Random(22)
        for low, high in ((0, 100), (-3, 3), (7, 7)):
            box, model = BoundedMedian(low, high), []
            for _ in range(1500):
                if model and rng.random() < 0.45:
                    box.remove(model.pop(rng.randrange(len(model))))
                else:
                    value = rng.randint(low, high)
                    box.add(value)
                    model.append(value)
                if model:
                    self.assertEqual(box.findMedian(), brute_median(model))


class ReservoirQuantileTests(unittest.TestCase):
    def test_exact_while_everything_fits(self):
        sketch = ReservoirQuantile(5, seed=1)
        for value in (50, 10, 40, 20, 30):
            sketch.add(value)
        got = [sketch.quantile(q) for q in (0, 0.2, 0.21, 0.5, 1)]
        self.assertEqual(got, [10, 10, 20, 30, 50])

    def test_validation(self):
        self.assertRaises(ValueError, ReservoirQuantile, 0)
        self.assertRaises(ValueError, ReservoirQuantile, -1)
        sketch = ReservoirQuantile(3)
        self.assertRaises(ValueError, sketch.quantile, 0.5)
        sketch.add(1)
        for bad in (-0.1, 1.1, float("nan")):
            self.assertRaises(ValueError, sketch.quantile, bad)
        self.assertRaises(TypeError, sketch.add, 0.5)

    def test_sorted_stream_is_close(self):
        # A sorted stream is a hard order for a sampler that favors early or late values.
        sketch = ReservoirQuantile(2000, seed=23)
        for value in range(50_000):
            sketch.add(value)
        for fraction in (0.1, 0.5, 0.9):
            self.assertAlmostEqual(sketch.quantile(fraction) / 50_000, fraction, delta=0.05)

    def test_every_position_is_equally_likely(self):
        hits = [0] * 5
        for seed in range(6000):
            sketch = ReservoirQuantile(1, seed=seed)
            for value in range(5):
                sketch.add(value)
            hits[sketch.quantile(0.5)] += 1
        for count in hits:
            self.assertAlmostEqual(count / 6000, 0.2, delta=0.03)


class PublishedMedianTests(unittest.TestCase):
    def test_single_thread(self):
        shared = PublishedMedian()
        self.assertEqual(shared.snapshot(), (0, None))
        self.assertRaises(ValueError, shared.findMedian)
        shared.addNum(0)
        self.assertEqual((shared.findMedian(), shared.snapshot()), (0.0, (1, 0.0)))

    def test_readers_see_matching_pairs(self):
        # Four writers add only the value 6, so each valid pair has median 6.0.
        shared = PublishedMedian()
        shared.addNum(6)
        done = threading.Event()
        problems = []

        def write():
            for _ in range(2000):
                shared.addNum(6)

        def read():
            last = 0
            while not done.is_set():
                count, median = shared.snapshot()
                if median != 6.0 or count < last:
                    problems.append((count, median))
                last = count

        writers = [threading.Thread(target=write) for _ in range(4)]
        readers = [threading.Thread(target=read) for _ in range(2)]
        for thread in writers + readers:
            thread.start()
        for thread in writers:
            thread.join()
        done.set()
        for thread in readers:
            thread.join()
        self.assertEqual(problems, [])
        self.assertEqual(shared.snapshot(), (8001, 6.0))

    def test_shard_medians_do_not_determine_the_answer(self):
        # Both splits have shard sizes 3 and 3 and shard medians 2 and 4.
        first, second = ([1, 2, 100], [3, 4, 5]), ([2, 2, 2], [4, 4, 4])
        for shards in (first, second):
            self.assertEqual([running_medians(shard)[-1] for shard in shards], [2.0, 4.0])
        self.assertEqual(running_medians(first[0] + first[1])[-1], 3.5)
        self.assertEqual(running_medians(second[0] + second[1])[-1], 3.0)


class AdversarialTests(unittest.TestCase):
    def test_removed_nodes_do_not_keep_each_other_alive(self):
        # The value -10**9 is dead but stays deep in the heap. If removed nodes kept their
        # links, it would hold every node that popMax removes below.
        for cls in (PopMaxStack, MedianMaxStack):
            with self.subTest(cls=cls.__name__):
                stack = cls()
                stack.push(10**6)
                stack.push(-(10**9))
                stack.pop()
                tracemalloc.start()
                try:
                    for step in range(1, 20_001):
                        stack.push(10**6 - step)
                        self.assertEqual(stack.popMax(), 10**6 - step + 1)
                    self.assertLess(tracemalloc.get_traced_memory()[0], 200_000)
                finally:
                    tracemalloc.stop()
                self.assertEqual((stack.top(), stack.getMax()), (10**6 - 20_000,) * 2)

    def test_quantile_rank_is_not_shifted_by_float_error(self):
        sketch = ReservoirQuantile(100)
        for value in range(1, 101):
            sketch.add(value)
        got = [sketch.quantile(percent / 100) for percent in range(101)]
        self.assertEqual(got, [1] + list(range(1, 101)))

    def test_copies_of_one_value_in_both_halves(self):
        box = RemovableMedian()
        for value in (5, 5, 5, 5, 1, 9):
            box.add(value)
        for expected in (5.0, 5.0, 5.0):
            box.remove(5)
            self.assertEqual(box.findMedian(), expected)
        box.remove(5)
        self.assertEqual((box.findMedian(), len(box)), (5.0, 2))
        box.remove(9)
        self.assertEqual(box.findMedian(), 1.0)
        self.assertRaises(ValueError, box.remove, 5)

    def test_pop_max_in_the_middle_then_plain_pops(self):
        stack = PopMaxStack()
        for value in (1, 7, 2, 7, 3):
            stack.push(value)
        self.assertEqual([stack.popMax(), stack.popMax()], [7, 7])
        self.assertEqual([stack.pop() for _ in range(3)], [3, 2, 1])
        stack.push(-4)
        self.assertEqual((stack.top(), stack.peekMax(), len(stack)), (-4, -4, 1))


if __name__ == "__main__":
    unittest.main()
