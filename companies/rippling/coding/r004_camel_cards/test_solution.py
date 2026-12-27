"""Tests for r004. The brute force below shares no code with the solution."""
import random
import unittest
from itertools import product

from solution import (HAND_1, HAND_2, TIE, UNKNOWN, Hand, HandType, Ruleset, best_hand, evaluate,
                      evaluate_partial, five_card_rules, four_card_rules, worst_hand)

DIGITS = "123456789"
FOUR = ["four of a kind", "two pair", "three of a kind", "one pair", "high card"]
FIVE = ["five of a kind", "four of a kind", "full house", "two pair", "three of a kind",
        "one pair", "high card"]


def brute_type(cards):
    """Name a hand from the number of equal ordered pairs of positions."""
    equal = sum(cards[i] == cards[j] for i in range(len(cards)) for j in range(i))
    if len(cards) == 4:
        return {6: FOUR[0], 3: FOUR[2], 2: FOUR[1], 1: FOUR[3], 0: FOUR[4]}[equal]
    return {10: FIVE[0], 6: FIVE[1], 4: FIVE[2], 3: FIVE[4], 2: FIVE[3], 1: FIVE[5],
            0: FIVE[6]}[equal]


def brute_beats(a, b):
    ranking = FOUR if len(a) == 4 else FIVE
    ra, rb = ranking.index(brute_type(a)), ranking.index(brute_type(b))
    if ra != rb:
        return ra < rb
    for i in range(len(a) - 1, -1, -1):
        if a[i] != b[i]:
            return int(a[i]) > int(b[i])
    return False


def brute_evaluate(a, b):
    return "HAND_1" if brute_beats(a, b) else "HAND_2" if brute_beats(b, a) else "TIE"


def fill(masked):
    return ["".join(p) for p in product(*[DIGITS if c == "?" else c for c in masked])]


def brute_extremes(masked):
    hands = fill(masked)
    best = worst = hands[0]
    for h in hands:
        if brute_beats(h, best):
            best = h
        if brute_beats(worst, h):
            worst = h
    return best, worst


class Straight(HandType):
    """A type that depends on labels and positions: each card is one above the previous."""
    name = "straight"

    def matches(self, cards):
        return all(int(b) - int(a) == 1 for a, b in zip(cards, cards[1:]))


class AllOdd(HandType):
    name = "all odd"

    def matches(self, cards):
        return all(c in "13579" for c in cards)


class BaseProblem(unittest.TestCase):
    def test_source_types(self):
        rules = four_card_rules()
        for cards, name in [("9999", FOUR[0]), ("2332", FOUR[1]), ("9998", FOUR[2]),
                            ("5233", FOUR[3]), ("2345", FOUR[4])]:
            self.assertEqual(rules.hand_type(cards), name)

    def test_source_comparisons(self):
        self.assertEqual(evaluate("2332", "2442"), HAND_2)
        self.assertEqual(evaluate("2345", "1345"), HAND_1)

    def test_constant_values(self):
        self.assertEqual([HAND_1, HAND_2, TIE, UNKNOWN], ["HAND_1", "HAND_2", "TIE", "UNKNOWN"])

    def test_each_type_beats_the_next_with_low_cards(self):
        ladder = ["1111", "1122", "2111", "3211", "4321"]
        # The weaker hand gets high cards, so only the type can explain the result.
        high = ["9999", "8899", "8999", "7899", "6789"]
        for i in range(4):
            self.assertEqual(evaluate(ladder[i], high[i + 1]), HAND_1)
            self.assertEqual(evaluate(high[i + 1], ladder[i]), HAND_2)

    def test_two_pair_beats_three_of_a_kind(self):
        self.assertEqual(evaluate("1122", "9998"), HAND_1)

    def test_last_card_decides_first(self):
        self.assertEqual(evaluate("9871", "1342"), HAND_2)

    def test_tie_break_ignores_the_pair_label(self):
        self.assertEqual(evaluate("9912", "1123"), HAND_2)

    def test_same_cards_in_another_sequence_are_not_a_tie(self):
        self.assertEqual(evaluate("2323", "3232"), HAND_1)

    def test_identical_hands_tie(self):
        for cards in ["9999", "2332", "1234"]:
            self.assertEqual(evaluate(cards, cards), TIE)

    def test_invalid_hands(self):
        for bad in ["", "123", "12345", "1230", "12a4", "-123", "123?", "12 4", "123\u00b2",
                    "123\uff14", "123\u0664", 1234, None, ["1", "2", "3", "4"]]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    evaluate(bad, "1234")
                with self.assertRaises(ValueError):
                    evaluate("1234", bad)

    def test_every_four_card_type(self):
        rules = four_card_rules()
        for p in product(DIGITS, repeat=4):
            cards = "".join(p)
            self.assertEqual(rules.hand_type(cards), brute_type(cards))

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for size, rules in [(4, four_card_rules()), (5, five_card_rules())]:
            for _ in range(4000):
                pool = rng.sample(DIGITS, rng.randint(1, 6))  # few labels give many groups
                a = "".join(rng.choice(pool) for _ in range(size))
                b = "".join(rng.choice(pool) for _ in range(size))
                self.assertEqual(evaluate(a, b, rules), brute_evaluate(a, b), (a, b))


