import random
import unittest

from solution import (
    sort_bounded_codes,
    sort_by_frequency,
    sort_by_frequency_then_arrival,
    sort_most_frequent_first,
)


def brute_force(codes, comes_before):
    """Selection sort that recounts frequencies with list.count every time."""
    remaining = list(codes)
    result = []
    while remaining:
        best = remaining[0]
        for code in remaining[1:]:
            if comes_before(codes, code, best):
                best = code
        remaining.remove(best)
        result.append(best)
    return result


def rare_then_small(codes, a, b):
    fa, fb = codes.count(a), codes.count(b)
    return fa < fb or (fa == fb and a < b)


def common_then_small(codes, a, b):
    fa, fb = codes.count(a), codes.count(b)
    return fa > fb or (fa == fb and a < b)


def rare_then_early(codes, a, b):
    fa, fb = codes.count(a), codes.count(b)
    return fa < fb or (fa == fb and codes.index(a) < codes.index(b))


class BaseProblem(unittest.TestCase):
    def test_question_examples(self):
        cases = [
            ([500, 404, 500, 403, 404, 500], [403, 404, 404, 500, 500, 500]),
            ([8, 5, 8, 5, 2], [2, 5, 5, 8, 8]),
            ([1, 1, 1, 9, 9, 7], [7, 9, 9, 1, 1, 1]),
            ([3, -1, 2], [-1, 2, 3]),
            ([], []),
        ]
        for codes, expected in cases:
            with self.subTest(codes=codes):
                self.assertEqual(sort_by_frequency(codes), expected)

    def test_single_and_all_equal(self):
        self.assertEqual(sort_by_frequency([42]), [42])
        self.assertEqual(sort_by_frequency([7, 7, 7]), [7, 7, 7])

    def test_ties_with_negative_codes(self):
        self.assertEqual(sort_by_frequency([3, -5, 3, -5, 0]), [0, -5, -5, 3, 3])

    def test_values_compare_as_numbers(self):
        self.assertEqual(sort_by_frequency([10, 9, 100]), [9, 10, 100])

    def test_very_large_values(self):
        big = 2**63
        self.assertEqual(sort_by_frequency([big, -big, big]), [-big, big, big])

    def test_codes_that_look_like_counts(self):
        # Code 1 occurs 3 times, code 3 once, and codes 0 and 2 twice.
        self.assertEqual(
            sort_by_frequency([1, 2, 0, 1, 3, 2, 0, 1]), [3, 0, 0, 2, 2, 1, 1, 1]
        )

    def test_input_is_unchanged(self):
        codes = [2, 1, 2]
        result = sort_by_frequency(codes)
        self.assertEqual(codes, [2, 1, 2])
        self.assertIsNot(result, codes)

    def test_large_input(self):
        # Code c occurs c times, so the output is already grouped by value.
        expected = [c for c in range(1, 601) for _ in range(c)]
        codes = expected[:]
        random.Random(1).shuffle(codes)
        self.assertEqual(sort_by_frequency(codes), expected)

    def test_random_against_brute_force(self):
        rng = random.Random(112)
        for _ in range(500):
            codes = [rng.randint(-4, 4) for _ in range(rng.randint(0, 14))]
            with self.subTest(codes=codes):
                self.assertEqual(
                    sort_by_frequency(codes), brute_force(codes, rare_then_small)
                )


class MostFrequentFirst(unittest.TestCase):
    def test_ties_still_prefer_the_smaller_code(self):
        self.assertEqual(
            sort_most_frequent_first([8, 5, 8, 5, 2, 1]), [5, 5, 8, 8, 1, 2]
        )

    def test_empty(self):
        self.assertEqual(sort_most_frequent_first([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(113)
        for _ in range(300):
            codes = [rng.randint(-4, 4) for _ in range(rng.randint(0, 14))]
            with self.subTest(codes=codes):
                self.assertEqual(
                    sort_most_frequent_first(codes),
                    brute_force(codes, common_then_small),
                )


class TiesByArrival(unittest.TestCase):
    def test_tied_codes_stay_grouped(self):
        self.assertEqual(
            sort_by_frequency_then_arrival([8, 5, 8, 5, 2]), [2, 8, 8, 5, 5]
        )

    def test_first_occurrence_decides(self):
        # Code 9 starts first, although code 4 finishes first.
        self.assertEqual(
            sort_by_frequency_then_arrival([9, 4, 4, 9]), [9, 9, 4, 4]
        )

    def test_interleaved_ties_with_zero_and_negatives(self):
        self.assertEqual(
            sort_by_frequency_then_arrival([0, -1, 5, 5, -1, 0, -9]),
            [-9, 0, 0, -1, -1, 5, 5],
        )

    def test_empty(self):
        self.assertEqual(sort_by_frequency_then_arrival([]), [])

    def test_random_against_brute_force(self):
        rng = random.Random(114)
        for _ in range(300):
            codes = [rng.randint(-4, 4) for _ in range(rng.randint(0, 14))]
            with self.subTest(codes=codes):
                self.assertEqual(
                    sort_by_frequency_then_arrival(codes),
                    brute_force(codes, rare_then_early),
                )


class BoundedCodes(unittest.TestCase):
    def test_both_ends_of_the_range(self):
        self.assertEqual(sort_bounded_codes([5, 0, 5, 0, 3], 5), [3, 0, 0, 5, 5])

    def test_empty_and_zero_range(self):
        self.assertEqual(sort_bounded_codes([], 4), [])
        self.assertEqual(sort_bounded_codes([], 0), [])
        self.assertEqual(sort_bounded_codes([0, 0], 0), [0, 0])

    def test_one_code_fills_the_list(self):
        # The highest frequency equals n and is larger than max_code.
        self.assertEqual(sort_bounded_codes([1] * 9, 1), [1] * 9)
        self.assertEqual(sort_bounded_codes([1000], 1000), [1000])

    def test_out_of_range_codes_are_rejected(self):
        for codes, max_code in [([-1], 5), ([6], 5), ([1, 2, -3], 5), ([1], 0)]:
            with self.subTest(codes=codes, max_code=max_code):
                with self.assertRaises(ValueError):
                    sort_bounded_codes(codes, max_code)

    def test_negative_max_code_is_rejected(self):
        with self.assertRaises(ValueError):
            sort_bounded_codes([], -1)

    def test_input_is_unchanged(self):
        codes = [2, 1, 2]
        sort_bounded_codes(codes, 2)
        self.assertEqual(codes, [2, 1, 2])

    def test_random_against_brute_force(self):
        rng = random.Random(115)
        for _ in range(300):
            max_code = rng.randint(0, 7)
            codes = [rng.randint(0, max_code) for _ in range(rng.randint(0, 14))]
            with self.subTest(codes=codes, max_code=max_code):
                self.assertEqual(
                    sort_bounded_codes(codes, max_code),
                    brute_force(codes, rare_then_small),
                )


if __name__ == "__main__":
    unittest.main()
