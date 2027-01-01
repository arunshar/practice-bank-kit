import random
import unittest

from solution import (
    Rule,
    RunningFraudScores,
    Transaction,
    final_scores,
    final_scores_large,
    penalty_direction,
    riskiest_merchants,
    rule_contribution,
    rule_matches,
    score_by_amount,
    score_in_arrival_order,
    score_with_hourly_penalty,
    score_with_repeat_customers,
    score_with_shared_rules,
)

# The base problem.
ROWS_1 = [
    "merchant1,980,customer1,15", "merchant1,1600,customer1,16",
    "merchant1,2000,customer1,17", "merchant1,1501,customer1,18",
]
ROWS_2 = [
    "merchant1,980,customer1,15", "merchant2,2000,customer1,15",
    "merchant1,1600,customer1,15", "merchant2,1500,customer2,16",
    "merchant1,900,customer1,15",
]
RULES_2 = ["1500,2,8,12", "900,1,3,5"]
BASES_2 = ["merchant2,5", "merchant1,20", "merchant3,7"]
BOTH = [final_scores, final_scores_large]

# The practice version.
MERCHANTS = ["m2,20", "m1,10", "m3,5"]
TRANSACTIONS = [
    "m1,1200,c1,13", "m1,300,c1,13", "m1,900,c1,13",
    "m2,500,c2,10", "m2,700,c2,10", "m2,100,c2,10", "m2,100,c2,22",
]
RULES = [
    "1000,2,5,3", "500,3,4,2", "800,3,6,7",
    "500,4,1,9", "600,2,2,8", "50,1,3,6", "200,5,4,5",
]
PAIRED = [
    score_by_amount, score_with_repeat_customers,
    score_with_hourly_penalty, score_in_arrival_order,
]


def brute_final(transactions, rules, merchants):
    """Rescan the earlier rows for every pair of a transaction and a rule."""
    rows = [t.split(",") for t in transactions]
    output = []
    for line in merchants:
        name, base = line.split(",")
        score = int(base)
        for i, row in enumerate(rows):
            for rule in rules:
                threshold, by_amount, by_customer, by_time = map(int, rule.split(","))
                if row[0] != name or int(row[1]) <= threshold:
                    continue
                earlier = [old for old in rows[:i] if old[0] == name and old[2] == row[2]]
                score += by_amount
                score += by_customer if earlier else 0
                score += by_time if any(old[3] == row[3] for old in earlier) else 0
        output.append(f"{name},{score}")
    return output


def live(transactions, rules, merchants):
    scores = RunningFraudScores(merchants)
    for transaction, rule in zip(transactions, rules):
        scores.record(transaction, rule)
    return scores.report()


def brute(transactions, rules, merchants, part):
    """Rescan the whole history for every single decision."""
    rows = [t.split(",") for t in transactions]
    numbers = [[int(x) for x in r.split(",")] for r in rules]
    output = []
    for line in sorted(merchants, key=lambda text: text.split(",")[0]):
        name, base = line.split(",")
        score = int(base)
        mine = [i for i, row in enumerate(rows) if row[0] == name]
        for i in mine:
            if int(rows[i][1]) > numbers[i][0]:
                score *= numbers[i][1]
        if part >= 2:
            for i in mine:
                if sum(rows[j][2] == rows[i][2] for j in mine) > 2:
                    score += numbers[i][2]
        if part >= 3:
            for i in mine:
                earlier = sum(j < i and rows[j][2:] == rows[i][2:] for j in mine)
                if earlier >= 2:
                    hour = int(rows[i][3])
                    if hour in (12, 13, 14, 15, 16, 17):
                        score += numbers[i][3]
                    elif hour in (9, 10, 11, 18, 19, 20, 21):
                        score -= numbers[i][3]
        output.append(f"{name},{score}")
    return output


