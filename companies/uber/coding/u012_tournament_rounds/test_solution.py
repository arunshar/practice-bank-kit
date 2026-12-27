import random
import unittest

from solution import (
    balanced_seeding_order,
    format_rounds,
    group_rounds,
    play_bracket,
    seeding_order,
    solve_text,
    tournament_rounds,
)


def blocks_oracle(ranks, pick):
    """Each survivor after k rounds is the best rank of one block of 2**k."""
    out, width = [], 1
    while width <= len(ranks):
        out.append([pick(ranks[s:s + width]) for s in range(0, len(ranks), width)])
        width *= 2
    return out


def replay(order):
    """Play an order where the smaller number wins and the last odd one has a bye.

    Return a list of (players, matches as sorted pairs, bye or None).
    """
    log, alive = [], list(order)
    while len(alive) > 1:
        pairs, nxt = [], []
        for i in range(0, len(alive) - 1, 2):
            pairs.append((min(alive[i], alive[i + 1]), max(alive[i], alive[i + 1])))
            nxt.append(pairs[-1][0])
        bye = alive[-1] if len(alive) % 2 else None
        if bye is not None:
            nxt.append(bye)
        log.append((alive, sorted(pairs), bye))
        alive = nxt
    return log


class TournamentRoundsTest(unittest.TestCase):
    def test_source_example(self):
        rounds = tournament_rounds([1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(rounds, [[1, 2, 3, 4, 5, 6, 7, 8], [2, 4, 6, 8], [4, 8], [8]])
        self.assertEqual(
            format_rounds(rounds), "1, 2, 3, 4, 5, 6, 7, 8\n2, 4, 6, 8\n4, 8\n8"
        )

    def test_lower_wins(self):
        self.assertEqual(
            tournament_rounds([4, 2, 1, 3], higher_wins=False), [[4, 2, 1, 3], [2, 1], [1]]
        )

    def test_one_player_ties_and_negatives(self):
        self.assertEqual(tournament_rounds([7]), [[7]])
        self.assertEqual(format_rounds([[7]]), "7")
        self.assertEqual(tournament_rounds([5, 5]), [[5, 5], [5]])
        self.assertEqual(tournament_rounds([-3, -1]), [[-3, -1], [-1]])

    def test_byes(self):
        self.assertEqual(
            tournament_rounds([1, 2, 3, 4, 9], allow_byes=True),
            [[1, 2, 3, 4, 9], [2, 4, 9], [4, 9], [9]],
        )

    def test_invalid(self):
        for bad in ([], [1, 2, 3], [1] * 6, [1, "2"], [1, 2.0], [True, 2]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                tournament_rounds(bad)
        with self.assertRaises(ValueError):
            tournament_rounds([], allow_byes=True)

    def test_input_not_changed(self):
        ranks = [3, 1, 2, 4]
        tournament_rounds(ranks)
        self.assertEqual(ranks, [3, 1, 2, 4])

    def test_random_against_blocks(self):
        rng = random.Random(12)
        for _ in range(300):
            ranks = [rng.randint(-5, 5) for _ in range(2 ** rng.randint(0, 6))]
            self.assertEqual(tournament_rounds(ranks), blocks_oracle(ranks, max))
            self.assertEqual(
                tournament_rounds(ranks, higher_wins=False), blocks_oracle(ranks, min)
            )


class PlayBracketTest(unittest.TestCase):
    def test_source_example(self):
        result = play_bracket([5, 1, 3, 7])
        self.assertEqual((result.winner_index, result.winner_rank), (3, 7))
        self.assertEqual(result.rounds, [[(0, 1, 0), (2, 3, 3)], [(0, 3, 3)]])
        self.assertEqual(solve_text("4\n5 1 3 7\n"), "3 7\n2 (0,1,0) (2,3,3)\n1 (0,3,3)")

    def test_one_player(self):
        self.assertEqual(play_bracket([9]), (0, 9, []))
        self.assertEqual(solve_text("1\n0"), "0 0")

    def test_first_player_wins_tie(self):
        self.assertEqual(
            play_bracket([4, 4, 4, 4]).rounds, [[(0, 1, 0), (2, 3, 2)], [(0, 2, 0)]]
        )

    def test_custom_rule(self):
        lower = play_bracket([5, 1, 3, 7], first_wins=lambda a, b: a <= b)
        self.assertEqual((lower.winner_index, lower.winner_rank), (1, 1))
        # An upset rule: an odd rank beats an even rank, else the larger wins.
        upset = play_bracket(
            [8, 3, 2, 6], first_wins=lambda a, b: (a % 2, a) >= (b % 2, b)
        )
        self.assertEqual(upset.rounds, [[(0, 1, 1), (2, 3, 3)], [(1, 3, 1)]])

    def test_rule_without_a_fixed_order(self):
        # Rock, paper, scissors: no rank is the best, so the bracket decides.
        beats = lambda a, b: (a - b) % 3 != 2
        result = play_bracket([0, 1, 2, 0], first_wins=beats)
        self.assertEqual(result.rounds, [[(0, 1, 1), (2, 3, 3)], [(1, 3, 1)]])
        result = play_bracket([0, 2, 1, 1], first_wins=beats)
        self.assertEqual(result.rounds, [[(0, 1, 0), (2, 3, 2)], [(0, 2, 2)]])

    def test_equal_best_ranks_report_the_first_index(self):
        result = play_bracket([0, 9, 9, 0, 9, 9, 0, 9])
        self.assertEqual((result.winner_index, result.winner_rank), (1, 9))
        self.assertEqual(result.rounds[-1], [(1, 4, 1)])

    def test_invalid(self):
        for bad in ([], [1, 2, 3], [None]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                play_bracket(bad)

    def test_text_limits(self):
        self.assertEqual(solve_text("2 0 1000000000"), "1 1000000000\n1 (0,1,1)")
        bad_inputs = [
            "", "  \n", "0", "3 1 2 3", "4 1 2 3", "2 1 2 3", "2 1 -1", "2 1 x",
            "2 1 1_0", "2 1 +5", "2 1 \u0663", "\uff12 1 2", "2 1 " + "9" * 5000, "-1", "2 1 \u00b2", "2 1 1000000001",
            "262144 " + "1 " * 262144,
        ]
        for text in bad_inputs:
            with self.subTest(text=text[:20]), self.assertRaises(ValueError):
                solve_text(text)

    def test_random_against_leftmost_best(self):
        rng = random.Random(7)
        for _ in range(300):
            n = 2 ** rng.randint(0, 6)
            ranks = [rng.randint(0, 6) for _ in range(n)]

            def best(lo, hi):
                return max(range(lo, hi), key=lambda i: (ranks[i], -i))

            expected, half = [], 1
            while half < n:
                expected.append([
                    (best(s, s + half), best(s + half, s + 2 * half), best(s, s + 2 * half))
                    for s in range(0, n, 2 * half)
                ])
                half *= 2
            result = play_bracket(ranks)
            self.assertEqual(result, (best(0, n), max(ranks), expected))
            self.assertEqual(sum(map(len, result.rounds)), n - 1)

    def test_largest_size(self):
        n = 2 ** 17
        result = play_bracket(list(range(n)))
        self.assertEqual((result.winner_index, len(result.rounds)), (n - 1, 17))
        text = solve_text(f"{n}\n" + "0 " * n)
        self.assertEqual(text.split("\n")[0], "0 0")
        self.assertEqual(text.count("("), n - 1)


class SeedingTest(unittest.TestCase):
    def check_strong_survive(self, order, n):
        self.assertEqual(sorted(order), list(range(1, n + 1)))
        log = replay(order)
        size = n
        for alive, _, _ in log:
            self.assertEqual(sorted(alive), list(range(1, size + 1)))
            size = (size + 1) // 2
        self.assertEqual(size, 1)

    def test_every_small_size(self):
        for n in range(1, 260):
            with self.subTest(n=n):
                self.check_strong_survive(seeding_order(n), n)
                self.check_strong_survive(balanced_seeding_order(n), n)

    def test_balanced_pairs(self):
        for n in range(1, 260):
            for alive, pairs, bye in replay(balanced_seeding_order(n)):
                m = len(alive)
                if m % 2:
                    self.assertEqual(bye, 1)
                    expected = [(r, m + 2 - r) for r in range(2, m // 2 + 2)]
                else:
                    expected = [(r, m + 1 - r) for r in range(1, m // 2 + 1)]
                self.assertEqual(pairs, expected)

    def test_balanced_eight(self):
        pairs = [entry[1] for entry in replay(balanced_seeding_order(8))]
        self.assertEqual(
            pairs, [[(1, 8), (2, 7), (3, 6), (4, 5)], [(1, 4), (2, 3)], [(1, 2)]]
        )

    def test_round_trip_through_the_simulation(self):
        rounds = tournament_rounds(seeding_order(11), higher_wins=False, allow_byes=True)
        self.assertEqual([len(r) for r in rounds], [11, 6, 3, 2, 1])
        self.assertEqual([max(r) for r in rounds], [11, 6, 3, 2, 1])

    def test_invalid(self):
        for make in (seeding_order, balanced_seeding_order):
            for bad in (0, -4, 2.0, "3", True):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    make(bad)


class GroupRoundsTest(unittest.TestCase):
    def test_eight_players(self):
        self.assertEqual(
            group_rounds([1, 2, 3, 4, 8, 7, 6, 5]),
            [[1, 2, 3, 4, 8, 7, 6, 5], [3, 4, 8, 7], [8, 7]],
        )

    def test_short_groups_and_stop(self):
        self.assertEqual(group_rounds([2, 9]), [[2, 9]])
        self.assertEqual(group_rounds([4]), [[4]])
        self.assertEqual(group_rounds([5, 1, 4]), [[5, 1, 4], [5, 4]])
        self.assertEqual(group_rounds([1, 2, 3, 4, 0]), [[1, 2, 3, 4, 0], [3, 4, 0], [3, 4]])

    def test_ties(self):
        self.assertEqual(group_rounds([5, 5, 6, 5]), [[5, 5, 6, 5], [5, 6]])

    def test_invalid(self):
        for args in (([], 4, 2), ([1], 4, 0), ([1], 4, 4), ([1], 2, 3), (["a"], 4, 2)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                group_rounds(*args)

    def test_random(self):
        rng = random.Random(3)
        for _ in range(400):
            size = rng.randint(2, 6)
            adv = rng.randint(1, size - 1)
            ranks = [rng.randint(0, 9) for _ in range(rng.randint(1, 70))]
            expected = [ranks]
            while len(expected[-1]) > adv:
                now, nxt = expected[-1], []
                for i, rank in enumerate(now):
                    lo = i - i % size
                    ahead = sum(
                        1 for j in range(lo, min(lo + size, len(now)))
                        if now[j] > rank or (now[j] == rank and j < i)
                    )
                    if ahead < adv:
                        nxt.append(rank)
                expected.append(nxt)
            self.assertEqual(group_rounds(ranks, size, adv), expected)

    def test_groups_of_two_match_the_base_problem(self):
        ranks = [3, 8, 1, 1, 7, 2, 9, 4]
        self.assertEqual(group_rounds(ranks, 2, 1), tournament_rounds(ranks))


if __name__ == "__main__":
    unittest.main()
