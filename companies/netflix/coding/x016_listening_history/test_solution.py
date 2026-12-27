import random
import tracemalloc
import unittest
from collections import Counter

from solution import SECONDS_PER_DAY, Listen, ListeningHistory, MusicPlaylist

BAD_SONGS = ["", None, 7, b"A", ["A"]]
BAD_TIMES = [-1, True, False, 1.0, "5", None]


def filled(pairs):
    history = ListeningHistory()
    for song, listened_at in pairs:
        history.add(song, listened_at)
    return history


class BruteForceHistory:
    """One list in the sequence of the add calls. Each read sorts a copy."""

    def __init__(self):
        self.records = []

    def add(self, song, listened_at):
        if (song, listened_at) in self.records:
            return False
        self.records.append((song, listened_at))
        return True

    def _keep(self, keep):
        before = len(self.records)
        self.records = [r for r in self.records if keep(r)]
        return before - len(self.records)

    def remove(self, song):
        return self._keep(lambda r: r[0] != song)

    def remove_listen(self, song, listened_at):
        return self._keep(lambda r: r != (song, listened_at)) == 1

    def clear(self):
        return self._keep(lambda r: False)

    def history(self):
        return sorted(self.records, key=lambda r: r[1])  # A stable sort.

    def by_day(self):
        ordered = self.history()
        days = sorted({t // SECONDS_PER_DAY for _, t in ordered})
        return [(d, [r for r in ordered if r[1] // SECONDS_PER_DAY == d]) for d in days]

    def by_song(self):
        ordered = self.history()
        names = list(dict.fromkeys(s for s, _ in ordered))
        return [(n, [t for s, t in ordered if s == n]) for n in names]


class TestQuestionExamples(unittest.TestCase):
    def test_example_1_step_by_step(self):
        history = ListeningHistory()
        self.assertIs(history.add("Blue", 30), True)
        self.assertIs(history.add("Red", 10), True)
        self.assertIs(history.add("Blue", 20), True)
        self.assertEqual(history.history(), [("Red", 10), ("Blue", 20), ("Blue", 30)])
        self.assertEqual(history.remove("Blue"), 2)
        self.assertEqual(history.history(), [("Red", 10)])
        self.assertEqual(history.clear(), 1)
        self.assertEqual(history.history(), [])

    def test_example_2_equal_times(self):
        history = filled([("Zoo", 5), ("Ant", 5), ("Mid", 4)])
        self.assertEqual(history.history(), [("Mid", 4), ("Zoo", 5), ("Ant", 5)])

    def test_example_3_repeat(self):
        history = ListeningHistory()
        self.assertIs(history.add("Red", 10), True)
        self.assertIs(history.add("Red", 10), False)
        self.assertEqual(history.history(), [("Red", 10)])

    def test_variant_1_one_listen(self):
        history = filled([("Blue", 20), ("Blue", 30)])
        self.assertIs(history.remove_listen("Blue", 20), True)
        self.assertIs(history.remove_listen("Blue", 20), False)
        self.assertEqual(history.history(), [("Blue", 30)])

    def test_variant_2_source_usage(self):
        playlist = MusicPlaylist()
        playlist.add("Song1")
        playlist.add("Song2")
        playlist.remove("Song1")
        playlist.shuffle()
        self.assertEqual(playlist.songs(), ["Song2"])

    def test_variant_3_groups(self):
        history = filled([("Red", 86_400), ("Blue", 86_399), ("Blue", 200_000), ("Red", 0)])
        self.assertEqual(
            history.by_day(),
            [(0, [("Red", 0), ("Blue", 86_399)]), (1, [("Red", 86_400)]), (2, [("Blue", 200_000)])],
        )
        self.assertEqual(
            history.by_song(), [("Red", [0, 86_400]), ("Blue", [86_399, 200_000])]
        )


class TestListeningHistory(unittest.TestCase):
    def test_empty(self):
        history = ListeningHistory()
        self.assertEqual(history.history(), [])
        self.assertEqual(history.by_day(), [])
        self.assertEqual(history.by_song(), [])
        self.assertEqual(history.clear(), 0)
        self.assertEqual(history.remove("Red"), 0)
        self.assertIs(history.remove_listen("Red", 0), False)
        self.assertEqual(len(history), 0)

    def test_records_have_named_fields(self):
        record = filled([("Red", 0)]).history()[0]
        self.assertEqual(record, Listen(song="Red", listened_at=0))
        self.assertEqual((record.song, record.listened_at), ("Red", 0))

    def test_late_add_after_a_read(self):
        history = filled([("A", 10), ("B", 30)])
        history.history()
        history.add("C", 20)
        history.add("D", 5)
        self.assertEqual(history.history(), [("D", 5), ("A", 10), ("C", 20), ("B", 30)])

    def test_equal_time_after_a_read_goes_last(self):
        history = filled([("Z", 5)])
        history.history()
        history.add("A", 5)
        self.assertEqual(history.history(), [("Z", 5), ("A", 5)])

    def test_added_again_moves_behind_equal_times(self):
        for read_first in (False, True):
            with self.subTest(read_first=read_first):
                history = filled([("A", 5), ("B", 5)])
                if read_first:
                    history.history()
                history.remove("A")
                self.assertIs(history.add("A", 5), True)
                self.assertEqual(history.history(), [("B", 5), ("A", 5)])

    def test_repeat_keeps_its_first_place(self):
        history = filled([("A", 5), ("B", 5), ("A", 5)])
        self.assertEqual(history.history(), [("A", 5), ("B", 5)])
        self.assertEqual(len(history), 2)

    def test_names_are_exact(self):
        history = filled([("Red", 1), ("red", 2), ("Red ", 3)])
        self.assertEqual(history.remove("Red"), 1)
        self.assertEqual(history.history(), [("red", 2), ("Red ", 3)])

    def test_clear_then_use_again(self):
        history = filled([("A", 1), ("B", 2)])
        history.history()
        history.add("C", 3)
        self.assertEqual(history.clear(), 3)
        self.assertEqual((history.history(), len(history)), ([], 0))
        self.assertIs(history.add("A", 1), True)
        self.assertEqual(history.history(), [("A", 1)])

    def test_changing_the_result_does_not_change_the_history(self):
        history = filled([("A", 1), ("B", 2)])
        history.history().clear()
        history.by_day()[0][1].clear()
        history.by_song()[0][1].clear()
        self.assertEqual(history.history(), [("A", 1), ("B", 2)])
        self.assertEqual(history.by_song(), [("A", [1]), ("B", [2])])

    def test_two_histories_are_separate(self):
        first, second = filled([("A", 1)]), filled([("B", 2)])
        first.clear()
        self.assertEqual(second.history(), [("B", 2)])

    def test_bad_input_changes_nothing(self):
        history = filled([("A", 1)])
        for song in BAD_SONGS:
            with self.subTest(song=song):
                self.assertRaises(ValueError, history.add, song, 1)
                self.assertRaises(ValueError, history.remove, song)
                self.assertRaises(ValueError, history.remove_listen, song, 1)
        for listened_at in BAD_TIMES:
            with self.subTest(listened_at=listened_at):
                self.assertRaises(ValueError, history.add, "B", listened_at)
                self.assertRaises(ValueError, history.remove_listen, "A", listened_at)
        self.assertEqual(history.history(), [("A", 1)])
        self.assertEqual(history.by_song(), [("A", [1])])

    def test_same_pair_removed_and_added_many_times(self):
        # Old copies sit in both internal lists, and only the last add may show up.
        history = filled([("A", 5), ("B", 5)])
        history.history()
        for _ in range(5):
            self.assertIs(history.remove_listen("A", 5), True)
            self.assertIs(history.add("A", 5), True)
        self.assertEqual(history.remove("B"), 1)
        self.assertIs(history.add("B", 5), True)
        self.assertEqual(len(history), 2)
        self.assertEqual(history.history(), [("A", 5), ("B", 5)])
        self.assertEqual(history.by_song(), [("A", [5]), ("B", [5])])

    def test_cleanup_without_a_read_keeps_the_tie_order(self):
        history = filled([("Z", 7), ("A", 7)])
        for listened_at in range(100):
            history.add("Gone", listened_at)
        self.assertEqual(history.remove("Gone"), 100)
        history.add("M", 7)
        self.assertEqual(history.history(), [("Z", 7), ("A", 7), ("M", 7)])

    def test_other_scripts_and_very_large_times(self):
        song = "\u6b4c\u66f2 \u0661"
        history = filled([(song, 10**30), ("A", 0), (song, 10**30 - 1)])
        self.assertEqual(history.history(), [("A", 0), (song, 10**30 - 1), (song, 10**30)])
        self.assertEqual([day for day, _ in history.by_day()],
                         sorted({0, (10**30 - 1) // SECONDS_PER_DAY, 10**30 // SECONDS_PER_DAY}))

    def test_large_history_in_reverse(self):
        size = 50_000
        history = filled((f"s{t % 100}", t) for t in range(size - 1, -1, -1))
        self.assertEqual(history.remove("s7"), size // 100)
        expected = [(f"s{t % 100}", t) for t in range(size) if t % 100 != 7]
        self.assertEqual(history.history(), expected)

    def test_removed_records_do_not_pile_up(self):
        history = filled([("Keep", 0)])
        tracemalloc.start()
        try:
            for listened_at in range(1, 30_001):
                history.add("Gone", listened_at)
                if listened_at % 2:
                    history.remove("Gone")
                else:
                    history.remove_listen("Gone", listened_at)
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 500_000)
        self.assertEqual(history.history(), [("Keep", 0)])

    def test_random_against_brute_force(self):
        rng = random.Random(16)
        for round_number in range(150):
            history, brute = ListeningHistory(), BruteForceHistory()
            songs = "ABCDE"[: rng.randint(1, 5)]
            top = rng.choice([3, 30, 4 * SECONDS_PER_DAY])
            read_rate = rng.choice([0.02, 0.3])
            for _ in range(150):
                song, time = rng.choice(songs), rng.randint(0, top)
                roll = rng.random()
                if roll < 0.70:
                    call = ("add", song, time)
                elif roll < 0.88:
                    if brute.records and rng.random() < 0.8:
                        song, time = rng.choice(brute.records)
                    call = ("remove_listen", song, time)
                elif roll < 0.98:
                    call = ("remove", song)
                else:
                    call = ("clear",)
                name, *args = call
                self.assertEqual(getattr(history, name)(*args), getattr(brute, name)(*args))
                self.assertEqual(len(history), len(brute.records))
                if rng.random() < read_rate:
                    self.assertEqual(history.history(), brute.history(), round_number)
            self.assertEqual(history.history(), brute.history())
            self.assertEqual(history.by_day(), brute.by_day())
            self.assertEqual(history.by_song(), brute.by_song())


class TestMusicPlaylist(unittest.TestCase):
    def test_add_and_remove(self):
        playlist = MusicPlaylist()
        self.assertEqual(playlist.songs(), [])
        self.assertEqual([playlist.add(s) for s in "CABA"], [True, True, True, False])
        self.assertEqual(playlist.songs(), ["C", "A", "B"])
        self.assertIs(playlist.remove("A"), True)
        self.assertIs(playlist.remove("A"), False)
        self.assertEqual(playlist.songs(), ["C", "B"])
        playlist.add("A")
        self.assertEqual(playlist.songs(), ["C", "B", "A"])

    def test_result_is_a_copy(self):
        playlist = MusicPlaylist()
        playlist.add("A")
        playlist.songs().clear()
        self.assertEqual(playlist.songs(), ["A"])

    def test_bad_songs(self):
        playlist = MusicPlaylist()
        for song in BAD_SONGS:
            with self.subTest(song=song):
                self.assertRaises(ValueError, playlist.add, song)
                self.assertRaises(ValueError, playlist.remove, song)

    def test_shuffle_of_zero_and_one_song(self):
        playlist = MusicPlaylist()
        playlist.shuffle()
        self.assertEqual(playlist.songs(), [])
        playlist.add("A")
        playlist.shuffle()
        self.assertEqual(playlist.songs(), ["A"])

    def test_shuffle_keeps_the_songs_and_works_with_edits(self):
        playlist = MusicPlaylist(random.Random(3))
        names = [f"s{i}" for i in range(200)]
        for name in names:
            playlist.add(name)
        playlist.shuffle()
        shuffled = playlist.songs()
        self.assertNotEqual(shuffled, names)
        self.assertEqual(sorted(shuffled), sorted(names))
        playlist.remove("s0")
        playlist.add("new")
        self.assertIs(playlist.add("s5"), False)
        self.assertEqual(playlist.songs(), [s for s in shuffled if s != "s0"] + ["new"])

    def test_every_arrangement_is_about_equally_likely(self):
        rng = random.Random(2026)
        counts = Counter()
        for _ in range(12_000):
            playlist = MusicPlaylist(rng)
            for song in "ABC":
                playlist.add(song)
            playlist.shuffle()
            counts["".join(playlist.songs())] += 1
        self.assertEqual(len(counts), 6)
        # Each count has mean 2000 and standard deviation about 41.
        for arrangement, count in counts.items():
            self.assertTrue(1750 <= count <= 2250, (arrangement, count))


if __name__ == "__main__":
    unittest.main()
