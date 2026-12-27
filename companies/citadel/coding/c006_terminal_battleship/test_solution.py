"""Tests for c006. They use only the public names of the module solution."""

import io
import random
import unittest
from contextlib import redirect_stdout
from unittest import mock

from solution import (
    AttackResult,
    Game,
    GameError,
    Orientation,
    Outcome,
    Phase,
    Position,
    main,
    parse_placement,
    parse_position,
    play,
    render_view,
)

H = Orientation.HORIZONTAL
V = Orientation.VERTICAL
A, B = "Ann", "Bob"
FLEET = [("Cutter", 2), ("Buoy", 1)]


def new_game(rows=3, cols=4, fleet=FLEET, **options):
    return Game(rows, cols, fleet, players=(A, B), **options)


def active_game(**options):
    """Both players hold the cells (0,0) (0,1) for Cutter and (2,3) for Buoy."""
    game = new_game(**options)
    for player in (A, B):
        game.place_ship(player, "Cutter", Position(0, 0), H)
        game.place_ship(player, "Buoy", Position(2, 3), V)
        game.mark_ready(player)
    game.start(A)
    return game


def snapshot(game):
    return game.get_view(A), game.get_view(B)


class GameCase(unittest.TestCase):
    def assert_rejected(self, game, action, *args):
        before = snapshot(game)
        with self.assertRaises(GameError):
            action(*args)
        self.assertEqual(snapshot(game), before)


class ConfigTest(GameCase):
    def test_bad_configurations(self):
        bad = [
            (0, 4, FLEET),
            (3, 0, FLEET),
            (-3, 4, FLEET),
            (True, 4, [("Buoy", 1)]),
            (3.0, 4, FLEET),
            (3, 4, []),
            (3, 4, [("Buoy", 0)]),
            (3, 4, [("Buoy", -1)]),
            (3, 4, [("Buoy", True)]),
            (3, 4, [("Buoy", 1.0)]),
            (3, 4, [("Long", 5)]),
            (3, 4, [("Same", 1), ("Same", 2)]),
            (3, 4, [(" ", 1)]),
            (3, 4, [(7, 1)]),
            (2, 2, [("One", 2), ("Two", 2), ("Three", 1)]),
            (3, 4, None),
            (3, 4, [5]),
            (3, 4, [([], 1)]),
            (None, 4, FLEET),
        ]
        for rows, cols, fleet in bad:
            with self.subTest(rows=rows, cols=cols, fleet=fleet):
                with self.assertRaises(ValueError):
                    Game(rows, cols, fleet)

    def test_bad_players(self):
        for players in [(A,), (A, A), (A, B, "Cy"), (A, ""), (A, 2), None, (A, [])]:
            with self.subTest(players=players):
                with self.assertRaises(ValueError):
                    Game(3, 4, FLEET, players=players)

    def test_new_game_state(self):
        game = new_game()
        self.assertEqual(game.players, (A, B))
        self.assertEqual(game.fleet, (("Cutter", 2), ("Buoy", 1)))
        self.assertIs(game.phase, Phase.SETUP)
        self.assertIsNone(game.current_player)
        self.assertIsNone(game.winner)

    def test_fleet_may_fill_the_board(self):
        game = Game(1, 3, [("Cutter", 2), ("Buoy", 1)], players=(A, B))
        game.place_ship(A, "Cutter", Position(0, 0), H)
        game.place_ship(A, "Buoy", Position(0, 2), H)
        self.assertEqual(game.get_view(A).own_grid, ("SSS",))

    def test_fleet_argument_is_copied(self):
        fleet = [("Buoy", 1)]
        game = new_game(fleet=fleet)
        fleet.append(("Extra", 1))
        self.assertEqual(game.fleet, (("Buoy", 1),))


