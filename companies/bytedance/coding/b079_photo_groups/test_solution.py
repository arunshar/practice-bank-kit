"""Tests for b079. The source gives no example, so every matrix here is our own."""
import copy
import random
import unittest

from solution import (
    PhotoGroups,
    count_groups_from_pairs,
    count_photo_groups,
    count_photo_groups_union_find,
    group_counts_at_thresholds,
    list_photo_groups,
)

FIVE_PHOTOS = [
    [1, 0, 0, 1, 0],
    [0, 1, 1, 0, 0],
    [0, 1, 1, 0, 0],
    [1, 0, 0, 1, 1],
    [0, 0, 0, 1, 1],
]

# (matrix, groups)
EXAMPLES = [
    (FIVE_PHOTOS, [[0, 3, 4], [1, 2]]),
    ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[0], [1], [2]]),
    ([[1, 1, 1], [1, 1, 1], [1, 1, 1]], [[0, 1, 2]]),
    ([[0, 1], [1, 0]], [[0, 1]]),
    ([[0]], [[0]]),
    ([[1]], [[0]]),
    ([], []),
]

SCORES = [
    [1.0, 0.9, 0.2, 0.1],
    [0.9, 1.0, 0.6, 0.3],
    [0.2, 0.6, 1.0, 0.8],
    [0.1, 0.3, 0.8, 1.0],
]

COUNTERS = (count_photo_groups, count_photo_groups_union_find)


def matrix_of(n, pairs, diagonal=1):
    m = [[diagonal if i == j else 0 for j in range(n)] for i in range(n)]
    for a, b in pairs:
        m[a][b] = m[b][a] = 1
    return m


def brute_groups(matrix):
    """Warshall's transitive closure in O(n^3). Equal rows mean equal groups."""
    n = len(matrix)
    reach = [[bool(matrix[i][j]) or i == j for j in range(n)] for i in range(n)]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if reach[i][k] and reach[k][j]:
                    reach[i][j] = True
    groups = {tuple(j for j in range(n) if row[j]) for row in reach}
    return sorted(list(group) for group in groups)


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for matrix, groups in EXAMPLES:
            self.assertEqual(brute_groups(matrix), groups)
            for counter in COUNTERS:
                with self.subTest(matrix=matrix, counter=counter.__name__):
                    self.assertEqual(counter(matrix), len(groups))

    def test_first_and_last_photo_linked(self):
        for counter in COUNTERS:
            self.assertEqual(counter(matrix_of(4, [(0, 3)])), 3)
            self.assertEqual(counter(matrix_of(4, [(2, 3)])), 3)

    def test_chain_that_goes_back_to_smaller_indices(self):
        # 0-4, 4-1, 1-3, 3-2: the search must return to earlier photos.
        matrix = matrix_of(5, [(0, 4), (4, 1), (1, 3), (3, 2)])
        for counter in COUNTERS:
            self.assertEqual(counter(matrix), 1)

    def test_two_large_groups_joined_by_the_last_photo(self):
        left = [(i, j) for i in range(4) for j in range(i)]
        right = [(i, j) for i in range(4, 8) for j in range(4, i)]
        for counter in COUNTERS:
            self.assertEqual(counter(matrix_of(9, left + right)), 3)
            self.assertEqual(counter(matrix_of(9, left + right + [(8, 0)])), 2)
            self.assertEqual(counter(matrix_of(9, left + right + [(8, 0), (8, 7)])), 1)

    def test_cycle_is_counted_once(self):
        matrix = matrix_of(5, [(0, 1), (1, 2), (2, 0)])
        for counter in COUNTERS:
            self.assertEqual(counter(matrix), 3)

    def test_diagonal_is_ignored(self):
        pairs = [(0, 2), (2, 3)]
        mixed = matrix_of(5, pairs)
        mixed[1][1] = mixed[3][3] = 0
        for matrix in (matrix_of(5, pairs, 0), matrix_of(5, pairs, 1), mixed):
            for counter in COUNTERS:
                self.assertEqual(counter(matrix), 3)
            self.assertEqual(list_photo_groups(matrix), [[0, 2, 3], [1], [4]])

    def test_input_is_not_changed(self):
        for function in COUNTERS + (list_photo_groups,):
            matrix = copy.deepcopy(FIVE_PHOTOS)
            function(matrix)
            self.assertEqual(matrix, FIVE_PHOTOS)

    def test_chain_longer_than_the_recursion_limit(self):
        n = 1200
        matrix = matrix_of(n, [(i, i + 1) for i in range(n - 1)])
        for counter in COUNTERS:
            self.assertEqual(counter(matrix), 1)
        self.assertEqual(list_photo_groups(matrix), [list(range(n))])

    def test_bad_matrices(self):
        bad = [
            [[1, 0]],                    # not square
            [[1, 0], [0]],               # ragged
            [[1], [0, 1]],               # ragged, short first row
            [[]],                        # one row and no columns
            [[1, 1], [0, 1]],            # not symmetric
            [[1, 0], [1, 1]],            # not symmetric the other way
            [[1, 2], [2, 1]],            # not 0 or 1
            [[1, -1], [-1, 1]],
            [[2]],                       # the diagonal is checked too
            [[1, True], [True, 1]],
            [[1, 1.0], [1.0, 1]],
            [["1", "0"], ["0", "1"]],
            [[1, None], [None, 1]],
        ]
        for matrix in bad:
            for function in COUNTERS + (list_photo_groups,):
                with self.subTest(matrix=matrix, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(matrix)

    def test_random_against_closure(self):
        rng = random.Random(79)
        for _ in range(500):
            n = rng.randint(0, 9)
            chance = rng.choice([0.0, 0.1, 0.2, 0.35, 1.0])
            pairs = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < chance]
            matrix = matrix_of(n, pairs, rng.randint(0, 1))
            expected = brute_groups(matrix)
            for counter in COUNTERS:
                self.assertEqual(counter(matrix), len(expected))
            self.assertEqual(list_photo_groups(matrix), expected)
            shuffled = [pair if rng.random() < 0.5 else pair[::-1] for pair in pairs * 2]
            rng.shuffle(shuffled)
            self.assertEqual(count_groups_from_pairs(n, shuffled), len(expected))


