import random
import tracemalloc
import unittest

from solution import (
    AnyTieMusicPlayer,
    EditableMusicPlayer,
    MusicPlayer,
    PerUserMusicPlayer,
)


class SlowPlayer:
    """Reference that keeps every listen and recounts on each play."""

    def __init__(self, distinct_users=False, tie_by_name=False):
        self.distinct_users = distinct_users
        self.tie_by_name = tie_by_name
        self.listens = []
        self.played = set()

    def ingest(self, user, songs):
        self.listens.extend((user, song) for song in songs)

    def known(self):
        order = []
        for _, song in self.listens:
            if song not in order:
                order.append(song)
        return order

    def frequency(self, song):
        users = [user for user, name in self.listens if name == song]
        return len(set(users)) if self.distinct_users else len(users)

    def candidates(self):
        """Every unplayed song with the top frequency, preferred one first."""
        unplayed = [song for song in self.known() if song not in self.played]
        if not unplayed:
            return []
        best = max(self.frequency(song) for song in unplayed)
        tied = [song for song in unplayed if self.frequency(song) == best]
        return sorted(tied) if self.tie_by_name else tied

    def mark(self, song):
        self.played.add(song)
        if len(self.played) == len(self.known()):
            self.played = set()

    def play_next(self):
        options = self.candidates()
        if not options:
            return None
        self.mark(options[0])
        return options[0]


def plays(player, times):
    return [player.play_next() for _ in range(times)]


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        for kind in (MusicPlayer, AnyTieMusicPlayer):
            with self.subTest(kind=kind.__name__):
                player = kind()
                player.ingest("u1", ["a", "b", "a"])
                player.ingest("u2", ["a", "c"])
                got = [player.next() for _ in range(4)]
                if kind is MusicPlayer:
                    self.assertEqual(got, ["a", "b", "c", "a"])
                else:  # b and c are tied, so either may come first.
                    self.assertEqual((got[0], sorted(got[1:3]), got[3]),
                                     ("a", ["b", "c"], "a"))

    def test_both_method_names_share_one_round(self):
        for kind in (MusicPlayer, AnyTieMusicPlayer):
            with self.subTest(kind=kind.__name__):
                player = kind()
                self.assertIsNone(player.next())
                player.ingest("u", ["a", "a", "b"])
                self.assertEqual(
                    [player.next(), player.play_next(), player.next()],
                    ["a", "b", "a"])

    def test_example_2_batch_in_the_middle(self):
        player = MusicPlayer()
        self.assertIsNone(player.ingest("u1", ["A", "B", "A"]))
        player.ingest("u2", ["B", "C", "B"])
        self.assertEqual(plays(player, 2), ["B", "A"])
        player.ingest("u3", ["C", "C", "C"])
        self.assertEqual(plays(player, 5), ["C", "C", "B", "A", "C"])

    def test_example_3_tie_and_played_song_grows(self):
        player = MusicPlayer()
        player.ingest("u1", ["p", "q"])
        self.assertEqual(player.play_next(), "p")
        player.ingest("u1", ["p", "p"])
        self.assertEqual(plays(player, 2), ["q", "p"])

    def test_example_4_song_after_round_end(self):
        player = MusicPlayer()
        player.ingest("u1", ["p", "p", "q"])
        self.assertEqual(plays(player, 2), ["p", "q"])
        player.ingest("u2", ["r"])
        self.assertEqual(plays(player, 4), ["p", "q", "r", "p"])