class PlacementTest(GameCase):
    def test_exact_fit_and_one_past_the_edge(self):
        game = new_game()
        self.assert_rejected(game, game.place_ship, A, "Cutter", Position(0, 3), H)
        self.assert_rejected(game, game.place_ship, A, "Cutter", Position(2, 0), V)
        game.place_ship(A, "Cutter", Position(0, 2), H)
        self.assertEqual(game.get_view(A).own_grid, ("..SS", "....", "...."))
        game.place_ship(B, "Cutter", Position(1, 0), V)
        self.assertEqual(game.get_view(B).own_grid, ("....", "S...", "S..."))

    def test_bad_starts(self):
        game = new_game()
        for start in [
            Position(-1, 0),
            Position(0, -1),
            Position(3, 0),
            Position(0, 4),
            Position(True, 0),
            Position(0.0, 0),
            Position("0", 0),
            (0, 0),
            None,
        ]:
            with self.subTest(start=start):
                self.assert_rejected(game, game.place_ship, A, "Buoy", start, H)
        self.assert_rejected(game, game.place_ship, A, "Buoy", Position(0, 0), "H")

    def test_overlap_is_rejected_and_touching_is_allowed(self):
        game = new_game()
        game.place_ship(A, "Cutter", Position(0, 0), H)
        self.assert_rejected(game, game.place_ship, A, "Buoy", Position(0, 1), H)
        game.place_ship(A, "Buoy", Position(0, 2), H)
        self.assertEqual(game.get_view(A).own_grid[0], "SSS.")

    def test_failed_overlap_leaves_free_cells_free(self):
        game = new_game()
        game.place_ship(A, "Buoy", Position(0, 1), H)
        self.assert_rejected(game, game.place_ship, A, "Cutter", Position(0, 0), H)
        game.place_ship(A, "Cutter", Position(0, 0), V)
        self.assertEqual(game.get_view(A).own_grid, ("SS..", "S...", "...."))

    def test_no_touching_variant(self):
        # The Buoy sits in the middle, so all eight neighbours are closed.
        for row in range(5):
            for col in range(5):
                game = Game(5, 5, [("Buoy", 1), ("Raft", 1)], (A, B), allow_touching=False)
                game.place_ship(A, "Buoy", Position(2, 2), H)
                spot = Position(row, col)
                with self.subTest(spot=spot):
                    if max(abs(row - 2), abs(col - 2)) <= 1:
                        self.assert_rejected(game, game.place_ship, A, "Raft", spot, H)
                    else:
                        game.place_ship(A, "Raft", spot, H)

    def test_unknown_and_repeated_ships(self):
        game = new_game()
        for name in ("Canoe", "cutter", "", None, ["Buoy"]):
            with self.subTest(name=name):
                self.assert_rejected(game, game.place_ship, A, name, Position(0, 0), H)
        game.place_ship(A, "Buoy", Position(0, 0), H)
        self.assert_rejected(game, game.place_ship, A, "Buoy", Position(1, 1), H)

    def test_clear_ships(self):
        game = new_game()
        game.place_ship(A, "Buoy", Position(0, 0), H)
        game.place_ship(B, "Buoy", Position(0, 0), H)
        game.clear_ships(A)
        self.assertEqual(game.get_view(A).own_grid[0], "....")
        self.assertEqual(game.get_view(B).own_grid[0], "S...")
        self.assert_rejected(game, game.mark_ready, A)
        game.place_ship(A, "Buoy", Position(0, 0), H)

    def test_ready_rules(self):
        game = new_game()
        self.assert_rejected(game, game.mark_ready, A)
        game.place_ship(A, "Cutter", Position(0, 0), H)
        self.assert_rejected(game, game.mark_ready, A)
        game.place_ship(A, "Buoy", Position(2, 3), H)
        game.mark_ready(A)
        self.assert_rejected(game, game.mark_ready, A)
        self.assert_rejected(game, game.clear_ships, A)
        self.assert_rejected(game, game.place_ship, A, "Buoy", Position(1, 1), H)
        self.assert_rejected(game, game.start, A)
        game.place_ship(B, "Cutter", Position(0, 0), H)
        game.place_ship(B, "Buoy", Position(2, 3), H)
        self.assert_rejected(game, game.start, A)
        game.mark_ready(B)
        self.assert_rejected(game, game.start, "Cy")
        game.start(B)
        self.assertEqual(game.current_player, B)
        self.assertIs(game.phase, Phase.ACTIVE)