class FinalScoreTests(unittest.TestCase):
    def test_example_1(self):
        for function in BOTH:
            self.assertEqual(function(ROWS_1, ["1500,2,8,12"], ["merchant1,20"]), ["merchant1,50"])

    def test_example_2(self):
        for function in BOTH:
            self.assertEqual(function(ROWS_2, RULES_2, BASES_2),
                             ["merchant2,9", "merchant1,52", "merchant3,7"])

    def test_the_lists_have_independent_lengths(self):
        for function in BOTH:
            self.assertEqual(function(ROWS_2, [], BASES_2), BASES_2)
            self.assertEqual(function([], RULES_2, BASES_2), BASES_2)
            self.assertEqual(function([], [], []), [])
            self.assertEqual(function(["a,9,c,0"], ["1,1,0,0"] * 4, ["a,0"]), ["a,4"])

    def test_threshold_tie(self):
        for function in BOTH:
            for amount, expected in [(4, 0), (5, 0), (6, 7)]:
                self.assertEqual(
                    function([f"a,{amount},c,0"], ["5,7,0,0"], ["a,0"]), [f"a,{expected}"])

    def test_rule_order_does_not_matter(self):
        rules = ["7,1,0,0", "0,10,0,0", "7,100,0,0", "3,1000,0,0"]
        for function in BOTH:
            for order in (rules, rules[::-1]):
                for amount, expected in [(3, 10), (7, 1010), (8, 1111)]:
                    self.assertEqual(
                        function([f"a,{amount},c,0"], order, ["a,0"]), [f"a,{expected}"])

    def test_repeats_look_back_only(self):
        # The values 1, 10 and 100 show which properties held.
        rows = ["a,9,c,5", "a,9,d,5", "b,9,c,5", "a,9,c,6", "a,9,c,5", "a,9,d,7"]
        expected = [1, 2, 2, 13, 124, 135]
        for function in BOTH:
            for size in range(1, 7):
                got = function(rows[:size], ["0,1,10,100"], ["a,0", "b,0"])
                self.assertEqual(got, [f"a,{expected[size - 1]}", f"b,{int(size >= 3)}"])

    def test_row_that_matches_no_rule_still_counts_as_earlier(self):
        for function in BOTH:
            self.assertEqual(
                function(["a,1,c,5", "a,9,c,5"], ["1,1,10,100"], ["a,0"]), ["a,111"])

    def test_output_keeps_the_merchant_order_and_ignores_spaces(self):
        for function in BOTH:
            self.assertEqual(
                function([" b , 9 , c , 3 "], [" 1, 2,0 ,0"], [" m2, 4", "b,1", "a,0"]),
                ["m2,4", "b,3", "a,0"])

    def test_timestamp_can_be_any_whole_number(self):
        rows = ["a,9,c,1767225600", "a,9,c,1767225600", "a,9,c,1767225601"]
        for function in BOTH:
            self.assertEqual(function(rows, ["0,1,10,100"], ["a,0"]), ["a,123"])

    def test_the_two_rule_functions(self):
        rule = Rule(5, 1, 10, 100)
        for amount, expected in [(5, False), (6, True)]:
            self.assertIs(rule_matches(rule, Transaction("a", amount, "c", 0, False, False)), expected)
        for customer, moment, points in [(False, False, 1), (True, False, 11), (True, True, 111)]:
            self.assertEqual(
                rule_contribution(rule, Transaction("a", 6, "c", 0, customer, moment)), points)

    def test_another_reading_can_be_plugged_in(self):
        def at_least(rule, transaction):
            return transaction.amount >= rule.threshold

        def add_everything(rule, transaction):
            return rule.amount_points + rule.customer_points + rule.time_points

        args = (["a,5,c,0", "a,4,c,0", "a,6,c,0"], ["5,1,10,100"], ["a,0"])
        self.assertEqual(final_scores(*args, matches=at_least), ["a,112"])
        self.assertEqual(final_scores(*args, contribution=add_everything), ["a,111"])
        self.assertEqual(final_scores(*args, matches=at_least, contribution=add_everything), ["a,222"])

    def test_the_match_function_also_sees_the_repeat_flags(self):
        # A reading in which a rule fires only for customers who came back.
        def returning(rule, transaction):
            return transaction.repeat_customer and transaction.amount > rule.threshold

        rows = ["a,9,c,1", "a,9,c,2", "b,9,c,2", "a,9,c,2", "a,0,c,2"]
        self.assertEqual(
            final_scores(rows, ["0,1,10,100"], ["b,0", "a,0"], matches=returning), ["b,0", "a,122"])

    def test_numbers_are_compared_as_numbers(self):
        # 015 and 15 are the same timestamp, and 010 is above 9.
        rows = ["a,010,c,15", "a,10,c,015"]
        for function in BOTH:
            self.assertEqual(function(rows, ["009,1,10,100"], ["a,05"]), ["a,117"])

    def test_bad_rows(self):
        good = ("a,1,c,1", "0,1,1,1", "a,1")
        bad = [(0, r) for r in ["a,1,c", "a,1,c,1,1", "", ",1,c,1", "a,1,,1", "a,-1,c,1", "a,1.5,c,1",
                                "a,\u0663,c,1", "a,1,c,-1", "a,1,c,x", "z,1,c,1"]]
        bad += [(1, r) for r in ["0,1,1", "0,1,1,1,1", "0,x,1,1", "-1,1,1,1"]]
        bad += [(2, r) for r in ["a", ",1", "a,", "a,-1"]]
        for function in BOTH:
            for place, row in bad:
                args = [[g] for g in good]
                args[place] = [row]
                with self.subTest(function=function.__name__, row=row), self.assertRaises(ValueError):
                    function(*args)
            with self.assertRaises(ValueError):
                function([], [], ["a,1", " a ,2"])

    def test_random_against_brute_force(self):
        rng = random.Random(2029)
        for _ in range(300):
            names = rng.sample(["a", "b", "c", "a1", "B"], rng.randint(1, 4))
            merchants = [f"{name},{rng.randint(0, 9)}" for name in names]
            rows = [f"{rng.choice(names)},{rng.randint(0, 6)},{rng.choice('xyz')},{rng.randint(1, 3)}"
                    for _ in range(rng.randint(0, 14))]
            rules = [",".join(str(rng.randint(0, 6)) for _ in range(4)) for _ in range(rng.randint(0, 6))]
            expected = brute_final(rows, rules, merchants)
            for function in BOTH:
                self.assertEqual(function(rows, rules, merchants), expected)

    def test_large_tables(self):
        size = 30_000
        rows = [f"m{i % 50},{i},c{i},0" for i in range(size)]
        rules = [f"{i},1,0,0" for i in range(size)]
        # The transaction of amount i is above exactly i thresholds.
        expected = [f"m{j},{sum(range(j, size, 50))}" for j in range(50)]
        self.assertEqual(final_scores_large(rows, rules, [f"m{j},0" for j in range(50)]), expected)