class HandObject(unittest.TestCase):
    def test_type_and_compare(self):
        first, second = Hand("2332", four_card_rules()), Hand("2442", four_card_rules())
        self.assertEqual(first.hand_type(), "two pair")
        self.assertEqual((first.compare(second), second.compare(first)), (-1, 1))
        self.assertEqual(first.compare(Hand("2332", four_card_rules())), 0)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Hand("23321", four_card_rules())
        with self.assertRaises(ValueError):
            Hand("2332", four_card_rules()).compare(Hand("23321", five_card_rules()))


class NewTypes(unittest.TestCase):
    def test_ranking_lists(self):
        self.assertEqual(four_card_rules().type_names(), FOUR)
        self.assertEqual(five_card_rules().type_names(), FIVE)

    def test_added_type_changes_the_result(self):
        self.assertEqual(evaluate("1234", "3211"), HAND_2)
        rules = four_card_rules().with_type(Straight(), above="one pair")
        self.assertEqual(rules.type_names(), FOUR[:3] + ["straight"] + FOUR[3:])
        self.assertEqual(rules.hand_type("1234"), "straight")
        self.assertEqual(rules.hand_type("4321"), "high card")
        self.assertEqual(evaluate("1234", "3299", rules), HAND_1)
        self.assertEqual(evaluate("1234", "2111", rules), HAND_2)

    def test_adding_leaves_the_original_alone(self):
        base = four_card_rules()
        base.with_type(Straight(), above="four of a kind")
        self.assertEqual(base.type_names(), FOUR)

    def test_strongest_matching_type_is_used(self):
        rules = four_card_rules().with_type(AllOdd(), above="two pair")
        self.assertEqual(rules.hand_type("9999"), "four of a kind")
        self.assertEqual(rules.hand_type("1133"), "all odd")

    def test_completions_respect_an_added_type(self):
        rules = four_card_rules().with_type(Straight(), above="four of a kind")
        self.assertEqual(best_hand("12", rules), "1234")
        self.assertEqual(best_hand("99", rules), "9999")
        # 1234 is now a straight, so the weakest completion of 123 moves to 1235.
        low = four_card_rules().with_type(Straight(), above="one pair")
        self.assertEqual(worst_hand("123", low), "1235")
        self.assertEqual(evaluate_partial("123?", "9999", low), HAND_2)

    def test_bad_rulesets(self):
        with self.assertRaises(ValueError):
            four_card_rules().with_type(Straight(), above="flush")
        with self.assertRaises(ValueError):
            four_card_rules().with_type(Straight(), above="one pair").with_type(
                Straight(), above="one pair")
        for size in [0, -1, 10, True, "4"]:
            with self.assertRaises(ValueError):
                Ruleset(size, [Straight()])
        with self.assertRaises(ValueError):
            Ruleset(4, [])

    def test_hand_without_a_type(self):
        with self.assertRaises(ValueError):
            Ruleset(4, [Straight()]).hand_type("4321")