class AttackTest(GameCase):
    def test_example_match(self):
        game = active_game()
        steps = [
            (A, (0, 0), Outcome.HIT, None),
            (B, (1, 1), Outcome.MISS, None),
            (A, (0, 1), Outcome.SUNK, "Cutter"),
            (B, (2, 3), Outcome.SUNK, "Buoy"),
            (A, (2, 3), Outcome.WIN, "Buoy"),
        ]
        for player, cell, outcome, sunk in steps:
            self.assertEqual(game.current_player, player)
            self.assertEqual(
                game.attack(player, Position(*cell)),
                AttackResult(Position(*cell), outcome, sunk),
            )
        self.assertIs(game.phase, Phase.FINISHED)
        self.assertEqual(game.winner, A)
        self.assertIsNone(game.current_player)
        view = game.get_view(A)
        self.assertEqual(view.own_grid, ("SS..", ".o..", "...X"))
        self.assertEqual(view.target_grid, ("XX..", "....", "...X"))
        self.assertEqual(view.sunk_opponent_ships, ("Cutter", "Buoy"))
        self.assertEqual(game.get_view(B).sunk_opponent_ships, ("Buoy",))

    def test_rejected_attacks_keep_the_turn(self):
        game = active_game()
        self.assert_rejected(game, game.attack, B, Position(0, 0))
        self.assert_rejected(game, game.attack, "Cy", Position(0, 0))
        for target in [
            Position(-1, 0), Position(0, -1), Position(3, 0), Position(0, 4),
            Position(False, 0), (0, 0), None,
        ]:
            with self.subTest(target=target):
                self.assert_rejected(game, game.attack, A, target)
        game.attack(A, Position(0, 0))
        game.attack(B, Position(1, 1))
        self.assert_rejected(game, game.attack, A, Position(0, 0))
        game.attack(A, Position(1, 1))
        self.assert_rejected(game, game.attack, B, Position(1, 1))

    def test_wrong_phase(self):
        game = new_game()
        self.assert_rejected(game, game.attack, A, Position(0, 0))
        game = active_game()
        self.assert_rejected(game, game.start, A)
        self.assert_rejected(game, game.place_ship, A, "Buoy", Position(1, 1), H)
        self.assert_rejected(game, game.clear_ships, A)
        self.assert_rejected(game, game.mark_ready, A)
        for cell, reply in [((0, 0), (0, 0)), ((0, 1), (0, 1)), ((2, 3), None)]:
            game.attack(A, Position(*cell))
            if reply:
                game.attack(B, Position(*reply))
        for player in (A, B):
            self.assert_rejected(game, game.attack, player, Position(1, 1))
        self.assert_rejected(game, game.start, A)

    def test_view_hides_ships(self):
        game = active_game()
        self.assertEqual(game.get_view(A).target_grid, ("....",) * 3)
        game.attack(A, Position(0, 0))
        self.assertEqual(game.get_view(A).target_grid, ("X...", "....", "...."))
        self.assertEqual(game.get_view(A).sunk_opponent_ships, ())
        self.assertNotIn("S", "".join(game.get_view(B).target_grid))
        with self.assertRaises(GameError):
            game.get_view("Cy")

    def test_old_view_does_not_change(self):
        game = active_game()
        old = game.get_view(B)
        game.attack(A, Position(0, 0))
        self.assertEqual(old.own_grid[0], "SS..")

    def test_extra_turn_variant(self):
        game = active_game(extra_turn_on_hit=True)
        game.attack(A, Position(0, 0))
        self.assertEqual(game.current_player, A)
        game.attack(A, Position(0, 1))  # a sinking hit keeps the turn too
        self.assertEqual(game.current_player, A)
        self.assert_rejected(game, game.attack, A, Position(0, 1))
        game.attack(A, Position(1, 1))
        self.assertEqual(game.current_player, B)