class BaseTests(unittest.TestCase):
    def test_no_songs(self):
        player = MusicPlayer()
        self.assertIsNone(player.play_next())
        player.ingest("u", [])
        self.assertIsNone(player.play_next())
        player.ingest("u", ["a"])
        self.assertEqual(player.play_next(), "a")

    def test_single_song_repeats(self):
        player = MusicPlayer()
        player.ingest("u", ["a"])
        self.assertEqual(plays(player, 3), ["a", "a", "a"])

    def test_tie_uses_first_appearance_not_name_or_latest(self):
        player = MusicPlayer()
        player.ingest("u", ["z", "m", "a"])
        player.ingest("u", ["a", "m", "z"])
        self.assertEqual(plays(player, 6), ["z", "m", "a"] * 2)

    def test_new_song_extends_the_round(self):
        player = MusicPlayer()
        player.ingest("u", ["a", "a", "b"])
        self.assertEqual(player.play_next(), "a")
        player.ingest("u", ["c", "c", "c"])
        self.assertEqual(plays(player, 3), ["c", "b", "c"])

    def test_growth_while_played_counts_in_next_round(self):
        player = MusicPlayer()
        player.ingest("u", ["a", "a", "a", "b", "b", "c"])
        self.assertEqual(plays(player, 2), ["a", "b"])
        player.ingest("u", ["b", "b"])
        self.assertEqual(plays(player, 4), ["c", "b", "a", "c"])

    def test_generator_and_tuple_batches(self):
        player = MusicPlayer()
        player.ingest("u", (name for name in ["a", "b", "b"]))
        player.ingest("u", ("a", "a"))
        self.assertEqual(plays(player, 2), ["a", "b"])

    def test_names_are_exact(self):
        player = MusicPlayer()
        player.ingest("u", ["a", "A", "A", "\u00e9"])
        self.assertEqual(plays(player, 3), ["A", "a", "\u00e9"])

    def test_large_round_is_sorted(self):
        player = MusicPlayer()
        size = 30000
        names = [f"s{i}" for i in range(size)]
        for i, name in enumerate(names):
            player.ingest("u", [name] * (i % 3 + 1))
        want = sorted(names, key=lambda s: (-(int(s[1:]) % 3), int(s[1:])))
        self.assertEqual(plays(player, size), want)
        self.assertEqual(player.play_next(), want[0])

    def test_memory_follows_songs_not_batches(self):
        for player in (MusicPlayer(), AnyTieMusicPlayer()):
            with self.subTest(kind=type(player).__name__):
                player.ingest("u", ["a", "b", "c"])
                tracemalloc.start()
                try:
                    for i in range(30000):
                        player.ingest("u", ["abc"[i % 3]])
                    used, _ = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(used, 200_000)
                self.assertEqual(sorted(plays(player, 3)), ["a", "b", "c"])

    def test_cleanup_in_the_middle_of_a_round_keeps_played_songs_out(self):
        player = MusicPlayer()
        player.ingest("u", ["a", "a", "a", "b", "b", "c"])
        self.assertEqual(player.play_next(), "a")
        for _ in range(200):  # Far more updates than there are songs.
            player.ingest("u", ["c"])
            player.ingest("u", ["a", "a"])
        self.assertEqual(plays(player, 4), ["c", "b", "a", "c"])

    def test_played_song_grows_past_a_song_that_is_still_waiting(self):
        for player in (MusicPlayer(), AnyTieMusicPlayer()):
            with self.subTest(kind=type(player).__name__):
                player.ingest("u", ["a", "a", "b"])
                self.assertEqual(player.play_next(), "a")
                player.ingest("u", ["a", "b", "b", "b"])  # a=3, b=4
                player.ingest("u", ["a", "a"])  # a=5
                self.assertEqual(plays(player, 3), ["b", "a", "b"])


class AdversarialTests(unittest.TestCase):
    def test_name_ties_use_string_order_not_numeric_order(self):
        player = MusicPlayer(tie_by_name=True)
        player.ingest("u", ["s2", "s10", "s\u0661"])
        self.assertEqual(plays(player, 3), ["s10", "s2", "s\u0661"])

    def test_unplayed_song_returns_with_the_count_it_gained(self):
        player = EditableMusicPlayer()
        player.ingest("u", ["a", "b", "b", "c"])
        self.assertEqual(player.play_next(), "b")
        player.ingest("u", ["b", "c", "c", "c"])  # a=1, b=3, c=4
        player.set_played("b", False)
        self.assertEqual(plays(player, 3), ["c", "b", "a"])

    def test_distinct_user_pairs_do_not_collide(self):
        player = MusicPlayer(distinct_users=True)
        player.ingest("ab", ["c", "x"])
        player.ingest("a", ["bc", "x"])
        self.assertEqual(plays(player, 3), ["x", "c", "bc"])

    def test_one_of_two_tied_songs_leaves_their_level(self):
        player = AnyTieMusicPlayer()
        player.ingest("u", ["a", "b"])
        first = player.play_next()  # Either song is allowed here.
        other = {"a": "b", "b": "a"}[first]
        player.ingest("u", [first, first])
        self.assertEqual(plays(player, 3), [other, first, other])