class Completion(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(best_hand("99"), "99999")
        self.assertEqual(worst_hand("99"), "99321")

    def test_five_cards_unchanged(self):
        self.assertEqual((best_hand("31415"), worst_hand("31415")), ("31415", "31415"))

    def test_no_cards_known(self):
        self.assertEqual((best_hand(""), worst_hand("")), ("99999", "54321"))

    def test_two_pair_is_better_than_repeating_one_label(self):
        self.assertEqual(best_hand("2334"), "23344")
        self.assertEqual(best_hand("23", four_card_rules()), "2323")

    def test_lost_card_in_the_middle(self):
        self.assertEqual((best_hand("9?9?1"), worst_hand("1???1")), ("99991", "14321"))

    def test_invalid(self):
        for bad in ["123456", "0", "9x", "9\u00b2", "??????", None, 99]:
            with self.assertRaises(ValueError):
                best_hand(bad)
            with self.assertRaises(ValueError):
                worst_hand(bad)

    def test_every_partial_with_at_most_three_lost(self):
        rng = random.Random(44)
        for size, rules, rounds in [(4, four_card_rules(), 250), (5, five_card_rules(), 250)]:
            for _ in range(rounds):
                pool = rng.sample(DIGITS, rng.randint(1, 5))
                cards = [rng.choice(pool) for _ in range(size)]
                lost = rng.choice([1, 1, 2, 2, 2, 3] if rng.random() < 0.2 else [1, 2])
                for i in rng.sample(range(size), lost):
                    cards[i] = "?"
                masked = "".join(cards)
                self.assertEqual((best_hand(masked, rules), worst_hand(masked, rules)),
                                 brute_extremes(masked), masked)


    def test_smallest_and_largest_hand_size(self):
        class Any(HandType):
            name = "any"

            def matches(self, cards):
                return True

        one = Ruleset(1, [Any()])
        self.assertEqual((best_hand("", one), worst_hand("", one)), ("9", "1"))
        self.assertEqual(evaluate_partial("?", "9", one), UNKNOWN)
        nine = Ruleset(9, [Any()])
        self.assertEqual(best_hand("1234567?1", nine), "123456791")
        self.assertEqual(evaluate("111111112", "999999991", nine), HAND_1)

    def test_every_four_card_mask_on_three_labels(self):
        rules = four_card_rules()
        for p in product("159?", repeat=4):
            masked = "".join(p)
            if masked.count("?") <= 2:
                self.assertEqual((best_hand(masked, rules), worst_hand(masked, rules)),
                                 brute_extremes(masked), masked)


class LostCards(unittest.TestCase):
    def test_complete_hands(self):
        self.assertEqual(evaluate_partial("2332", "2442"), HAND_2)
        self.assertEqual(evaluate_partial("2345", "1345"), HAND_1)
        self.assertEqual(evaluate_partial("2345", "2345"), TIE)

    def test_proved_wins(self):
        self.assertEqual(evaluate_partial("999?", "9981"), HAND_1)
        self.assertEqual(evaluate_partial("12?4", "2332"), HAND_2)
        self.assertEqual(evaluate_partial("??89", "1111"), HAND_2)

    def test_possible_tie_is_unknown(self):
        # 9991 is the weakest completion, so the first hand wins or ties.
        self.assertEqual(evaluate_partial("999?", "9991"), UNKNOWN)
        self.assertEqual(evaluate_partial("9991", "999?"), UNKNOWN)
        self.assertEqual(evaluate_partial("9999", "999?"), UNKNOWN)

    def test_same_known_cards_are_unknown(self):
        self.assertEqual(evaluate_partial("234?", "234?"), UNKNOWN)
        self.assertEqual(evaluate_partial("", ""), UNKNOWN)

    def test_short_hand_means_missing_trailing_cards(self):
        self.assertEqual(evaluate_partial("999", "9981"), HAND_1)

    def test_both_hands_incomplete_but_decided(self):
        self.assertEqual(evaluate_partial("22?33", "12?45", five_card_rules()), HAND_1)

    def test_invalid(self):
        for bad in ["12345", "12*4", None]:
            with self.assertRaises(ValueError):
                evaluate_partial(bad, "1234")
            with self.assertRaises(ValueError):
                evaluate_partial("1234", bad)

    def test_random_against_brute_force(self):
        rng = random.Random(444)
        seen = set()
        for _ in range(500):
            pool = rng.sample(DIGITS, rng.randint(1, 4))
            hands = []
            for lost in rng.choice([(0, 1), (1, 0), (1, 1), (2, 0), (0, 2)]):
                cards = [rng.choice(pool) for _ in range(4)]
                for i in rng.sample(range(4), lost):
                    cards[i] = "?"
                hands.append("".join(cards))
            a, b = hands
            results = {brute_evaluate(x, y) for x in fill(a) for y in fill(b)}
            want = results.pop() if len(results) == 1 else "UNKNOWN"
            seen.add(want)
            self.assertEqual(evaluate_partial(a, b), want, (a, b))
        self.assertEqual(seen, {"HAND_1", "HAND_2", "UNKNOWN"})


if __name__ == "__main__":
    unittest.main()