class ParserTest(unittest.TestCase):
    def test_positions(self):
        self.assertEqual(parse_position("3 5"), Position(2, 4))
        self.assertEqual(parse_position("  1\t12 "), Position(0, 11))
        self.assertEqual(parse_position("03 1"), Position(2, 0))
        self.assertEqual(parse_position("0" * 5000 + "3 1"), Position(2, 0))
        self.assertEqual(parse_position("1000000 1"), Position(999_999, 0))

    def test_bad_positions(self):
        for text in [
            "", "3", "3 5 1", "0 1", "1 0", "-1 2", "+1 2", "1.0 2", "1_0 2",
            "a 1", "3,5", "\u0663 1", "1 \u00b2", "9" * 5000 + " 1", "9" * 19 + " 1", "0" * 30 + " 1", "\uff13 1",
        ]:
            with self.subTest(text=text[:20]):
                with self.assertRaises(ValueError):
                    parse_position(text)

    def test_placements(self):
        self.assertEqual(parse_placement("1 2 H"), (Position(0, 1), H))
        self.assertEqual(parse_placement(" 2 1 v "), (Position(1, 0), V))
        for text in ["", "1 2", "1 2 X", "1 2 HV", "0 2 H", "1 2 H 3", "H 1 2"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_placement(text)


class Script:
    """Feeds typed lines to play and records prompts and output in order."""

    def __init__(self, lines):
        self.lines = list(lines)
        self.used = 0
        self.log = []
        self.before_line = []  # everything shown before each typed line

    def read_line(self, prompt=""):
        self.before_line.append("\n".join(self.log))
        self.log.append(prompt)
        if self.used == len(self.lines):
            raise EOFError
        self.used += 1
        return self.lines[self.used - 1]

    def write(self, text=""):
        self.log.append(text)


# An empty string is the Enter key at a hand-over.
SETUP = ["1 1 H", "3 4 V", "", "1 1 H", "3 4 V", ""]
WIN_FOR_ANN = SETUP + ["1 1", "", "2 2", "", "1 2", "", "3 4", "", "3 4"]


class TerminalTest(unittest.TestCase):
    def run_script(self, lines, **options):
        game = new_game(**options)
        script = Script(lines)
        return game, script, play(game, script.read_line, script.write)

    def test_full_game(self):
        game, script, winner = self.run_script(WIN_FOR_ANN)
        self.assertEqual(winner, A)
        self.assertEqual(game.winner, A)
        self.assertEqual(script.used, len(WIN_FOR_ANN))
        text = "\n".join(script.log)
        for word in ("MISS", "HIT", "SUNK", "WIN"):
            self.assertIn(word, text)

    def test_second_player_can_win(self):
        lines = SETUP + ["2 1", "", "1 1", "", "2 2", "", "1 2", "", "2 3", "", "3 4"]
        self.assertEqual(self.run_script(lines)[2], B)

    def test_bad_lines_are_asked_again(self):
        lines = [
            "hello", "1 4 H", "0 1 H", "1 1 H", "1 1 H", "3 4 V", "",
            "1 1 H", "3 4 V", "",
            "", "9 9", "0 0", "1 1", "", "2 2", "", "1 1", "1 2", "", "3 4", "", "3 4",
        ]
        game, script, winner = self.run_script(lines)
        self.assertEqual(winner, A)
        self.assertEqual(script.used, len(lines))

    def test_reset_starts_the_fleet_again(self):
        lines = ["2 1 H", "RESET", "1 1 H", "3 4 V", ""] + WIN_FOR_ANN[3:]
        game, script, winner = self.run_script(lines)
        self.assertEqual(winner, A)
        self.assertEqual(script.used, len(lines))
        self.assertEqual(game.get_view(A).own_grid, ("SS..", ".o..", "...X"))

    def test_quit_and_end_of_input(self):
        for cut in range(len(WIN_FOR_ANN)):
            for tail in ([], [" Quit "]):
                with self.subTest(cut=cut, tail=tail):
                    game, script, winner = self.run_script(WIN_FOR_ANN[:cut] + tail)
                    self.assertIsNone(winner)
                    self.assertIsNone(game.winner)
                    self.assertEqual(script.used, cut + len(tail))

    def test_quit_stops_at_once_at_every_prompt(self):
        # Valid lines follow the word, so ignoring it would use them up.
        for cut in range(len(WIN_FOR_ANN)):
            for word in ("quit", " QUIT ", "Quit\t"):
                with self.subTest(cut=cut, word=word):
                    lines = WIN_FOR_ANN[:cut] + [word] + WIN_FOR_ANN[cut:]
                    game, script, winner = self.run_script(lines)
                    self.assertIsNone(winner)
                    self.assertEqual(script.used, cut + 1)

    def test_screen_is_blank_before_each_hand_over(self):
        game, script, _ = self.run_script(WIN_FOR_ANN)
        hand_overs = [i for i, line in enumerate(WIN_FOR_ANN) if line == ""]
        for i in hand_overs:
            shown = script.before_line[i]
            # 41 line ends in a row leave 40 blank lines.
            self.assertIn("\n" * 41, shown)
            after_blank = shown.rsplit("\n" * 40, 1)[1]
            # Only a short message may follow the blank lines, never a board.
            self.assertLessEqual(len(after_blank.strip().splitlines()), 2)

    def test_attacker_sees_the_rendered_view(self):
        game, script, _ = self.run_script(SETUP)
        self.assertIn(render_view(game.get_view(A)), script.before_line[len(SETUP)])

    def test_extra_turn_needs_no_hand_over(self):
        lines = SETUP + ["1 1", "1 2", "2 2", "", "2 2", "", "3 4"]
        game, script, winner = self.run_script(lines, extra_turn_on_hit=True)
        self.assertEqual(winner, A)
        self.assertEqual(script.used, len(lines))

    def test_play_needs_a_new_game(self):
        used = new_game()
        used.place_ship(B, "Buoy", Position(0, 0), H)
        for game in (used, active_game()):
            script = Script(WIN_FOR_ANN)
            with self.assertRaises(ValueError):
                play(game, script.read_line, script.write)
            self.assertEqual(script.used, 0)

    def test_render_view_shows_labels_and_rows(self):
        game = active_game()
        game.attack(A, Position(0, 0))
        game.attack(B, Position(1, 1))
        lines = [line.split() for line in render_view(game.get_view(A)).splitlines()]
        self.assertEqual(lines.count(["1", "2", "3", "4"]), 2)
        self.assertIn(["1", "X", ".", ".", "."], lines)
        self.assertIn(["1", "S", "S", ".", "."], lines)
        self.assertIn(["2", ".", "o", ".", "."], lines)
        self.assertIn(["3", ".", ".", ".", "S"], lines)

    def test_main_plays_the_default_game(self):
        place = ["1 1 H", "2 1 H", "3 1 H", "4 1 H", "5 1 H", ""]
        ship_cells = [
            (row, col)
            for row, length in enumerate((5, 4, 3, 3, 2), start=1)
            for col in range(1, length + 1)
        ]
        water = [(row, col) for row in (9, 10) for col in range(1, 11)]
        lines = place + place
        for i, (row, col) in enumerate(ship_cells):
            lines.append(f"{row} {col}")
            if i < len(ship_cells) - 1:
                lines += ["", f"{water[i][0]} {water[i][1]}", ""]
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=lines) as typed:
            with redirect_stdout(out):
                main()
        self.assertEqual(typed.call_count, len(lines))
        self.assertIn("Player 1 wins", out.getvalue())


