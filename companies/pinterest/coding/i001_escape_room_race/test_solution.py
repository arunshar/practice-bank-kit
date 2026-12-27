import random
import time
import unittest
from itertools import product

from solution import (
    Game,
    GameSecondDesign,
    GameThirdDesign,
    RaceTracker,
    RoomCounter,
)

FULL_GAMES = (Game, GameSecondDesign, GameThirdDesign)
ALL_GAMES = FULL_GAMES + (RoomCounter,)


class BruteForce:
    """Logs every arrival and sorts the whole field for each question."""

    def __init__(self, n_rooms, n_players):
        self.n_rooms = n_rooms
        self.state = {p: (0, p) for p in range(n_players)}
        self.clock = n_players

    def move(self, p):
        room = self.state[p][0]
        if room + 1 < self.n_rooms:
            self.state[p] = (room + 1, self.clock)
            self.clock += 1

    def people(self, room):
        return sum(1 for r, _ in self.state.values() if r == room)

    def top(self, k):
        order = sorted(self.state, key=lambda p: (-self.state[p][0], self.state[p][1]))
        return order[:k]


def play(game, moves):
    for p in moves:
        game.proceedToNextRoom(p)
    return game


class TestExamples(unittest.TestCase):
    def test_source_example_1(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(5, 3), [0, 1, 2, 0])
                self.assertEqual(game.getTop(2), [0, 1])
                self.assertEqual(game.getPeople(1), 2)
                self.assertEqual(game.getPeople(2), 1)

    def test_source_example_1_headcounts_only(self):
        game = play(RoomCounter(5, 3), [0, 1, 2, 0])
        self.assertEqual([game.getPeople(r) for r in range(5)], [0, 2, 1, 0, 0])

    def test_source_example_2(self):
        race = RaceTracker(["A", "B"], last_room=5)
        race.advance("A")
        race.advance("B")
        self.assertEqual(race.get_room("A"), 1)
        self.assertEqual(race.get_room("B"), 1)
        self.assertEqual(race.leaderboard(2), ["A", "B"])

    def test_own_example_3(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(4, 4), [2, 3, 0, 3, 2])
                self.assertEqual(game.getTop(3), [3, 2, 0])
                self.assertEqual(game.getTop(10), [3, 2, 0, 1])
                self.assertEqual(game.getPeople(0), 1)
                self.assertEqual(game.getPeople(3), 0)


