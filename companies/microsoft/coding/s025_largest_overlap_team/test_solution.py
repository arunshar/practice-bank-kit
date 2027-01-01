import random
import unittest

from solution import (
    getMaximumTeamSize,
    largest_common_moment_team_size,
    largest_team,
    largest_team_size_min_shared,
)

# The three reported examples.
SOURCE_1 = ([1, 6, 4, 3, 1], [2, 7, 5, 8, 2])
SOURCE_2 = ([2, 5, 6, 8], [5, 6, 10, 9])
SOURCE_3 = ([1, 2, 8, 8, 10], [4, 8, 12, 9, 11])

CHAIN = ([1, 3, 6, 10], [4, 7, 11, 13])
TOUCHING = ([1, 3, 5], [3, 5, 8])
LONG_DAY = ([1, 1, 4, 7, 10], [20, 2, 5, 8, 11])
APART = ([1, 4, 7], [2, 5, 8])
SHARED = ([0, 8, 9, 2], [10, 14, 20, 5])


def brute_teams(starts, ends, min_shared=0):
    """List the members for each core by checking every pair."""
    n = len(starts)
    return [
        [
            j
            for j in range(n)
            if j == i or min(ends[i], ends[j]) - max(starts[i], starts[j]) >= min_shared
        ]
        for i in range(n)
    ]


def brute_common(starts, ends):
    """Try every integer moment. Integer windows that meet share one."""
    if not starts:
        return 0
    return max(
        sum(s <= t <= e for s, e in zip(starts, ends))
        for t in range(min(starts), max(ends) + 1)
    )


def random_windows(rng, max_n, span, max_len):
    starts = [rng.randint(-span, span) for _ in range(rng.randint(0, max_n))]
    return starts, [s + rng.randint(0, max_len) for s in starts]


