import copy
import random
import unittest

from solution import (
    RoundRecord,
    instant_runoff,
    instant_runoff_rounds,
    instant_runoff_winner,
    weighted_instant_runoff_winner,
    winner_by_all_ballots,
    winner_with_at_least_half,
    winners_with_joint_elimination,
)

ABC = ["Ana", "Ben", "Cy"]
EXAMPLE_1 = (
    [["Ana", "Cy", "Ben"]] * 4 + [["Ben", "Cy", "Ana"]] * 3 + [["Cy", "Ben", "Ana"]] * 2
)
EXAMPLE_2 = [["Ana"], ["Ana"], ["Ben"], ["Cy", "Ben"]]
EXAMPLE_3 = [["Ana"]] * 3 + [["Ben"]] * 2 + [["Cy"]] * 2
JOINT = [["Ana"]] * 3 + [["Ben", "Cy"]] * 2 + [["Cy", "Ben"]] * 2


def recount(race, ballots):
    """Tally every ballot from its first choice."""
    tally = {name: 0 for name in race}
    for ballot in ballots:
        for name in ballot:
            if name in race:
                tally[name] += 1
                break
    return tally


def slow_rounds(candidates, ballots, all_ballots=False, half_is_enough=False):
    """Brute force: (list of (tallies, loser, winner)), full recount per round."""
    race = list(candidates)
    rounds = []
    while race:
        tally = recount(race, ballots)
        counted = sum(tally.values())
        if counted == 0:
            break
        total = len(ballots) if all_ballots else counted
        winners = [name for name in race if tally[name] > total / 2]
        if half_is_enough and not winners:
            winners = [name for name in race if tally[name] == total / 2]
        if winners:
            rounds.append((tally, None, winners[0]))
            break
        low = min(tally.values())
        loser = [name for name in race if tally[name] == low][-1]
        rounds.append((tally, loser, None))
        race.remove(loser)
    return rounds


def slow_joint(candidates, ballots):
    race = list(candidates)
    while True:
        tally = recount(race, ballots)
        counted = sum(tally.values())
        if counted == 0:
            return []
        for name in race:
            if tally[name] > counted / 2:
                return [name]
        low = min(tally.values())
        rest = [name for name in race if tally[name] > low]
        if not rest:
            return race
        race = rest


def last_standing(candidates, ballots):
    """Remove the lowest until one name is left. Return it, or None with no votes."""
    race = list(candidates)
    if not sum(recount(race, ballots).values()):
        return None
    while len(race) > 1:
        tally = recount(race, ballots)
        low = min(tally.values())
        race.remove([name for name in race if tally[name] == low][-1])
    return race[0]


SOURCE_EXAMPLE = [
    ["A", "B", "C"],
    ["A", "C", "B"],
    ["B", "A", "C"],
    ["B", "A", "C"],
    ["C", "B", "A"],
]


def random_election(rng):
    candidates = [f"c{i}" for i in range(rng.randint(1, 6))]
    rng.shuffle(candidates)
    full = rng.random() < 0.3
    ballots = []
    for _ in range(rng.randint(0, 12)):
        size = len(candidates) if full else rng.randint(0, len(candidates))
        ballots.append(rng.sample(candidates, size))
    return candidates, ballots