class ExampleTests(unittest.TestCase):
    def test_part_1(self):
        self.assertEqual(score_by_amount(TRANSACTIONS, RULES, MERCHANTS),
                         ["m1,60", "m2,40", "m3,5"])

    def test_part_2(self):
        self.assertEqual(score_with_repeat_customers(TRANSACTIONS, RULES, MERCHANTS),
                         ["m1,75", "m2,50", "m3,5"])

    def test_part_3(self):
        self.assertEqual(score_with_hourly_penalty(TRANSACTIONS, RULES, MERCHANTS),
                         ["m1,82", "m2,44", "m3,5"])

    def test_shared_rules(self):
        self.assertEqual(
            score_with_shared_rules(TRANSACTIONS, ["1000,2", "500,3"], MERCHANTS),
            ["m1,180", "m2,60", "m3,5"])

    def test_arrival_order(self):
        self.assertEqual(score_in_arrival_order(TRANSACTIONS, RULES, MERCHANTS),
                         ["m1,73", "m2,41", "m3,5"])

    def test_live_scores(self):
        self.assertEqual(live(TRANSACTIONS, RULES, MERCHANTS),
                         ["m1,82", "m2,44", "m3,5"])


class EdgeTests(unittest.TestCase):
    def test_empty_inputs(self):
        for function in PAIRED + [live, score_with_shared_rules]:
            self.assertEqual(function([], [], ["b,2", "a,1"]), ["a,1", "b,2"])
            self.assertEqual(function([], [], []), [])

    def test_amount_tie_does_not_trigger(self):
        for function in PAIRED + [live]:
            self.assertEqual(function(["a,5,c,0"], ["5,7,0,0"], ["a,2"]), ["a,2"])
            self.assertEqual(function(["a,6,c,0"], ["5,7,0,0"], ["a,2"]), ["a,14"])

    def test_shared_rule_ties_and_repeats(self):
        rules = ["5,2", "5,3", "0,5"]
        for amount, expected in [(0, 1), (1, 5), (5, 5), (6, 30)]:
            self.assertEqual(
                score_with_shared_rules([f"a,{amount},c,0"], rules, ["a,1"]),
                [f"a,{expected}"])

    def test_shared_rules_may_be_empty(self):
        self.assertEqual(score_with_shared_rules(["a,9,c,0"], [], ["a,4"]), ["a,4"])

    def test_repeat_rule_starts_at_three_and_reaches_back(self):
        rows, rules = ["a,0,c,0"] * 4, ["0,1,1,0", "0,1,10,0", "0,1,100,0", "0,1,1000,0"]
        expected = [0, 0, 111, 1111]
        for size in range(1, 5):
            args = (rows[:size], rules[:size], ["a,0"])
            self.assertEqual(score_with_repeat_customers(*args), [f"a,{expected[size - 1]}"])
            self.assertEqual(live(*args), [f"a,{expected[size - 1]}"])
        self.assertEqual(score_in_arrival_order(rows, rules, ["a,0"]), ["a,1100"])

    def test_groups_do_not_mix(self):
        rows = ["a,0,c,13", "a,0,c,13", "a,0,d,13", "b,0,c,13", "a,0,c,14"]
        # Customer c has three rows at a, but no hour holds three of them.
        rules = ["0,1,1,50"] * 5
        self.assertEqual(score_with_hourly_penalty(rows, rules, ["a,0", "b,0"]),
                         ["a,3", "b,0"])

    def test_additions_come_after_all_factors(self):
        rows = ["a,0,c,0"] * 3 + ["a,9,d,0"]
        rules = ["0,1,1,0"] * 3 + ["0,10,0,0"]
        self.assertEqual(score_with_hourly_penalty(rows, rules, ["a,2"]), ["a,23"])
        self.assertEqual(score_in_arrival_order(rows, rules, ["a,2"]), ["a,30"])

    def test_penalty_in_every_hour(self):
        for hour in range(24):
            sign = 1 if hour in range(12, 18) else -1 if hour in range(9, 22) else 0
            self.assertEqual(penalty_direction(hour), sign)
            rows, rules = [f"a,0,c,{hour}"] * 4, ["0,1,0,1", "0,1,0,2", "0,1,0,4", "0,1,0,8"]
            for function in (score_with_hourly_penalty, score_in_arrival_order, live):
                self.assertEqual(function(rows, rules, ["a,0"]), [f"a,{12 * sign}"])

    def test_plain_string_order_and_spaces(self):
        self.assertEqual(score_by_amount([" m2 , 9 , c , 3 "], ["1, 2, 0, 0"], ["m2, 4", "m10,1"]),
                         ["m10,1", "m2,8"])

    def test_zero_factor_in_a_shared_table(self):
        rules = ["7,9", "3,0", "1,2"]
        for amount, expected in [(1, 5), (2, 10), (3, 10), (4, 0), (8, 0)]:
            self.assertEqual(
                score_with_shared_rules([f"a,{amount},c,0"], rules, ["a,5"]), [f"a,{expected}"])

    def test_row_order_uses_the_id_and_not_the_text(self):
        for function in PAIRED + [live, score_with_shared_rules]:
            self.assertEqual(function([], [], ["a+,1", "a,2", "A,3"]), ["A,3", "a,2", "a+,1"])

    def test_zero_factor(self):
        self.assertEqual(score_by_amount(["a,2,c,0"], ["1,0,0,0"], ["a,9"]), ["a,0"])