class TestRanking(unittest.TestCase):
    def test_start_order_is_id_order(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                self.assertEqual(cls(3, 4).getTop(4), [0, 1, 2, 3])

    def test_arrival_beats_smaller_id(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                self.assertEqual(play(cls(3, 3), [2, 1, 0]).getTop(3), [2, 1, 0])

    def test_arrival_in_current_room_counts_not_earlier_rooms(self):
        # Player 0 enters room 1 first, but player 1 enters room 2 first.
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                self.assertEqual(play(cls(4, 2), [0, 1, 1, 0]).getTop(2), [1, 0])

    def test_every_cut_across_room_borders(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(4, 5), [4, 4, 1, 3, 1, 0])
                full = [4, 1, 3, 0, 2]
                for k in range(8):
                    self.assertEqual(game.getTop(k), full[:k])

    def test_repeated_calls_do_not_change_state(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(4, 3), [1, 1, 2])
                first = game.getTop(3)
                first.append(99)
                self.assertEqual(game.getTop(3), [1, 2, 0])
                self.assertEqual(game.getTop(3), [1, 2, 0])

    def test_empty_room_between_occupied_rooms_and_refill(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(5, 2), [0, 0, 0])
                self.assertEqual(game.getTop(2), [0, 1])
                self.assertEqual([game.getPeople(r) for r in range(5)], [1, 0, 0, 1, 0])
                play(game, [1, 1])
                self.assertEqual(game.getTop(2), [0, 1])
                play(game, [1, 1])
                self.assertEqual(game.getTop(2), [1, 0])

    def test_two_games_do_not_share_state(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                one, two = cls(3, 2), cls(3, 2)
                one.proceedToNextRoom(1)
                self.assertEqual(two.getTop(2), [0, 1])
                self.assertEqual(two.getPeople(1), 0)


class TestBlockBorders(unittest.TestCase):
    def test_every_short_game(self):
        # All 3 ** 7 move orders of three players, so each player leaves from the
        # front, the middle and the back, and joins empty and occupied rooms.
        for moves in product(range(3), repeat=7):
            brute = BruteForce(4, 3)
            for p in moves:
                brute.move(p)
            for cls in FULL_GAMES:
                game = play(cls(4, 3), moves)
                self.assertEqual(game.getTop(3), brute.top(3), (cls.__name__, moves))
                self.assertEqual(
                    [game.getPeople(r) for r in range(4)],
                    [brute.people(r) for r in range(4)],
                )


class TestLastRoom(unittest.TestCase):
    def test_move_in_last_room_changes_nothing(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(3, 3), [2, 2, 0, 0])
                play(game, [2, 2, 2])
                self.assertEqual(game.getTop(3), [2, 0, 1])
                self.assertEqual([game.getPeople(r) for r in range(3)], [1, 0, 2])

    def test_headcount_only_version(self):
        game = play(RoomCounter(2, 2), [0, 0, 0])
        self.assertEqual([game.getPeople(0), game.getPeople(1)], [1, 1])

    def test_single_room(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = play(cls(1, 2), [1, 1])
                self.assertEqual(game.getTop(2), [0, 1])
                self.assertEqual(game.getPeople(0), 2)

    def test_tracker_last_room_is_inclusive(self):
        race = RaceTracker(["A", "B"], last_room=2)
        for _ in range(2):
            race.advance("B")
        self.assertEqual(race.get_room("B"), 2)
        for _ in range(2):
            race.advance("A")
        race.advance("B")
        self.assertEqual(race.get_room("B"), 2)
        self.assertEqual(race.leaderboard(5), ["B", "A"])

    def test_tracker_with_only_room_zero(self):
        race = RaceTracker(["A", "B"], last_room=0)
        race.advance("B")
        self.assertEqual(race.get_room("B"), 0)
        self.assertEqual(race.leaderboard(2), ["A", "B"])


class TestValidation(unittest.TestCase):
    def test_no_players(self):
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = cls(2, 0)
                self.assertEqual(game.getTop(3), [])
                self.assertEqual(game.getPeople(0), 0)
                with self.assertRaises(ValueError):
                    game.proceedToNextRoom(0)
        self.assertEqual(RaceTracker([], last_room=1).leaderboard(1), [])

    def test_bad_sizes(self):
        for cls in ALL_GAMES:
            for args in ((0, 1), (-1, 1), (2, -1), (2.0, 1), (2, True)):
                with self.subTest(cls=cls.__name__, args=args):
                    with self.assertRaises(ValueError):
                        cls(*args)

    def test_bad_player_and_room(self):
        for cls in ALL_GAMES:
            game = cls(3, 2)
            for bad in (-1, 2, "0", None, True):
                with self.subTest(cls=cls.__name__, player=bad):
                    with self.assertRaises(ValueError):
                        game.proceedToNextRoom(bad)
            for bad in (-1, 3, 1.0):
                with self.subTest(cls=cls.__name__, room=bad):
                    with self.assertRaises(ValueError):
                        game.getPeople(bad)
            self.assertEqual([game.getPeople(r) for r in range(3)], [2, 0, 0])

    def test_bad_k(self):
        for cls in FULL_GAMES:
            for bad in (-1, 1.5, None):
                with self.subTest(cls=cls.__name__, k=bad):
                    with self.assertRaises(ValueError):
                        cls(3, 2).getTop(bad)

    def test_tracker_errors(self):
        with self.assertRaises(ValueError):
            RaceTracker(["A", "A"], last_room=3)
        with self.assertRaises(ValueError):
            RaceTracker(["A"], last_room=-1)
        race = RaceTracker(["A"], last_room=3)
        with self.assertRaises(ValueError):
            race.advance("Z")
        with self.assertRaises(ValueError):
            race.get_room("Z")
        with self.assertRaises(ValueError):
            race.leaderboard(-1)

    def test_tracker_rejects_unhashable_names(self):
        with self.assertRaises(ValueError):
            RaceTracker([["A"]], last_room=3)
        race = RaceTracker(["A"], last_room=3)
        for call in (race.advance, race.get_room):
            with self.assertRaises(ValueError):
                call(["A"])
        self.assertEqual(race.get_room("A"), 0)

    def test_non_ascii_digits_are_not_player_ids(self):
        # The two strings below are other ways to write the digit 1.
        for cls in ALL_GAMES:
            for bad in ("\u0661", "\uff11"):
                with self.subTest(cls=cls.__name__), self.assertRaises(ValueError):
                    cls(3, 2).proceedToNextRoom(bad)
        race = RaceTracker(["1", "\uff11"], last_room=2)
        race.advance("\uff11")
        self.assertEqual(race.leaderboard(2), ["\uff11", "1"])


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(20261226)
        for _ in range(250):
            n_rooms, n_players = rng.randint(1, 7), rng.randint(1, 7)
            brute = BruteForce(n_rooms, n_players)
            games = [cls(n_rooms, n_players) for cls in ALL_GAMES]
            names = [f"p{i}" for i in range(n_players)]
            race = RaceTracker(names, last_room=n_rooms - 1)
            for _ in range(rng.randint(0, 45)):
                p = rng.randrange(n_players)
                brute.move(p)
                race.advance(names[p])
                for game in games:
                    game.proceedToNextRoom(p)
                k = rng.randint(0, n_players + 1)
                want = brute.top(k)
                counts = [brute.people(r) for r in range(n_rooms)]
                for game in games:
                    self.assertEqual([game.getPeople(r) for r in range(n_rooms)], counts)
                for game in games[:3]:
                    self.assertEqual(game.getTop(k), want, type(game).__name__)
                self.assertEqual(race.leaderboard(k), [names[i] for i in want])
                self.assertEqual(race.get_room(names[p]), brute.state[p][0])


class TestScale(unittest.TestCase):
    def test_empty_rooms_do_not_slow_the_leaderboard(self):
        for cls in (Game, GameSecondDesign):
            with self.subTest(cls=cls.__name__):
                game = play(cls(100_000, 2), [1] * 90_000)
                start = time.perf_counter()
                for _ in range(500):
                    self.assertEqual(game.getTop(2), [1, 0])
                self.assertLess(time.perf_counter() - start, 1.0)

    def test_moves_from_a_crowded_room_stay_fast(self):
        n = 20_000
        for cls in FULL_GAMES:
            with self.subTest(cls=cls.__name__):
                game = cls(3, n)
                start = time.perf_counter()
                play(game, range(n - 1, -1, -1))
                self.assertLess(time.perf_counter() - start, 1.0)
                self.assertEqual(game.getTop(3), [n - 1, n - 2, n - 3])
                self.assertEqual(game.getPeople(1), n)


if __name__ == "__main__":
    unittest.main()