class BaseTest(unittest.TestCase):
    def test_example_1_votes_transfer(self):
        self.assertEqual(instant_runoff_winner(ABC, EXAMPLE_1), "Ben")

    def test_example_2_exactly_half_does_not_win(self):
        self.assertEqual(instant_runoff_winner(ABC, EXAMPLE_2), "Ana")
        # With exactly half in round 1, Ana can still lose later.
        ballots = [["Ana"]] * 3 + [["Ben"]] * 2 + [["Cy", "Ben"]]
        self.assertEqual(instant_runoff_winner(["Ben", "Ana", "Cy"], ballots), "Ben")

    def test_example_3_set_aside_ballots_leave_the_total(self):
        self.assertEqual(instant_runoff_winner(ABC, EXAMPLE_3), "Ana")

    def test_example_4_no_votes(self):
        self.assertIsNone(instant_runoff_winner(ABC, []))
        self.assertIsNone(instant_runoff_winner(ABC, [[], []]))
        self.assertIsNone(instant_runoff_winner(["Ana"], [[]]))

    def test_empty_ballots_do_not_count(self):
        self.assertEqual(instant_runoff_winner(ABC, [[], [], ["Cy"]]), "Cy")

    def test_single_candidate(self):
        self.assertEqual(instant_runoff_winner(["Ana"], [["Ana"]]), "Ana")

    def test_tie_removes_latest_listed(self):
        ballots = [["Ana"], ["Ben"]]
        self.assertEqual(instant_runoff_winner(["Ana", "Ben"], ballots), "Ana")
        self.assertEqual(instant_runoff_winner(["Ben", "Ana"], ballots), "Ben")

    def test_transfer_skips_candidates_who_left(self):
        candidates = ["Ana", "Ben", "Cy", "Dee"]
        ballots = (
            [["Ana"]] * 4 + [["Ben"]] * 3 + [["Cy", "Dee", "Ben"]] * 2 + [["Dee", "Ana"]]
        )
        # Dee leaves first, so the Cy ballots must go past Dee to Ben.
        # Ana and Ben then hold 5 each, and Ben is listed later.
        self.assertEqual(instant_runoff_winner(candidates, ballots), "Ana")
        records = instant_runoff_rounds(candidates, ballots)
        self.assertEqual(records[2].tallies, {"Ana": 5, "Ben": 5})

    def test_two_ballots_skip_past_several_who_left(self):
        candidates = ["Ana", "Ben", "Cy", "Dee", "Eve"]
        ballots = [["Ana"]] * 5 + [["Ben"]] * 4 + [["Cy", "Eve", "Dee", "Ben"]] * 3
        ballots += [["Dee", "Eve", "Cy"]] * 2 + [["Eve", "Dee"]]
        # Eve leaves, then the Dee tally of 3 ties with Cy and Dee leaves.
        # Two Dee ballots reach Cy and one runs out, so Cy has 5 and Ben has 4.
        # Ben leaves and Cy holds exactly half of 10, so list order decides.
        self.assertEqual(instant_runoff_winner(candidates, ballots), "Ana")
        self.assertEqual(
            instant_runoff_winner(["Cy", "Ben", "Ana", "Dee", "Eve"], ballots), "Cy"
        )

    def test_names_are_compared_exactly(self):
        # The names differ in case, in an accent and in a surrounding space.
        names = ["ana", "Ana", "An\u00e1", " Ana"]
        ballots = [["An\u00e1"], ["An\u00e1", "Ana"], ["ana"]]
        self.assertEqual(instant_runoff_winner(names, ballots), "An\u00e1")

    def test_inputs_are_not_changed(self):
        candidates, ballots = list(ABC), copy.deepcopy(EXAMPLE_1)
        instant_runoff_winner(candidates, ballots)
        instant_runoff_rounds(candidates, ballots)
        self.assertEqual((candidates, ballots), (ABC, EXAMPLE_1))

    def test_many_rounds(self):
        size = 1200
        names = [f"n{i}" for i in range(size)]
        ballots = [names[i:] + names[:i] for i in range(size)]
        # Each time the last listed one leaves, its ballots reach n0.
        self.assertEqual(instant_runoff_winner(names, ballots), "n0")


class FullRankingTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(instant_runoff(SOURCE_EXAMPLE), "B")
        self.assertEqual(
            instant_runoff_rounds(["A", "B", "C"], SOURCE_EXAMPLE),
            [
                RoundRecord({"A": 2, "B": 2, "C": 1}, "C", None),
                RoundRecord({"A": 2, "B": 3}, None, "B"),
            ],
        )

    def test_exact_split(self):
        self.assertEqual(instant_runoff([["A", "B"], ["B", "A"]]), "A")
        self.assertEqual(instant_runoff([["B", "A"], ["A", "B"]]), "A")

    def test_tie_for_last_removes_the_name_that_sorts_last(self):
        ballots = [["A", "B", "C"]] * 3 + [["B", "C", "A"]] * 2
        ballots += [["C", "B", "A"]] * 2
        self.assertEqual(instant_runoff(ballots), "B")
        # Uppercase sorts before lowercase, so "b" leaves and "B" stays.
        self.assertEqual(instant_runoff([["b", "B"], ["B", "b"]]), "B")

    def test_non_ascii_names_sort_by_character_code(self):
        # U+00C9 sorts after "Z", so it loses the tie.
        self.assertEqual(instant_runoff([["\u00c9", "Z"], ["Z", "\u00c9"]]), "Z")

    def test_tuples_are_accepted(self):
        self.assertEqual(instant_runoff((("B", "A"), ("B", "A"), ("A", "B"))), "B")

    def test_one_candidate_and_one_voter(self):
        self.assertEqual(instant_runoff([["A"]]), "A")
        self.assertEqual(instant_runoff([["C", "A", "B"]]), "C")

    def test_inputs_are_not_changed(self):
        ballots = copy.deepcopy(SOURCE_EXAMPLE)
        instant_runoff(ballots)
        self.assertEqual(ballots, SOURCE_EXAMPLE)

    def test_invalid_rankings(self):
        bad = [
            [],
            [[]],
            "AB",
            ["AB"],
            [["A", "A"]],
            [["A", ""]],
            [["A", 1]],
            [[0]],
            [["A", "B"], ["A"]],
            [["A"], ["A", "B"]],
            [["A", "B"], []],
            [["A", "B"], ["A", "A"]],
            [["A", "B"], ["A", "C"]],
            [["A", "B"], "AB"],
            5,
            [5],
            [None],
            [["A"], None],
            [["A", "B"], {"A", "B"}],
        ]
        for preferences in bad:
            with self.subTest(preferences=preferences):
                with self.assertRaises(ValueError):
                    instant_runoff(preferences)

    def test_random_full_rankings(self):
        rng = random.Random(360)
        for _ in range(3000):
            names = rng.sample("abcdefg", rng.randint(1, 5))
            ballots = [
                rng.sample(names, len(names)) for _ in range(rng.randint(1, 11))
            ]
            expected = slow_rounds(sorted(names), ballots)[-1][2]
            with self.subTest(ballots=ballots):
                self.assertEqual(instant_runoff(ballots), expected)