class LiveTests(unittest.TestCase):
    def test_rejected_record_changes_nothing(self):
        scores = RunningFraudScores(["a,3"])
        for row, rule in [("a,9,c,24", "1,2,0,0"), ("a,9,c,1", "1,2,0"), ("x,9,c,1", "1,2,0,0")]:
            with self.assertRaises(ValueError):
                scores.record(row, rule)
        self.assertEqual(scores.report(), ["a,3"])

    def test_rejected_record_does_not_count_as_a_repeat(self):
        scores = RunningFraudScores(["a,0"])
        scores.record("a,0,c,12", "0,1,1,5")
        scores.record("a,0,c,12", "0,1,10,5")
        with self.assertRaises(ValueError):
            scores.record("a,0,c,12", "0,1,100,-5")
        self.assertEqual(scores.score("a"), 0)
        scores.record("a,0,c,12", "0,1,100,5")
        self.assertEqual(scores.score("a"), 116)

    def test_unknown_score(self):
        with self.assertRaises(ValueError):
            RunningFraudScores(["a,3"]).score("b")


class TopTests(unittest.TestCase):
    def test_order_ties_and_limits(self):
        report = ["a,-5", "b,7", "c,7", "d,0"]
        self.assertEqual(riskiest_merchants(report, 0), [])
        self.assertEqual(riskiest_merchants(report[::-1], 1), ["b,7"])
        self.assertEqual(riskiest_merchants(report, 9), ["b,7", "c,7", "d,0", "a,-5"])
        with self.assertRaises(ValueError):
            riskiest_merchants(report, -1)
        for bad in ("a,--1", "a,-", "a", ",1"):
            with self.assertRaises(ValueError):
                riskiest_merchants([bad], 1)