class ListTests(unittest.TestCase):
    def test_examples(self):
        for matrix, groups in EXAMPLES:
            self.assertEqual(list_photo_groups(matrix), groups)


class PairTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(count_groups_from_pairs(5, [(0, 3), (2, 1), (4, 3)]), 2)
        self.assertEqual(count_groups_from_pairs(5, iter([(0, 3), (3, 0), (0, 3)])), 4)
        self.assertEqual(count_groups_from_pairs(3, [(1, 1)]), 3)
        self.assertEqual(count_groups_from_pairs(3, []), 3)
        self.assertEqual(count_groups_from_pairs(0, []), 0)

    def test_bad_input(self):
        for pair in [(0, 3), (3, 0), (-1, 0), (0, -1), (True, 2), (0, 1.0), ("0", 1), (0, 1, 2), (0,)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                count_groups_from_pairs(3, [pair])
        for n in (-1, 2.0, True, "3", None):
            with self.subTest(n=n), self.assertRaises(ValueError):
                count_groups_from_pairs(n, [])


class OnlineTests(unittest.TestCase):
    def test_example(self):
        album = PhotoGroups(3)
        self.assertEqual(album.count, 3)
        self.assertTrue(album.mark_similar(0, 1))
        self.assertEqual(album.add_photo(), 3)
        self.assertEqual(album.count, 3)
        self.assertTrue(album.mark_similar(3, 1))
        self.assertFalse(album.mark_similar(0, 3))
        self.assertFalse(album.mark_similar(2, 2))
        self.assertEqual(album.count, 2)
        self.assertTrue(album.same_group(0, 3))
        self.assertFalse(album.same_group(0, 2))
        self.assertTrue(album.same_group(2, 2))
        self.assertEqual([album.group_size(p) for p in range(4)], [3, 3, 1, 3])

    def test_starts_empty(self):
        album = PhotoGroups()
        self.assertEqual(album.count, 0)
        with self.assertRaises(ValueError):
            album.group_size(0)
        self.assertEqual(album.add_photo(), 0)
        self.assertEqual(album.count, 1)

    def test_bad_index_changes_nothing(self):
        album = PhotoGroups(2)
        for bad in (-1, 2, True, 0.0, None):
            for call in (
                lambda: album.mark_similar(0, bad),
                lambda: album.mark_similar(bad, 0),
                lambda: album.same_group(0, bad),
                lambda: album.group_size(bad),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    call()
        self.assertEqual(album.count, 2)

    def test_random_against_closure_after_every_step(self):
        rng = random.Random(790)
        for _ in range(60):
            n = rng.randint(1, 3)
            album, pairs = PhotoGroups(n), []
            for _ in range(12):
                if rng.random() < 0.4:
                    self.assertEqual(album.add_photo(), n)
                    n += 1
                else:
                    a, b = rng.randrange(n), rng.randrange(n)
                    pairs.append((a, b))
                    before = album.count
                    joined = album.mark_similar(a, b)
                    self.assertEqual(joined, album.count == before - 1)
                groups = brute_groups(matrix_of(n, pairs))
                self.assertEqual(album.count, len(groups))
                for group in groups:
                    for photo in group:
                        self.assertEqual(album.group_size(photo), len(group))
                        self.assertTrue(album.same_group(photo, group[0]))
                        self.assertEqual(album.same_group(photo, groups[0][0]), group is groups[0])


class ThresholdTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            group_counts_at_thresholds(SCORES, [0.95, 0.9, 0.7, 0.6, 0.0]), [4, 3, 2, 1, 1]
        )

    def test_score_equal_to_threshold_links(self):
        scores = [[0, 5], [5, 0]]
        self.assertEqual(group_counts_at_thresholds(scores, [6, 5, 4]), [2, 1, 1])

    def test_small_inputs(self):
        self.assertEqual(group_counts_at_thresholds([], [0.5, 1]), [0, 0])
        self.assertEqual(group_counts_at_thresholds([[0.0]], [0.5]), [1])
        self.assertEqual(group_counts_at_thresholds(SCORES, []), [])

    def test_diagonal_is_ignored(self):
        self.assertEqual(group_counts_at_thresholds([[None, 0.4], [0.4, 9]], [0.5, 0.4]), [2, 1])

    def test_infinite_values_are_ordinary_numbers(self):
        inf = float("inf")
        self.assertEqual(group_counts_at_thresholds([[0, inf], [inf, 0]], [inf, -inf]), [1, 1])
        self.assertEqual(group_counts_at_thresholds(SCORES, [inf, -inf]), [4, 1])

    def test_integers_too_large_for_a_float(self):
        big = 10**400
        self.assertEqual(
            group_counts_at_thresholds([[0, big], [big, 0]], [big + 1, big, 0.5]), [2, 1, 1])
        self.assertEqual(group_counts_at_thresholds(SCORES, [big, -big]), [4, 1])

    def test_all_scores_negative_infinity(self):
        low = float("-inf")
        scores = [[low] * 3 for _ in range(3)]
        self.assertEqual(group_counts_at_thresholds(scores, [low, -1e308, 0]), [1, 3, 3])

    def test_input_is_not_changed(self):
        scores = copy.deepcopy(SCORES)
        group_counts_at_thresholds(scores, [0.5])
        self.assertEqual(scores, SCORES)

    def test_bad_input(self):
        nan = float("nan")
        for scores in ([[1, 0.5]], [[1, 0.5], [0.4, 1]], [[1, nan], [nan, 1]],
                       [[1, "a"], ["a", 1]], [[1, True], [True, 1]], [[1, None], [None, 1]]):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                group_counts_at_thresholds(scores, [0.5])
        for threshold in (nan, "0.5", None, True):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                group_counts_at_thresholds(SCORES, [threshold])

    def test_random_against_closure(self):
        rng = random.Random(7900)
        for _ in range(250):
            n = rng.randint(0, 8)
            scores = [[0] * n for _ in range(n)]
            for i in range(n):
                for j in range(i):
                    scores[i][j] = scores[j][i] = rng.randint(-3, 6)  # many ties
            thresholds = list(range(-4, 8))
            rng.shuffle(thresholds)
            expected = [
                len(brute_groups([[int(value >= t) for value in row] for row in scores]))
                for t in thresholds
            ]
            self.assertEqual(group_counts_at_thresholds(scores, thresholds), expected)


if __name__ == "__main__":
    unittest.main()