class ValidationTests(unittest.TestCase):
    def test_bad_input_raises_and_changes_nothing(self):
        bad_calls = [
            ("", ["x"]), (None, ["x"]), (7, ["x"]),
            ("u", ["x", ""]), ("u", ["x", None]), ("u", ["x", 3]),
            ("u", "xyz"), ("u", b"xyz"), ("u", None), ("u", 5),
        ]
        for make in (MusicPlayer, AnyTieMusicPlayer, PerUserMusicPlayer):
            for user, songs in bad_calls:
                with self.subTest(kind=make.__name__, user=user, songs=songs):
                    player = make()
                    with self.assertRaises(ValueError):
                        player.ingest(user, songs)
                    if make is PerUserMusicPlayer:
                        self.assertIsNone(player.play_next("u"))
                    else:
                        self.assertIsNone(player.play_next())

    def test_per_user_play_checks_the_user(self):
        for user in ("", None, 1):
            with self.subTest(user=user), self.assertRaises(ValueError):
                PerUserMusicPlayer().play_next(user)


class VariantTests(unittest.TestCase):
    def test_distinct_users(self):
        batches = [("u1", ["a", "a", "a"]), ("u1", ["b"]), ("u2", ["b", "a"]),
                   ("u3", ["b"]), ("u1", ["a"])]
        every_listen, listeners = MusicPlayer(), MusicPlayer(distinct_users=True)
        for user, songs in batches:
            every_listen.ingest(user, songs)
            listeners.ingest(user, songs)
        self.assertEqual(plays(every_listen, 2), ["a", "b"])
        self.assertEqual(plays(listeners, 2), ["b", "a"])

    def test_distinct_users_repeat_after_play(self):
        player = MusicPlayer(distinct_users=True)
        player.ingest("u1", ["a", "b"])
        self.assertEqual(player.play_next(), "a")
        player.ingest("u1", ["a", "b"])
        self.assertEqual(plays(player, 2), ["b", "a"])

    def test_any_tie_without_ties(self):
        player = AnyTieMusicPlayer()
        self.assertIsNone(player.play_next())
        player.ingest("u", [])
        self.assertIsNone(player.play_next())
        player.ingest("u1", ["A", "B", "A"])
        player.ingest("u2", ["B", "C", "B"])
        self.assertEqual(plays(player, 2), ["B", "A"])
        player.ingest("u3", ["C", "C", "C"])
        self.assertEqual(plays(player, 5), ["C", "C", "B", "A", "C"])

    def test_any_tie_large_tied_rounds(self):
        player = AnyTieMusicPlayer()
        names = [f"s{i}" for i in range(50000)]
        player.ingest("u", names)
        self.assertEqual(set(plays(player, len(names))), set(names))
        self.assertEqual(set(plays(player, len(names))), set(names))

    def test_per_user(self):
        player = PerUserMusicPlayer()
        player.ingest("u1", ["a", "b", "b"])
        player.ingest("u2", ["a", "a", "b"])
        player.ingest("u3", [])
        self.assertEqual(player.play_next("u1"), "b")
        self.assertEqual(player.play_next("u2"), "a")
        self.assertEqual(player.play_next("u1"), "a")
        self.assertEqual(player.play_next("u1"), "b")
        self.assertEqual(player.play_next("u2"), "b")
        self.assertIsNone(player.play_next("u3"))
        self.assertIsNone(player.play_next("nobody"))


class TieByNameTests(unittest.TestCase):
    def test_smallest_name_wins_a_tie(self):
        player = MusicPlayer(tie_by_name=True)
        player.ingest("u", ["z", "m", "a", "B"])
        self.assertEqual(plays(player, 5), ["B", "a", "m", "z", "B"])

    def test_count_still_comes_before_name(self):
        player = MusicPlayer(tie_by_name=True)
        player.ingest("u", ["a", "c", "c", "b"])
        self.assertEqual(plays(player, 3), ["c", "a", "b"])

    def test_with_distinct_users(self):
        player = MusicPlayer(distinct_users=True, tie_by_name=True)
        player.ingest("u1", ["b", "b", "b", "a"])
        self.assertEqual(plays(player, 2), ["a", "b"])