class Reference:
    """A slow model that keeps plain lists and scans them for each question."""

    def __init__(self, rows, cols, fleet, extra, touching):
        self.rows, self.cols, self.fleet = rows, cols, dict(fleet)
        self.extra, self.touching = extra, touching
        self.ships = {A: [], B: []}  # lists of (name, cells)
        self.shots = {A: [], B: []}  # cells attacked on that player's board
        self.turn, self.winner = A, None

    def place(self, player, name, row, col, across):
        if any(n == name for n, _ in self.ships[player]):
            return False
        cells = [
            (row, col + i) if across else (row + i, col)
            for i in range(self.fleet[name])
        ]
        board = [(r, c) for r in range(self.rows) for c in range(self.cols)]
        if any(cell not in board for cell in cells):
            return False
        gap = 0 if self.touching else 1
        for _, others in self.ships[player]:
            for r, c in cells:
                for r2, c2 in others:
                    if max(abs(r - r2), abs(c - c2)) <= gap:
                        return False
        self.ships[player].append((name, cells))
        return True

    def attack(self, player, row, col):
        """Return (outcome, sunk ship), or None when the attack is illegal."""
        other = B if player == A else A
        if self.winner or player != self.turn or (row, col) in self.shots[other]:
            return None
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return None
        self.shots[other].append((row, col))
        name, cells = next(
            ((n, cs) for n, cs in self.ships[other] if (row, col) in cs), (None, None)
        )
        if name is None:
            self.turn = other
            return Outcome.MISS, None
        if not self.extra:
            self.turn = other
        if any(cell not in self.shots[other] for cell in cells):
            return Outcome.HIT, None
        if all(c in self.shots[other] for _, cs in self.ships[other] for c in cs):
            self.winner, self.turn = player, None
            return Outcome.WIN, name
        return Outcome.SUNK, name

    def grid(self, player, reveal):
        ship_cells = [c for _, cs in self.ships[player] for c in cs]
        def mark(cell):
            if cell in self.shots[player]:
                return "X" if cell in ship_cells else "o"
            return "S" if reveal and cell in ship_cells else "."
        return tuple(
            "".join(mark((r, c)) for c in range(self.cols)) for r in range(self.rows)
        )


