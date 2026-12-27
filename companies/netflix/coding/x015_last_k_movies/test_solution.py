import random
import unittest

from solution import (
    RecentMovieGroups,
    group_users_by_last_k_distinct_movies,
    group_users_by_last_k_movies,
    group_users_counting_repeats,
    pairs_with_shared_movies,
)

SAMPLE = [["user1", 1, 2, 3], ["user2", 3, 1, 2], ["user3", 1, 2, 3]]
GROUPERS = (
    group_users_by_last_k_movies,
    group_users_counting_repeats,
    group_users_by_last_k_distinct_movies,
)


def recent(row, k):
    """Take the newest k movies one at a time, without slicing the row."""
    movies = list(row[1:])
    taken = []
    while movies and len(taken) < k:
        taken.append(movies.pop())
    return taken


def recent_distinct(row, k):
    taken = []
    for movie in reversed(row[1:]):
        if movie not in taken and len(taken) < k:
            taken.append(movie)
    return taken


def brute_groups(users, view):
    """Compare each user with one member of every earlier group."""
    groups = []
    for row in users:
        for group in groups:
            if view(group[0]) == view(row):
                group.append(row)
                break
        else:
            groups.append([row])
    return [tuple(sorted(row[0] for row in group)) for group in groups]


def brute_pairs(users, k, m):
    result = []
    for a in users:
        for b in users:
            if a[0] < b[0]:
                common = [x for x in set(recent(a, k)) if x in recent(b, k)]
                if len(common) >= m:
                    result.append((a[0], b[0]))
    return sorted(result)


def random_users(rng):
    ids = rng.sample(["u%d" % i for i in range(30)], rng.randint(0, 9))
    top = rng.randint(1, 5)
    return [[u] + [rng.randint(1, top) for _ in range(rng.randint(0, 7))] for u in ids]


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            group_users_by_last_k_movies(SAMPLE, 2), [("user1", "user3"), ("user2",)]
        )

    def test_order_of_views_is_ignored(self):
        self.assertEqual(group_users_by_last_k_movies([["b", 1, 2], ["a", 9, 2, 1]], 2), [("a", "b")])

    def test_short_history_never_uses_the_id_as_a_movie(self):
        self.assertEqual(group_users_by_last_k_movies([["a", 7], ["b", 7]], 3), [("a", "b")])
        self.assertEqual(group_users_by_last_k_movies([["a", 7], ["b", 7]], 2), [("a", "b")])

    def test_history_of_exactly_k(self):
        users = [["a", 1, 2, 3], ["b", 3, 2, 1], ["c", 2, 3]]
        self.assertEqual(group_users_by_last_k_movies(users, 3), [("a", "b"), ("c",)])

    def test_short_and_long_windows_can_match(self):
        self.assertEqual(group_users_by_last_k_movies([["a", 5], ["b", 5, 5]], 2), [("a", "b")])

    def test_repeats_use_places_but_count_once(self):
        self.assertEqual(
            group_users_by_last_k_movies([["a", 5, 5], ["b", 4, 5]], 2), [("a",), ("b",)]
        )
        self.assertEqual(
            group_users_by_last_k_movies([["a", 4, 5, 5], ["b", 5]], 2), [("a", "b")]
        )

    def test_ids_sort_as_text(self):
        self.assertEqual(
            group_users_by_last_k_movies([["user2", 1], ["user10", 1], ["B", 1]], 1),
            [("B", "user10", "user2")],
        )

    def test_group_order_is_first_member_in_input(self):
        users = [["z", 1], ["y", 2], ["a", 1], ["b", 3]]
        self.assertEqual(group_users_by_last_k_movies(users, 1), [("a", "z"), ("y",), ("b",)])

    def test_empty_inputs(self):
        self.assertEqual(group_users_by_last_k_movies([], 2), [])
        self.assertEqual(
            group_users_by_last_k_movies([["b"], ["c", 1], ["a"]], 2), [("a", "b"), ("c",)]
        )

    def test_number_and_text_movies_differ(self):
        self.assertEqual(group_users_by_last_k_movies([["a", 1], ["b", "1"]], 1), [("a",), ("b",)])

    def test_input_is_not_changed(self):
        users = [["b", 1, 2], ["a", 2, 1]]
        for function in GROUPERS:
            function(users, 2)
        pairs_with_shared_movies(users, 2, 1)
        self.assertEqual(users, [["b", 1, 2], ["a", 2, 1]])

    def test_invalid_input(self):
        for function in GROUPERS:
            for k in (0, -1, True, 1.5, "2", None):
                with self.subTest(function=function.__name__, k=k), self.assertRaises(ValueError):
                    function(SAMPLE, k)
            for users in ([[]], [[1, 2]], ["abc"], [["a", 1], ["a", 2]]):
                with self.subTest(function=function.__name__, users=users), self.assertRaises(ValueError):
                    function(users, 1)


class VariantTests(unittest.TestCase):
    def test_counting_repeats(self):
        users = [["a", 1, 1, 2], ["b", 1, 2, 2], ["c", 9, 2, 1, 1]]
        self.assertEqual(group_users_counting_repeats(users, 3), [("a", "c"), ("b",)])
        self.assertEqual(group_users_by_last_k_movies(users, 3), [("a", "b", "c")])

    def test_distinct_movies(self):
        users = [["a", 4, 5, 5], ["b", 4, 5], ["c", 3, 4, 5]]
        self.assertEqual(group_users_by_last_k_distinct_movies(users, 2), [("a", "b", "c")])
        self.assertEqual(group_users_by_last_k_distinct_movies(users, 3), [("a", "b"), ("c",)])

    def test_random_groupings(self):
        rng = random.Random(15)
        for _ in range(1500):
            users, k = random_users(rng), rng.randint(1, 8)
            self.assertEqual(
                group_users_by_last_k_movies(users, k),
                brute_groups(users, lambda row: set(recent(row, k))),
            )
            self.assertEqual(
                group_users_counting_repeats(users, k),
                brute_groups(users, lambda row: sorted(recent(row, k))),
            )
            self.assertEqual(
                group_users_by_last_k_distinct_movies(users, k),
                brute_groups(users, lambda row: sorted(recent_distinct(row, k))),
            )


