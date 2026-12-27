import random
import unittest

from solution import (
    SharedDigitCounter,
    largest_group_any_length,
    largest_linked_group,
    largest_pairwise_group,
    largest_shared_digit_group,
    shared_digit_group_members,
)

SOURCE_1 = [52, 25, 55, 11, 34]
SOURCE_2 = [11, 21, 31, 41, 16, 17, 18, 34, 57]


def subsets(numbers):
    for mask in range(1 << len(numbers)):
        yield [x for i, x in enumerate(numbers) if mask >> i & 1]


def brute_common(numbers):
    """Try every subset and intersect the digits of its members."""
    best = 0
    for group in subsets(numbers):
        if group and set.intersection(*(set(str(x)) for x in group)):
            best = max(best, len(group))
    return best


def brute_pairwise(numbers):
    return max(
        len(group)
        for group in subsets(numbers)
        if all(set(str(a)) & set(str(b)) for a in group for b in group)
    )


def brute_linked(numbers):
    """Flood fill over numbers, without looking at digits as nodes."""
    left, best = list(numbers), 0
    while left:
        todo, size = [left.pop()], 0
        while todo:
            current = todo.pop()
            size += 1
            near = [x for x in left if set(str(x)) & set(str(current))]
            for x in near:
                left.remove(x)
            todo += near
        best = max(best, size)
    return best


def random_numbers(rng, longest):
    # A small digit set makes ties and shared digits common.
    digits = rng.sample(range(10), rng.randint(2, 10))
    pool = [x for x in range(10, 100) if {x // 10, x % 10} <= set(digits)]
    return rng.choices(pool, k=rng.randint(0, longest))


class BaseTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(largest_shared_digit_group(SOURCE_1), 3)
        self.assertEqual(largest_shared_digit_group(SOURCE_2), 7)

    def test_source_warning_about_chains(self):
        self.assertEqual(largest_shared_digit_group([12, 23, 34]), 2)

    def test_edges(self):
        self.assertEqual(largest_shared_digit_group([]), 0)
        self.assertEqual(largest_shared_digit_group([55]), 1)
        self.assertEqual(largest_shared_digit_group([12, 34, 56]), 1)
        self.assertEqual(largest_shared_digit_group([10, 20, 30]), 3)
        self.assertEqual(largest_shared_digit_group([77] * 100), 100)
        self.assertEqual(largest_shared_digit_group(list(range(10, 100))), 18)

    def test_bad_input(self):
        for bad in (9, 100, 0, -12, True, 12.0, "12"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_shared_digit_group([12, bad])

    def test_random_against_all_subsets(self):
        rng = random.Random(116)
        for _ in range(400):
            numbers = random_numbers(rng, 9)
            expected = brute_common(numbers)
            self.assertEqual(largest_shared_digit_group(numbers), expected, numbers)
            self.assertEqual(largest_group_any_length(numbers), expected, numbers)


class MemberTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(shared_digit_group_members(SOURCE_1), (5, [52, 25, 55]))
        self.assertEqual(shared_digit_group_members([34, 12]), (1, [12]))
        self.assertEqual(shared_digit_group_members([]), (None, []))

    def test_random(self):
        rng = random.Random(3)
        for _ in range(500):
            numbers = random_numbers(rng, 30)
            digit, group = shared_digit_group_members(numbers)
            self.assertEqual(len(group), largest_shared_digit_group(numbers))
            if numbers:
                self.assertEqual(group, [x for x in numbers if str(digit) in str(x)])


class AnyLengthTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(largest_group_any_length([0, 100, 7]), 2)
        self.assertEqual(largest_group_any_length([1, 21, 3331, 4]), 3)
        self.assertEqual(largest_group_any_length([]), 0)
        with self.assertRaises(ValueError):
            largest_group_any_length([-1])

    def test_random_against_all_subsets(self):
        rng = random.Random(4)
        for _ in range(200):
            numbers = [
                rng.randrange(10 ** rng.randint(1, 5)) for _ in range(rng.randint(0, 8))
            ]
            self.assertEqual(largest_group_any_length(numbers), brute_common(numbers))


class OtherReadingTests(unittest.TestCase):
    def test_three_readings_differ(self):
        self.assertEqual(largest_shared_digit_group([12, 23, 13]), 2)
        self.assertEqual(largest_pairwise_group([12, 23, 13]), 3)
        self.assertEqual(largest_pairwise_group([12, 23, 34]), 2)
        self.assertEqual(largest_linked_group([12, 23, 34]), 3)

    def test_union_find_is_wrong_on_the_second_source_example(self):
        self.assertEqual(largest_linked_group(SOURCE_2), 9)
        self.assertEqual(largest_shared_digit_group(SOURCE_2), 7)

    def test_empty(self):
        self.assertEqual(largest_pairwise_group([]), 0)
        self.assertEqual(largest_linked_group([]), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(300):
            numbers = random_numbers(rng, 9)
            self.assertEqual(
                largest_pairwise_group(numbers), brute_pairwise(numbers), numbers
            )
            self.assertEqual(
                largest_linked_group(numbers), brute_linked(numbers), numbers
            )


class CounterTests(unittest.TestCase):
    def test_remove_absent(self):
        counter = SharedDigitCounter([12])
        with self.assertRaises(KeyError):
            counter.remove(21)
        counter.remove(12)
        with self.assertRaises(KeyError):
            counter.remove(12)
        self.assertEqual(counter.largest(), 0)

    def test_random_operations(self):
        rng = random.Random(9)
        for _ in range(50):
            counter, model = SharedDigitCounter(), []
            for _ in range(80):
                if model and rng.random() < 0.45:
                    counter.remove(model.pop(rng.randrange(len(model))))
                else:
                    model.append(rng.randint(10, 99))
                    counter.add(model[-1])
                expected = max(sum(str(d) in str(x) for x in model) for d in range(10))
                self.assertEqual(counter.largest(), expected)


if __name__ == "__main__":
    unittest.main()
