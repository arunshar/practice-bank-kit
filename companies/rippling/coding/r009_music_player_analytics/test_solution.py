import contextlib
import io
import random
import unittest

from solution import (HistoryMusicAnalytics, LiveTopAnalytics, MusicAnalytics,
                      TrendingAnalytics)


def printed(player, k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        player.print_top_songs(k)
    return out.getvalue()


class PlayLog:
    """Brute force: keep every play and recompute each answer from the whole log."""

    def __init__(self):
        self.songs = []
        self.plays = []  # (song, user, time)

    def count(self, song, low=float("-inf")):
        return len({u for s, u, t in self.plays if s == song and t > low})

    def recent(self, user, n):
        seen = []
        for s, u, _ in reversed(self.plays):
            if u == user and s in self.songs and s not in seen:
                seen.append(s)
        return seen[:n]

    def top(self, k, low=float("-inf")):
        pairs = [(s, self.count(s, low)) for s in self.songs]
        return sorted(pairs, key=lambda p: (-p[1], p[0]))[:k]


class ContractChecks:
    """Every class that shares the base contract must pass these."""

    make = None  # set by each test class below

    def test_example_1(self):
        p = self.make()
        self.assertEqual([p.add_song(t) for t in ("Aurora", "Breeze", "Cobalt", "Dune")],
                         [1, 2, 3, 4])
        p.play_song(1, "u1")
        p.play_song(1, "u1")
        p.play_song(1, "u2")
        self.assertEqual(p.unique_listeners(1), 2)
        p.play_song(2, "u1")
        p.play_song(3, "u1")
        self.assertEqual(p.last_three_songs("u1"), [3, 2, 1])
        p.play_song(1, "u1")
        self.assertEqual(p.last_three_songs("u1"), [1, 3, 2])
        self.assertEqual(p.unique_listeners(1), 2)
        p.play_song(4, "u2")
        p.play_song(4, "u1")
        self.assertEqual(p.last_three_songs("u1"), [4, 1, 3])
        self.assertEqual(p.top_songs(3), [(1, 2), (4, 2), (2, 1)])
        self.assertEqual(printed(p, 3), "1. Aurora: 2\n2. Dune: 2\n3. Breeze: 1\n")

    def test_example_2(self):
        p = self.make()
        p.add_song("A")
        p.add_song("B")
        self.assertEqual(p.last_three_songs("nobody"), [])
        self.assertEqual(p.top_songs(5), [(1, 0), (2, 0)])
        self.assertEqual(p.top_songs(0), [])
        self.assertEqual(printed(p, 0), "")
        with self.assertRaises(ValueError):
            p.play_song(3, "u1")

    def test_empty_service(self):
        p = self.make()
        self.assertEqual(p.top_songs(3), [])
        self.assertEqual(printed(p, 3), "")

    def test_bad_input_is_rejected_and_changes_nothing(self):
        p = self.make()
        p.add_song("A")
        for bad in (0, -1, 2):
            with self.assertRaises(ValueError):
                p.play_song(bad, "u")
            with self.assertRaises(ValueError):
                p.unique_listeners(bad)
        with self.assertRaises(ValueError):
            p.top_songs(-1)
        with self.assertRaises(ValueError):
            p.add_song("")
        self.assertEqual(p.last_three_songs("u"), [])
        self.assertEqual(p.top_songs(9), [(1, 0)])
        self.assertEqual(p.add_song("B"), 2)

    def test_equal_titles_are_different_songs(self):
        p = self.make()
        self.assertEqual((p.add_song("Same"), p.add_song("Same")), (1, 2))
        p.play_song(2, "u")
        self.assertEqual(p.top_songs(2), [(2, 1), (1, 0)])
        self.assertEqual(printed(p, 2), "1. Same: 1\n2. Same: 0\n")

    def test_replay_of_the_newest_song(self):
        p = self.make()
        p.add_song("A")
        p.add_song("B")
        for song in (1, 2, 2, 2):
            p.play_song(song, "u")
        self.assertEqual(p.last_three_songs("u"), [2, 1])

    def test_song_returns_after_it_left_the_last_three(self):
        p = self.make()
        for title in "ABCD":
            p.add_song(title)
        for song in (1, 2, 3, 4, 1):
            p.play_song(song, "u")
        self.assertEqual(p.last_three_songs("u"), [1, 4, 3])
        self.assertEqual(p.unique_listeners(1), 1)

    def test_returned_list_is_a_copy(self):
        p = self.make()
        p.add_song("A")
        p.play_song(1, "u")
        p.last_three_songs("u").clear()
        p.top_songs(1).clear()
        self.assertEqual(p.last_three_songs("u"), [1])
        self.assertEqual(p.top_songs(1), [(1, 1)])

    def test_random_against_play_log(self):
        rng = random.Random(9)
        for _ in range(40):
            p, log = self.make(), PlayLog()
            for _ in range(80):
                if not log.songs or rng.random() < 0.08:
                    log.songs.append(p.add_song("t"))
                song, user = rng.choice(log.songs), f"u{rng.randrange(6)}"
                p.play_song(song, user)
                log.plays.append((song, user, 0))
                k = rng.randrange(8)
                self.assertEqual(p.top_songs(k), log.top(k))
                self.assertEqual(p.last_three_songs(user), log.recent(user, 3))
                self.assertEqual(p.unique_listeners(song), log.count(song))


class BaseTests(ContractChecks, unittest.TestCase):
    make = MusicAnalytics


class HistoryContractTests(ContractChecks, unittest.TestCase):
    make = HistoryMusicAnalytics


class LiveTopContractTests(ContractChecks, unittest.TestCase):
    make = LiveTopAnalytics


class HistoryTests(unittest.TestCase):
    def test_any_number_of_recent_songs(self):
        p = HistoryMusicAnalytics()
        for title in "ABCDE":
            p.add_song(title)
        for song in (1, 2, 3, 4, 5, 2):
            p.play_song(song, "u")
        self.assertEqual(p.recent_songs("u", 4), [2, 5, 4, 3])
        self.assertEqual(p.recent_songs("u", 99), [2, 5, 4, 3, 1])
        self.assertEqual(p.recent_songs("u", 0), [])
        self.assertEqual(p.recent_songs("nobody", 2), [])
        with self.assertRaises(ValueError):
            p.recent_songs("u", -1)

    def test_removal_brings_back_the_fourth_song(self):
        p = HistoryMusicAnalytics()
        for title in "ABCD":
            p.add_song(title)
        for song in (1, 2, 3, 4):
            p.play_song(song, "u")
        p.remove_song(3)
        self.assertEqual(p.last_three_songs("u"), [4, 2, 1])
        self.assertEqual(p.top_songs(9), [(1, 1), (2, 1), (4, 1)])
        for call in (lambda: p.play_song(3, "u"), lambda: p.unique_listeners(3),
                     lambda: p.remove_song(3), lambda: p.remove_song(-1)):
            with self.assertRaises(ValueError):
                call()

    def test_removed_id_is_not_reused(self):
        p = HistoryMusicAnalytics()
        p.add_song("A")
        p.add_song("B")
        p.remove_song(2)
        self.assertEqual(p.add_song("C"), 3)

    def test_random_with_removal(self):
        rng = random.Random(10)
        for _ in range(60):
            p, log = HistoryMusicAnalytics(), PlayLog()
            for _ in range(80):
                if not log.songs or rng.random() < 0.15:
                    log.songs.append(p.add_song("t"))
                elif rng.random() < 0.08:
                    gone = rng.choice(log.songs)
                    log.songs.remove(gone)
                    p.remove_song(gone)
                else:
                    song, user = rng.choice(log.songs), f"u{rng.randrange(4)}"
                    p.play_song(song, user)
                    log.plays.append((song, user, 0))
                n = rng.randrange(7)
                user = f"u{rng.randrange(4)}"
                self.assertEqual(p.recent_songs(user, n), log.recent(user, n))
                self.assertEqual(p.top_songs(n), log.top(n))


    def test_remove_everything_and_start_again(self):
        p = HistoryMusicAnalytics()
        for title in "AB":
            p.play_song(p.add_song(title), "")  # the empty string is a valid user id
        p.remove_song(1)
        self.assertEqual(printed(p, 5), "1. B: 1\n")
        p.remove_song(2)
        self.assertEqual((p.last_three_songs(""), p.top_songs(5)), ([], []))
        p.play_song(p.add_song("C"), "")
        self.assertEqual((p.recent_songs("", 9), p.top_songs(5)), ([3], [(3, 1)]))


class LiveTopTests(unittest.TestCase):
    def test_song_climbs_through_long_ties(self):
        p = LiveTopAnalytics()
        for _ in range(50):
            p.add_song("t")
        for song in (50, 25, 1):
            p.play_song(song, "a")
        self.assertEqual(p.top_songs(4), [(1, 1), (25, 1), (50, 1), (2, 0)])
        p.play_song(50, "b")
        p.play_song(50, "b")
        self.assertEqual(p.top_songs(4), [(50, 2), (1, 1), (25, 1), (2, 0)])
        self.assertEqual(len(p.top_songs(99)), 50)


class TrendingTests(unittest.TestCase):
    def test_smallest_window_and_a_long_jump(self):
        p = TrendingAnalytics(1)
        p.add_song("A")
        for user in ("u", "v", "u"):
            p.play_song(1, user, -7)
        self.assertEqual(p.unique_listeners(1, -7), 2)
        self.assertEqual(p.unique_listeners(1, -6), 0)
        p.play_song(1, "u", 10**12)
        self.assertEqual(p.top_songs(1, 10**12), [(1, 1)])

    def test_edge_of_the_window(self):
        p = TrendingAnalytics(10)
        p.add_song("A")
        p.play_song(1, "u", 5)
        self.assertEqual(p.unique_listeners(1, 5), 1)
        self.assertEqual(p.unique_listeners(1, 14), 1)
        self.assertEqual(p.unique_listeners(1, 15), 0)
        self.assertEqual(p.top_songs(1, 15), [(1, 0)])

    def test_replay_extends_the_stay(self):
        p = TrendingAnalytics(10)
        p.add_song("A")
        p.add_song("B")
        p.play_song(1, "u", 0)
        p.play_song(2, "u", 1)
        p.play_song(1, "u", 8)
        self.assertEqual(p.top_songs(2, 11), [(1, 1), (2, 0)])
        self.assertEqual(p.unique_listeners(1, 17), 1)
        self.assertEqual(p.unique_listeners(1, 18), 0)

    def test_bad_input(self):
        for window in (0, -3):
            with self.assertRaises(ValueError):
                TrendingAnalytics(window)
        p = TrendingAnalytics(5)
        with self.assertRaises(ValueError):
            p.add_song("")
        p.add_song("A")
        for bad in (0, -1, 2):
            with self.assertRaises(ValueError):
                p.play_song(bad, "u", 100)
            with self.assertRaises(ValueError):
                p.unique_listeners(bad, 100)
        with self.assertRaises(ValueError):
            p.top_songs(-1, 100)
        p.play_song(1, "u", 7)  # the rejected calls did not move the clock
        with self.assertRaises(ValueError):
            p.play_song(1, "v", 6)
        with self.assertRaises(ValueError):
            p.top_songs(1, 6)
        p.play_song(1, "v", 7)
        self.assertEqual(p.top_songs(1, 7), [(1, 2)])

    def test_random_against_play_log(self):
        rng = random.Random(11)
        for _ in range(100):
            window = rng.randint(1, 12)
            p, log, now = TrendingAnalytics(window), PlayLog(), rng.randrange(-5, 5)
            log.songs = [p.add_song("t") for _ in range(rng.randint(1, 6))]
            for _ in range(60):
                now += rng.choice((0, 0, 1, 2, 5))
                if rng.random() < 0.7:
                    song, user = rng.choice(log.songs), f"u{rng.randrange(5)}"
                    p.play_song(song, user, now)
                    log.plays.append((song, user, now))
                else:
                    k, song = rng.randrange(8), rng.choice(log.songs)
                    self.assertEqual(p.top_songs(k, now), log.top(k, now - window))
                    self.assertEqual(p.unique_listeners(song, now), log.count(song, now - window))


if __name__ == "__main__":
    unittest.main()