class AdversarialTests(unittest.TestCase):
    def test_a_movie_id_equal_to_a_user_id(self):
        users = [["a", "b"], ["b", "a"], ["c", "a", "b"], ["d", "b", "a"]]
        self.assertEqual(group_users_by_last_k_movies(users, 2), [("a",), ("b",), ("c", "d")])
        self.assertEqual(
            group_users_by_last_k_distinct_movies(users, 5), [("a",), ("b",), ("c", "d")]
        )

    def test_falsy_and_negative_movie_ids(self):
        users = [["", 0, -1], ["z", -1, 0], ["y", 0], ["x"]]
        for function in GROUPERS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function(users, 2), [("", "z"), ("y",), ("x",)])
        self.assertEqual(pairs_with_shared_movies(users, 2, 1), [("", "y"), ("", "z"), ("y", "z")])

    def test_k_far_above_every_history(self):
        users = [["a", 1, 2], ["b", 2, 1]]
        for k in (3, 10**30):
            for function in GROUPERS:
                self.assertEqual(function(users, k), [("a", "b")])
            self.assertEqual(pairs_with_shared_movies(users, k, 2), [("a", "b")])
            live = RecentMovieGroups(k)
            for user, movie in (("a", 1), ("a", 2), ("b", 2), ("b", 1)):
                live.record_view(user, movie)
            self.assertEqual(live.groups(), [("a", "b")])

    def test_unhashable_movie_leaves_the_live_state_alone(self):
        live = RecentMovieGroups(2)
        with self.assertRaises(TypeError):
            live.record_view("a", [1])
        self.assertEqual(live.groups(), [])


class PairTests(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(pairs_with_shared_movies(SAMPLE, 2, 2), [("user1", "user3")])
        self.assertEqual(
            pairs_with_shared_movies(SAMPLE, 2, 1),
            [("user1", "user2"), ("user1", "user3"), ("user2", "user3")],
        )

    def test_repeat_counts_once(self):
        users = [["a", 1, 1], ["b", 1, 1]]
        self.assertEqual(pairs_with_shared_movies(users, 2, 2), [])
        self.assertEqual(pairs_with_shared_movies(users, 2, 1), [("a", "b")])

    def test_limits_of_m(self):
        users = [["c"], ["a", 1], ["b", 2]]
        self.assertEqual(pairs_with_shared_movies(users, 1, 0), [("a", "b"), ("a", "c"), ("b", "c")])
        self.assertEqual(pairs_with_shared_movies(users, 1, 1), [])
        self.assertEqual(pairs_with_shared_movies([["a", 1], ["b", 1]], 1, 2), [])
        self.assertEqual(pairs_with_shared_movies([], 1, 0), [])

    def test_invalid_input(self):
        for k, m in ((0, 1), (-2, 1), (2, -1), (2, True), (2, 1.0)):
            with self.subTest(k=k, m=m), self.assertRaises(ValueError):
                pairs_with_shared_movies(SAMPLE, k, m)
        for m in (0, 1):
            with self.assertRaises(ValueError):
                pairs_with_shared_movies([["a", 1], ["a", 1]], 1, m)

    def test_random_pairs(self):
        rng = random.Random(16)
        for _ in range(1500):
            users, k, m = random_users(rng), rng.randint(1, 8), rng.randint(0, 5)
            self.assertEqual(pairs_with_shared_movies(users, k, m), brute_pairs(users, k, m))


class LiveTests(unittest.TestCase):
    def test_user_moves_between_groups(self):
        live = RecentMovieGroups(2)
        self.assertEqual(live.groups(), [])
        for user, movie in (("b", 1), ("a", 2), ("b", 2), ("a", 1)):
            live.record_view(user, movie)
        self.assertEqual(live.groups(), [("a", "b")])
        self.assertEqual(live.group_of("b"), ("a", "b"))
        live.record_view("a", 3)
        self.assertEqual(live.groups(), [("b",), ("a",)])
        self.assertEqual(live.group_of("a"), ("a",))

    def test_rewatch_uses_a_place(self):
        live = RecentMovieGroups(2)
        for user, movie in (("a", 1), ("a", 2), ("a", 2), ("b", 2)):
            live.record_view(user, movie)
        self.assertEqual(live.groups(), [("a", "b")])

    def test_invalid_input(self):
        for k in (0, -1, True, 2.0):
            with self.subTest(k=k), self.assertRaises(ValueError):
                RecentMovieGroups(k)
        live = RecentMovieGroups(1)
        with self.assertRaises(ValueError):
            live.record_view(7, 1)
        with self.assertRaises(ValueError):
            live.group_of("nobody")
        self.assertEqual(live.groups(), [])

    def test_random_views_match_a_recount(self):
        rng = random.Random(17)
        for _ in range(150):
            k = rng.randint(1, 4)
            live, rows = RecentMovieGroups(k), {}
            for _ in range(25):
                user, movie = rng.choice("abcde"), rng.randint(1, 4)
                live.record_view(user, movie)
                rows.setdefault(user, [user]).append(movie)
                expected = brute_groups(list(rows.values()), lambda row: set(recent(row, k)))
                self.assertEqual(live.groups(), expected)
                self.assertIn(live.group_of(user), expected)
                self.assertIn(user, live.group_of(user))


if __name__ == "__main__":
    unittest.main()