class InvalidInputTest(unittest.TestCase):
    def test_bad_candidates(self):
        for candidates in ([], ["Ana", "Ana"], [""], [1], [None], "Ana"):
            with self.subTest(candidates=candidates):
                with self.assertRaises(ValueError):
                    instant_runoff_winner(candidates, [])

    def test_bad_ballots(self):
        for ballot in (["Zed"], ["Ana", "Ana"], ["ana"], [0], [-1], [["Ana"]], "Ana"):
            for function in (
                instant_runoff_winner,
                instant_runoff_rounds,
                winner_by_all_ballots,
                winners_with_joint_elimination,
                winner_with_at_least_half,
            ):
                with self.subTest(ballot=ballot, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(ABC, [["Ana"], ballot])

    def test_string_ballot_is_rejected_for_one_letter_names(self):
        with self.assertRaises(ValueError):
            instant_runoff_winner(["A", "B"], ["AB"])

    def test_ballot_that_is_not_a_list(self):
        for ballot in (None, 0, {"Ana"}):
            with self.subTest(ballot=ballot):
                with self.assertRaises(ValueError):
                    instant_runoff_winner(ABC, [ballot])
        for candidates in (5, {"Ana"}):
            with self.subTest(candidates=candidates):
                with self.assertRaises(ValueError):
                    instant_runoff_winner(candidates, [])

    def test_bad_counts(self):
        for count in (0, -1, True, 1.0, "2", None):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    weighted_instant_runoff_winner(ABC, [(["Ana"], count)])


class VariantTest(unittest.TestCase):
    def test_rounds_example_1(self):
        self.assertEqual(
            instant_runoff_rounds(ABC, EXAMPLE_1),
            [
                RoundRecord({"Ana": 4, "Ben": 3, "Cy": 2}, "Cy", None),
                RoundRecord({"Ana": 4, "Ben": 5}, None, "Ben"),
            ],
        )

    def test_rounds_example_2(self):
        self.assertEqual(
            instant_runoff_rounds(ABC, EXAMPLE_2),
            [
                RoundRecord({"Ana": 2, "Ben": 1, "Cy": 1}, "Cy", None),
                RoundRecord({"Ana": 2, "Ben": 2}, "Ben", None),
                RoundRecord({"Ana": 2}, None, "Ana"),
            ],
        )

    def test_rounds_show_zero_votes(self):
        self.assertEqual(
            instant_runoff_rounds(ABC, [["Ana"], ["Cy"]]),
            [
                RoundRecord({"Ana": 1, "Ben": 0, "Cy": 1}, "Ben", None),
                RoundRecord({"Ana": 1, "Cy": 1}, "Cy", None),
                RoundRecord({"Ana": 1}, None, "Ana"),
            ],
        )
        self.assertEqual(instant_runoff_rounds(ABC, [[]]), [])

    def test_all_ballots(self):
        self.assertIsNone(winner_by_all_ballots(ABC, EXAMPLE_3))
        self.assertEqual(winner_by_all_ballots(ABC, EXAMPLE_1), "Ben")
        self.assertIsNone(winner_by_all_ballots(ABC, [["Ana"], []]))
        self.assertEqual(winner_by_all_ballots(ABC, [["Ana"], ["Ana"], []]), "Ana")
        self.assertIsNone(winner_by_all_ballots(ABC, []))

    def test_joint_elimination(self):
        self.assertEqual(instant_runoff_winner(ABC, JOINT), "Ben")
        self.assertEqual(winners_with_joint_elimination(ABC, JOINT), ["Ana"])
        self.assertEqual(winners_with_joint_elimination(ABC, EXAMPLE_1), ["Ben"])
        self.assertEqual(
            winners_with_joint_elimination(ABC, [["Cy"], ["Ana"]]), ["Ana", "Cy"]
        )
        self.assertEqual(winners_with_joint_elimination(ABC, [[]]), [])

    def test_grouped_ballots(self):
        groups = [
            (["Ana", "Cy", "Ben"], 4 * 10**12),
            (["Ben", "Cy", "Ana"], 3 * 10**12),
            (["Cy", "Ben", "Ana"], 2 * 10**12),
        ]
        self.assertEqual(weighted_instant_runoff_winner(ABC, groups), "Ben")
        self.assertIsNone(weighted_instant_runoff_winner(ABC, [([], 5)]))

    def test_at_least_half(self):
        ballots = [["Ana"]] * 2 + [["Ben"], ["Cy", "Ben"]]
        names = ["Ben", "Ana", "Cy"]
        self.assertEqual(winner_with_at_least_half(names, ballots), "Ana")
        self.assertEqual(instant_runoff_winner(names, ballots), "Ben")
        split = [["Ana"], ["Ben"]]
        self.assertEqual(winner_with_at_least_half(["Ana", "Ben"], split), "Ana")
        self.assertEqual(winner_with_at_least_half(["Ben", "Ana"], split), "Ben")
        self.assertIsNone(winner_with_at_least_half(ABC, []))


class RandomTest(unittest.TestCase):
    def test_at_least_half_and_last_standing(self):
        rng = random.Random(3600)
        for _ in range(4000):
            candidates, ballots = random_election(rng)
            with self.subTest(candidates=candidates, ballots=ballots):
                half = slow_rounds(candidates, ballots, half_is_enough=True)
                self.assertEqual(
                    winner_with_at_least_half(candidates, ballots),
                    half[-1][2] if half else None,
                )
                # Counting down to one name elects the same person as the line.
                self.assertEqual(
                    instant_runoff_winner(candidates, ballots),
                    last_standing(candidates, ballots),
                )

    def test_against_full_recount(self):
        rng = random.Random(36)
        for _ in range(6000):
            candidates, ballots = random_election(rng)
            with self.subTest(candidates=candidates, ballots=ballots):
                expected = slow_rounds(candidates, ballots)
                winner = expected[-1][2] if expected else None
                self.assertEqual(instant_runoff_winner(candidates, ballots), winner)
                self.assertEqual(
                    [tuple(r) for r in instant_runoff_rounds(candidates, ballots)],
                    expected,
                )
                strict = slow_rounds(candidates, ballots, all_ballots=True)
                strict_winner = strict[-1][2] if strict else None
                self.assertEqual(
                    winner_by_all_ballots(candidates, ballots), strict_winner
                )
                # Whoever passes half of all ballots also wins the base count.
                self.assertIn(strict_winner, (None, winner))
                self.assertEqual(
                    winners_with_joint_elimination(candidates, ballots),
                    slow_joint(candidates, ballots),
                )

    def test_groups_match_repeated_ballots(self):
        rng = random.Random(63)
        for _ in range(1500):
            candidates, ballots = random_election(rng)
            groups = [(ballot, rng.randint(1, 4)) for ballot in ballots]
            spread = [ballot for ballot, count in groups for _ in range(count)]
            expected = slow_rounds(candidates, spread)
            self.assertEqual(
                weighted_instant_runoff_winner(candidates, groups),
                expected[-1][2] if expected else None,
            )


if __name__ == "__main__":
    unittest.main()