class ValidationTests(unittest.TestCase):
    def test_bad_rows(self):
        good = ("a,1,c,1", "1,1,1,1", "a,1")
        bad = [
            ("a,1,c", *good[1:]), ("a,1,c,1,1", *good[1:]), ("", *good[1:]),
            (",1,c,1", *good[1:]), ("a,1,,1", *good[1:]),
            ("a,-1,c,1", *good[1:]), ("a,1.5,c,1", *good[1:]),
            ("a,\u0663,c,1", *good[1:]), ("a,\u00b2,c,1", *good[1:]),
            ("a,1,c,24", *good[1:]), ("a,1,c,-1", *good[1:]), ("z,1,c,1", *good[1:]),
            (good[0], "1,1,1", good[2]), (good[0], "1,x,1,1", good[2]),
            (good[0], good[1], "a"), (good[0], good[1], ",1"), (good[0], good[1], "a,"),
        ]
        for function in PAIRED + [live]:
            for row, rule, merchant in bad:
                with self.subTest(function=function.__name__, row=row, rule=rule, merchant=merchant):
                    with self.assertRaises(ValueError):
                        function([row], [rule], [merchant])

    def test_shared_rule_errors(self):
        for row, rule in [("z,1,c,1", "1,1"), ("a,1,c,24", "1,1"), ("a,1,c,1", "1"), ("a,1,c,1", "1,-2")]:
            with self.assertRaises(ValueError):
                score_with_shared_rules([row], [rule], ["a,1"])

    def test_length_mismatch_and_repeated_merchant(self):
        for function in PAIRED:
            with self.assertRaises(ValueError):
                function(["a,1,c,1"], [], ["a,1"])
            with self.assertRaises(ValueError):
                function([], ["1,1,1,1"], ["a,1"])
            with self.assertRaises(ValueError):
                function([], [], ["a,1", " a ,2"])

    def test_direction_range(self):
        for hour in (-1, 24):
            with self.assertRaises(ValueError):
                penalty_direction(hour)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(29)
        for _ in range(400):
            names = rng.sample(["a", "b", "c", "a1", "B"], rng.randint(1, 4))
            merchants = [f"{name},{rng.randint(0, 9)}" for name in names]
            size = rng.randint(0, 25)
            rows = [f"{rng.choice(names)},{rng.randint(0, 6)},{rng.choice('xy')},"
                    f"{rng.choice([8, 9, 12, 17, 18, 21, 22])}" for _ in range(size)]
            rules = [f"{rng.randint(0, 6)},{rng.randint(0, 3)},{rng.randint(0, 9)},{rng.randint(0, 9)}"
                     for _ in range(size)]
            for part, function in enumerate(PAIRED[:3], start=1):
                self.assertEqual(function(rows, rules, merchants), brute(rows, rules, merchants, part))

            running = RunningFraudScores(merchants)
            for i in range(size):
                running.record(rows[i], rules[i])
                self.assertEqual(running.report(), brute(rows[:i + 1], rules[:i + 1], merchants, 3))

            # Checking a whole table equals pairing each row with every rule.
            shared = [f"{rng.randint(0, 6)},{rng.randint(0, 3)}" for _ in range(rng.randint(0, 6))]
            expanded_rows = [row for row in rows for _ in shared]
            expanded_rules = [f"{rule},0,0" for _ in rows for rule in shared]
            self.assertEqual(score_with_shared_rules(rows, shared, merchants),
                             brute(expanded_rows, expanded_rules, merchants, 1))

    def test_large_input(self):
        size = 50_000
        rows = [f"m{i % 100},{i},c{i % 7},{i % 24}" for i in range(size)]
        merchants = [f"m{i},1" for i in range(100)]
        rules = ["0,1,1,0"] * size
        # Each pair of merchant and customer appears many times, so every row adds 1.
        self.assertEqual(score_with_hourly_penalty(rows, rules, merchants),
                         sorted((f"m{i},501" for i in range(100)), key=lambda r: r.split(",")[0]))
        shared = [f"{i},1" for i in range(size)]
        self.assertEqual(len(score_with_shared_rules(rows, shared, merchants)), 100)


if __name__ == "__main__":
    unittest.main()