class RandomizedTest(GameCase):
    def check_same(self, game, ref):
        for player, other in ((A, B), (B, A)):
            view = game.get_view(player)
            self.assertEqual(view.own_grid, ref.grid(player, True))
            self.assertEqual(view.target_grid, ref.grid(other, False))
            self.assertEqual(view.winner, ref.winner)

    def test_random_games_match_the_reference(self):
        rng = random.Random(20261221)
        finished = 0
        for _ in range(150):
            rows, cols = rng.randint(1, 5), rng.randint(1, 5)
            count = rng.randint(1, 3)
            fleet = [(f"ship{i}", rng.randint(1, max(rows, cols))) for i in range(count)]
            if sum(n for _, n in fleet) > rows * cols:
                continue
            extra, touching = rng.random() < 0.5, rng.random() < 0.7
            game = new_game(rows, cols, fleet, extra_turn_on_hit=extra, allow_touching=touching)
            ref = Reference(rows, cols, fleet, extra, touching)
            for player in (A, B):
                for _ in range(60):
                    name = rng.choice(fleet)[0]
                    row, col = rng.randint(-1, rows), rng.randint(-1, cols)
                    across = rng.random() < 0.5
                    args = (player, name, Position(row, col), H if across else V)
                    if ref.place(player, name, row, col, across):
                        game.place_ship(*args)
                    else:
                        self.assert_rejected(game, game.place_ship, *args)
            self.check_same(game, ref)
            if any(len(ref.ships[p]) < count for p in (A, B)):
                continue
            game.mark_ready(A)
            game.mark_ready(B)
            game.start(A)
            while ref.winner is None:
                player = rng.choice((A, B))
                row, col = rng.randint(-1, rows), rng.randint(-1, cols)
                expected = ref.attack(player, row, col)
                spot = Position(row, col)
                if expected is None:
                    self.assert_rejected(game, game.attack, player, spot)
                else:
                    self.assertEqual(
                        game.attack(player, spot), AttackResult(spot, *expected)
                    )
                self.assertEqual(game.current_player, ref.turn)
            self.check_same(game, ref)
            finished += 1
        self.assertGreater(finished, 40)


if __name__ == "__main__":
    unittest.main()