class BaseProblem(unittest.TestCase):
    def test_source_examples(self):
        for windows, want in ((SOURCE_1, 3), (SOURCE_2, 3), (SOURCE_3, 4)):
            with self.subTest(windows=windows):
                self.assertEqual(getMaximumTeamSize(*windows), want)

    def test_reported_parameter_names(self):
        starts, ends = SOURCE_2
        self.assertEqual(getMaximumTeamSize(startTime=starts, endTime=ends), 3)

    def test_examples(self):
        for windows, want in ((CHAIN, 3), (TOUCHING, 3), (LONG_DAY, 5), (APART, 1), (([], []), 0)):
            with self.subTest(windows=windows):
                self.assertEqual(getMaximumTeamSize(*windows), want)

    def test_single_employee(self):
        self.assertEqual(getMaximumTeamSize([5], [9]), 1)
        self.assertEqual(getMaximumTeamSize([5], [5]), 1)

    def test_touching_counts_and_a_gap_of_one_does_not(self):
        self.assertEqual(getMaximumTeamSize([1, 3], [3, 5]), 2)
        self.assertEqual(getMaximumTeamSize([1, 4], [3, 5]), 1)

    def test_zero_length_windows(self):
        self.assertEqual(getMaximumTeamSize([4, 4], [4, 9]), 2)
        self.assertEqual(getMaximumTeamSize([4, 2], [4, 6]), 2)
        self.assertEqual(getMaximumTeamSize([4, 4, 4], [4, 4, 4]), 3)
        self.assertEqual(getMaximumTeamSize([4, 5], [4, 5]), 1)

    def test_duplicates_are_different_people(self):
        self.assertEqual(getMaximumTeamSize([2, 2, 2, 9], [6, 6, 6, 10]), 3)

    def test_negative_and_huge_times(self):
        big = 10**30
        self.assertEqual(getMaximumTeamSize([-big, -5, big], [-5, big, big + 1]), 3)

    def test_many_ties_at_both_ends_of_the_core(self):
        # The core [0, 5] touches three windows at 0 and three at 5, and misses two by 1.
        starts = [-9, -9, 0, 0, 5, 5, 5, -9, 6]
        ends = [0, 0, 0, 5, 5, 9, 9, -1, 9]
        self.assertEqual(getMaximumTeamSize(starts, ends), 7)

    def test_mirrored_and_shifted_time_gives_the_same_size(self):
        rng = random.Random(440)
        for _ in range(500):
            starts, ends = random_windows(rng, 12, 6, 6)
            want = getMaximumTeamSize(starts, ends)
            mirrored = [10**18 - e for e in ends], [10**18 - s for s in starts]
            self.assertEqual(getMaximumTeamSize(*mirrored), want, (starts, ends))

    def test_core_that_starts_last_or_ends_first(self):
        # The core [5, 5] is the shortest shift, starts last and ends first.
        self.assertEqual(getMaximumTeamSize([0, 1, 2, 5], [9, 8, 7, 5]), 4)
        # The core [0, 9] starts first, and nobody else meets anybody but the core.
        self.assertEqual(getMaximumTeamSize([9, 5, 2, 0], [12, 7, 3, 9]), 4)

    def test_equal_starts_and_equal_ends(self):
        self.assertEqual(getMaximumTeamSize([3] * 5, [3, 4, 5, 6, 7]), 5)
        self.assertEqual(getMaximumTeamSize([1, 2, 3, 4, 5], [5] * 5), 5)
        self.assertEqual(getMaximumTeamSize([3, 3, 8, 8], [7, 7, 9, 9]), 2)

    def test_input_is_not_changed(self):
        starts, ends = [6, 1, 3], [11, 4, 7]
        getMaximumTeamSize(starts, ends)
        self.assertEqual((starts, ends), ([6, 1, 3], [11, 4, 7]))

    def test_random_against_brute_force(self):
        rng = random.Random(44)
        for _ in range(3000):
            starts, ends = random_windows(rng, 9, 8, 7)
            want = max(map(len, brute_teams(starts, ends)), default=0)
            self.assertEqual(getMaximumTeamSize(starts, ends), want, (starts, ends))

    def test_large_input(self):
        n = 200_000
        # Window i covers [2i, 2i + 5], so an inner core meets two on each side.
        order = list(range(n))
        random.Random(1).shuffle(order)
        self.assertEqual(getMaximumTeamSize([2 * i for i in order], [2 * i + 5 for i in order]), 5)

    def test_source_limits(self):
        # One shift spans the whole time range, and the rest are separate points.
        n = 200_000
        starts = [5000 * i for i in range(1, n)] + [1]
        ends = [5000 * i for i in range(1, n)] + [10**9]
        self.assertEqual(getMaximumTeamSize(starts, ends), n)
        self.assertEqual(largest_common_moment_team_size(starts, ends), 2)


    def test_everybody_works_the_whole_range(self):
        # Every start ties and every end ties, at the reported limits.
        n = 200_000
        starts, ends = [1] * n, [10**9] * n
        self.assertEqual(getMaximumTeamSize(starts, ends), n)
        self.assertEqual(largest_common_moment_team_size(starts, ends), n)
        self.assertEqual(largest_team_size_min_shared(starts, ends, 10**9 - 1), n)
        self.assertEqual(largest_team_size_min_shared(starts, ends, 10**9), 1)