class EditableHistoryTests(unittest.TestCase):
    def make(self):
        player = EditableMusicPlayer()
        player.ingest("u", ["a", "a", "a", "b", "b", "c"])
        return player

    def test_unplay_returns_the_song_to_the_round(self):
        player = self.make()
        self.assertEqual(player.play_next(), "a")
        player.set_played("a", False)
        self.assertEqual(plays(player, 3), ["a", "b", "c"])

    def test_mark_by_hand_skips_the_song(self):
        player = self.make()
        player.set_played("a", True)
        self.assertEqual(plays(player, 3), ["b", "c", "a"])

    def test_mark_then_unmark_does_not_play_twice(self):
        player = self.make()
        player.set_played("a", True)
        player.set_played("a", False)
        self.assertEqual(plays(player, 3), ["a", "b", "c"])

    def test_marking_the_last_song_ends_the_round(self):
        player = self.make()
        self.assertEqual(plays(player, 2), ["a", "b"])
        player.set_played("c", True)
        self.assertEqual(plays(player, 3), ["a", "b", "c"])

    def test_no_op_changes(self):
        player = self.make()
        player.set_played("b", False)
        player.set_played("a", True)
        player.set_played("a", True)
        self.assertEqual(plays(player, 3), ["b", "c", "a"])

    def test_bad_arguments(self):
        player = self.make()
        for song, flag in (("zzz", True), ("zzz", False), ("", True),
                           (None, True), ("a", 1), ("a", None)):
            with self.subTest(song=song, flag=flag):
                with self.assertRaises(ValueError):
                    player.set_played(song, flag)
        self.assertEqual(plays(player, 3), ["a", "b", "c"])

    def test_memory_follows_songs_not_changes(self):
        player = self.make()
        tracemalloc.start()
        try:
            for _ in range(20000):
                player.set_played("a", True)
                player.set_played("a", False)
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 200_000)
        self.assertEqual(plays(player, 3), ["a", "b", "c"])


class RandomTests(unittest.TestCase):
    def steps(self, rng):
        """Yield a random batch, or None for a play."""
        songs = "abcdefg"[: rng.randint(1, 7)]
        play_share = rng.choice([0.3, 0.6, 0.8])
        for _ in range(rng.randint(5, 60)):
            if rng.random() < play_share:
                yield None
            else:
                size = rng.randint(0, 5)
                yield rng.choice("uvw"), [rng.choice(songs) for _ in range(size)]

    def test_exact_against_reference(self):
        rng = random.Random(117)
        for trial in range(500):
            distinct = trial % 2 == 1
            fast, slow = MusicPlayer(distinct_users=distinct), SlowPlayer(distinct)
            for step in self.steps(rng):
                if step is None:
                    self.assertEqual(fast.play_next(), slow.play_next())
                else:
                    fast.ingest(*step)
                    slow.ingest(*step)

    def test_name_ties_against_reference(self):
        rng = random.Random(120)
        for _ in range(300):
            fast = MusicPlayer(tie_by_name=True)
            slow = SlowPlayer(tie_by_name=True)
            for step in self.steps(rng):
                if step is None:
                    self.assertEqual(fast.next(), slow.play_next())
                else:
                    fast.ingest(*step)
                    slow.ingest(*step)

    def test_editable_history_against_reference(self):
        rng = random.Random(121)
        for _ in range(500):
            fast, slow = EditableMusicPlayer(), SlowPlayer()
            for step in self.steps(rng):
                known = slow.known()
                if known and rng.random() < 0.3:
                    song, flag = rng.choice(known), rng.random() < 0.5
                    fast.set_played(song, flag)
                    if flag:
                        slow.mark(song)
                    else:
                        slow.played.discard(song)
                if step is None:
                    self.assertEqual(fast.play_next(), slow.play_next())
                else:
                    fast.ingest(*step)
                    slow.ingest(*step)

    def test_any_tie_against_reference(self):
        rng = random.Random(118)
        for _ in range(500):
            fast, slow = AnyTieMusicPlayer(), SlowPlayer()
            for step in self.steps(rng):
                if step is not None:
                    fast.ingest(*step)
                    slow.ingest(*step)
                    continue
                song, options = fast.play_next(), slow.candidates()
                if options:
                    self.assertIn(song, options)
                    slow.mark(song)
                else:
                    self.assertIsNone(song)

    def test_per_user_against_reference(self):
        rng = random.Random(119)
        for _ in range(200):
            fast = PerUserMusicPlayer()
            slow = {user: SlowPlayer() for user in "uvw"}
            for step in self.steps(rng):
                if step is None:
                    user = rng.choice("uvw")
                    self.assertEqual(fast.play_next(user), slow[user].play_next())
                else:
                    fast.ingest(*step)
                    slow[step[0]].ingest(*step)


if __name__ == "__main__":
    unittest.main()