class NamedTeam(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(largest_team(*SOURCE_1), (3, [1, 2, 3]))
        self.assertEqual(largest_team(*SOURCE_2), (1, [0, 1, 2]))
        self.assertEqual(largest_team(*SOURCE_3), (1, [0, 1, 2, 3]))

    def test_examples(self):
        self.assertEqual(largest_team(*CHAIN), (1, [0, 1, 2]))
        self.assertEqual(largest_team(*TOUCHING), (1, [0, 1, 2]))
        self.assertEqual(largest_team(*LONG_DAY), (0, [0, 1, 2, 3, 4]))

    def test_smallest_core_wins_a_tie(self):
        self.assertEqual(largest_team(*APART), (0, [0]))
        self.assertEqual(largest_team([9, 1, 2], [9, 5, 6]), (1, [1, 2]))

    def test_no_employee(self):
        self.assertIsNone(largest_team([], []))

    def test_random_against_brute_force(self):
        rng = random.Random(45)
        for _ in range(2000):
            starts, ends = random_windows(rng, 9, 8, 7)
            teams = brute_teams(starts, ends)
            want = None
            if teams:
                core = max(range(len(teams)), key=lambda i: (len(teams[i]), -i))
                want = (core, teams[core])
            self.assertEqual(largest_team(starts, ends), want, (starts, ends))


class MinimumShared(unittest.TestCase):
    def test_examples(self):
        for min_shared, want in ((0, 4), (2, 3), (3, 2), (12, 1)):
            with self.subTest(min_shared=min_shared):
                self.assertEqual(largest_team_size_min_shared(*SHARED, min_shared), want)
        self.assertEqual(largest_team_size_min_shared(*TOUCHING, 1), 1)

    def test_exact_length_counts(self):
        self.assertEqual(largest_team_size_min_shared([0, 2], [5, 9], 3), 2)
        self.assertEqual(largest_team_size_min_shared([0, 2], [5, 9], 4), 1)
        self.assertEqual(largest_team_size_min_shared([0, 0], [3, 3], 3), 2)

    def test_short_window_inside_a_long_one(self):
        self.assertEqual(largest_team_size_min_shared([0, 4], [10, 5], 2), 1)
        self.assertEqual(largest_team_size_min_shared([0, 4], [10, 4], 1), 1)

    def test_no_employee_and_no_long_window(self):
        self.assertEqual(largest_team_size_min_shared([], [], 3), 0)
        self.assertEqual(largest_team_size_min_shared([1, 1], [2, 2], 3), 1)

    def test_random_against_brute_force(self):
        rng = random.Random(46)
        for _ in range(3000):
            starts, ends = random_windows(rng, 8, 7, 9)
            k = rng.randint(0, 6)
            want = max(map(len, brute_teams(starts, ends, k)), default=0)
            self.assertEqual(
                largest_team_size_min_shared(starts, ends, k), want, (starts, ends, k)
            )

    def test_longer_minimum_never_gives_a_larger_team(self):
        # Doubling every time doubles each shared time, so the sizes stay equal.
        rng = random.Random(48)
        for _ in range(300):
            starts, ends = random_windows(rng, 8, 7, 9)
            sizes = [largest_team_size_min_shared(starts, ends, k) for k in range(11)]
            self.assertEqual(sizes[0], getMaximumTeamSize(starts, ends))
            self.assertEqual(sizes, sorted(sizes, reverse=True), (starts, ends))
            doubled = [2 * s for s in starts], [2 * e for e in ends]
            self.assertEqual(
                [largest_team_size_min_shared(*doubled, 2 * k) for k in range(11)], sizes
            )

    def test_bad_minimum(self):
        for bad in (-1, 1.5, True, None, "2"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                largest_team_size_min_shared([1], [2], bad)


class CommonMoment(unittest.TestCase):
    def test_source_examples_have_smaller_answers(self):
        for windows, want in ((SOURCE_1, 2), (SOURCE_2, 2), (SOURCE_3, 3)):
            with self.subTest(windows=windows):
                self.assertEqual(largest_common_moment_team_size(*windows), want)

    def test_examples(self):
        for windows, want in ((CHAIN, 2), (TOUCHING, 2), (LONG_DAY, 2), (APART, 1), (([], []), 0)):
            with self.subTest(windows=windows):
                self.assertEqual(largest_common_moment_team_size(*windows), want)

    def test_random_against_brute_force(self):
        rng = random.Random(47)
        for _ in range(2000):
            starts, ends = random_windows(rng, 9, 8, 7)
            got = largest_common_moment_team_size(starts, ends)
            self.assertEqual(got, brute_common(starts, ends), (starts, ends))
            self.assertLessEqual(got, getMaximumTeamSize(starts, ends))


class BadWindows(unittest.TestCase):
    def test_every_function_rejects_bad_windows(self):
        functions = (
            getMaximumTeamSize,
            largest_team,
            lambda s, e: largest_team_size_min_shared(s, e, 0),
            largest_common_moment_team_size,
        )
        bad_inputs = (
            ([1, 2], [3]),
            ([], [3]),
            ([5], [4]),
            ([1.0], [2]),
            ([1], ["2"]),
            ([False], [2]),
            ([0], [True]),
            ([None], [2]),
        )
        for number, function in enumerate(functions):
            for starts, ends in bad_inputs:
                with self.subTest(function=number, starts=starts, ends=ends):
                    with self.assertRaises(ValueError):
                        function(starts, ends)


if __name__ == "__main__":
    unittest.main()
