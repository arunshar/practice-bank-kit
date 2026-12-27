import random
import unittest
from decimal import Decimal

from solution import MAX_NESTING, RuleProcessor, apply_rules, filter_records, parse_record


def decide(rule, transaction, **options):
    return apply_rules([rule], [transaction], **options)[0]


def holds(condition, transaction, **options):
    """True when the condition matches. The default action is accept, so block means a match."""
    return decide("BLOCK if " + condition, transaction, **options) == "block"


class PartOneFlags(unittest.TestCase):
    RULES = ["BLOCK if fraud_flag", "ACCEPT if trusted_partner"]

    def test_example_flags(self):
        transactions = [
            {"fraud_flag": True, "trusted_partner": False},
            {"fraud_flag": False, "trusted_partner": True},
            {"fraud_flag": True, "trusted_partner": True},
            {"fraud_flag": False, "trusted_partner": False},
        ]
        self.assertEqual(apply_rules(self.RULES, transactions),
                         ["block", "accept", "block", "accept"])

    def test_insertion_order_decides(self):
        both = {"fraud_flag": True, "trusted_partner": True}
        self.assertEqual(apply_rules(self.RULES[::-1], [both]), ["accept"])

    def test_default_can_be_block(self):
        self.assertEqual(apply_rules(self.RULES, [{}], default="block"), ["block"])
        self.assertEqual(apply_rules([], [{}, {}]), ["accept", "accept"])
        self.assertEqual(apply_rules(self.RULES, []), [])

    def test_bad_default(self):
        with self.assertRaises(ValueError):
            RuleProcessor(default="review")

    def test_missing_and_none_flags_are_false(self):
        self.assertFalse(holds("fraud_flag", {}))
        self.assertFalse(holds("fraud_flag", {"fraud_flag": None}))

    def test_flag_must_be_boolean(self):
        for value in ("false", "true", 1, 0):
            with self.subTest(value=value), self.assertRaises(ValueError):
                decide("BLOCK if fraud_flag", {"fraud_flag": value})

    def test_later_rules_do_not_run(self):
        # The second rule would raise on this transaction.
        transaction = {"fraud_flag": True, "amount": "not a number"}
        self.assertEqual(apply_rules(["BLOCK if fraud_flag", "ACCEPT if amount > 5"],
                                     [transaction]), ["block"])
        with self.assertRaises(ValueError):
            apply_rules(["ACCEPT if amount > 5", "BLOCK if fraud_flag"], [transaction])

    def test_keyword_case_and_field_case(self):
        self.assertEqual(decide("block IF fraud_flag", {"fraud_flag": True}), "block")
        self.assertFalse(holds("Fraud_Flag", {"fraud_flag": True}))

    def test_matching_rule(self):
        processor = RuleProcessor()
        processor.add_rule("ACCEPT if trusted_partner")
        processor.add_rule("BLOCK if fraud_flag")
        self.assertEqual(processor.matching_rule({"fraud_flag": True}), "BLOCK if fraud_flag")
        self.assertIsNone(processor.matching_rule({}))
        self.assertEqual(processor.decide({}), "accept")

    def test_bad_rule_leaves_processor_unchanged(self):
        processor = RuleProcessor()
        processor.add_rule("BLOCK if fraud_flag")
        with self.assertRaises(ValueError):
            processor.add_rule("BLOCK if amount >")
        self.assertEqual(processor.decide({"fraud_flag": True}), "block")
        self.assertEqual(processor.decide({"amount": 3}), "accept")


class PartTwoComparisons(unittest.TestCase):
    def test_example_amount(self):
        self.assertEqual(
            apply_rules(["BLOCK if amount > 10000"],
                        [{"amount": 10001}, {"amount": 10000}, {"amount": 9999}]),
            ["block", "accept", "accept"])

    def test_every_operator_below_at_and_above(self):
        expected = {">": (False, False, True), ">=": (False, True, True),
                    "<": (True, False, False), "<=": (True, True, False),
                    "=": (False, True, False), "==": (False, True, False),
                    "!=": (True, False, True)}
        for symbol, answers in expected.items():
            for amount, answer in zip((9, 10, 11), answers):
                with self.subTest(symbol=symbol, amount=amount):
                    self.assertEqual(holds(f"amount {symbol} 10", {"amount": amount}), answer)
                    self.assertEqual(holds(f"amount{symbol}10", {"amount": amount}), answer)

    def test_literal_on_the_left(self):
        for symbol, answers in {">": (True, False, False), ">=": (True, True, False),
                                "<": (False, False, True), "<=": (False, True, True),
                                "=": (False, True, False), "!=": (True, False, True)}.items():
            for amount, answer in zip((9, 10, 11), answers):
                with self.subTest(symbol=symbol, amount=amount):
                    self.assertEqual(holds(f"10 {symbol} amount", {"amount": amount}), answer)

    def test_decimal_and_negative_numbers(self):
        self.assertTrue(holds("amount = 10.10", {"amount": 10.1}))
        self.assertTrue(holds("amount = 10.10", {"amount": Decimal("10.1")}))
        self.assertTrue(holds("amount = 10.0", {"amount": 10}))
        self.assertTrue(holds("amount > -5", {"amount": -4}))
        self.assertFalse(holds("amount > -5", {"amount": -5}))
        big = 10 ** 40
        self.assertFalse(holds(f"amount > {big}", {"amount": big}))
        self.assertTrue(holds(f"amount > {big}", {"amount": big + 1}))

    def test_missing_field_differs_from_everything(self):
        for symbol in (">", ">=", "<", "<=", "="):
            self.assertFalse(holds(f"amount {symbol} 0", {}))
        self.assertTrue(holds("amount != 0", {}))
        self.assertTrue(holds("amount != 0", {"amount": None}))

    def test_wrong_types_raise(self):
        cases = [("amount > 5", {"amount": "12000"}), ("amount = 1", {"amount": True}),
                 ("amount != 5", {"amount": "5"}), ('merchant = "7"', {"merchant": 7}),
                 ("amount > 5", {"amount": float("nan")}),
                 ("amount > 5", {"amount": float("inf")}), ("amount > 5", {"amount": [6]})]
        for condition, transaction in cases:
            with self.subTest(condition=condition, transaction=transaction):
                with self.assertRaises(ValueError):
                    holds(condition, transaction)

    def test_no_precedence_reads_left_to_right(self):
        transaction = {"a": True, "b": False, "c": False}
        self.assertFalse(holds("a OR b AND c", transaction))
        self.assertTrue(holds("a OR b AND c", transaction, and_first=True))
        self.assertTrue(holds("a or (b and c)", transaction))

    def test_and_first_mixed_chain(self):
        # (a AND b) OR (c AND d)
        transaction = {"a": True, "b": True, "c": True, "d": False}
        self.assertTrue(holds("a AND b OR c AND d", transaction, and_first=True))
        self.assertFalse(holds("a AND b OR c AND d", transaction))

    def test_skipped_term_cannot_raise(self):
        transaction = {"a": True, "amount": "bad"}
        self.assertTrue(holds("a OR amount > 5", transaction))
        self.assertFalse(holds("missing AND amount > 5", transaction))
        with self.assertRaises(ValueError):
            holds("a AND amount > 5", transaction)


    def test_zero_and_number_forms(self):
        self.assertTrue(holds("amount = -0", {"amount": 0}))
        self.assertTrue(holds("amount >= 0", {"amount": -0.0}))
        self.assertFalse(holds("amount > 0", {"amount": 0}))
        self.assertTrue(holds("amount = 10000000000000000", {"amount": 1e16}))  # str() gives 1e+16
        self.assertTrue(holds("amount = 007", {"amount": 7}))

    def test_long_flat_rule_has_no_depth_limit(self):
        for and_first in (False, True):
            rule = "a" + " OR a AND b" * 5000
            self.assertEqual(holds(rule, {"a": True, "b": False}, and_first=and_first), and_first)

    def test_any_white_space_separates_words(self):
        self.assertTrue(holds("\ta\nAND\r\n( b )", {"a": True, "b": True}))

    def test_repeated_and_conflicting_rules(self):
        rules = ["BLOCK if a", "BLOCK if a", "ACCEPT if a"]
        self.assertEqual(apply_rules(rules, [{"a": True}, {"a": True}]), ["block", "block"])


class PartThreeParentheses(unittest.TestCase):
    def test_example(self):
        rule = 'BLOCK if (amount > 10000 OR fraud_flag) AND country != "US"'
        self.assertEqual(
            apply_rules([rule], [
                {"amount": 20000, "fraud_flag": False, "country": "US"},
                {"amount": 20000, "fraud_flag": False, "country": "FR"},
                {"amount": 50, "fraud_flag": True, "country": "FR"},
                {"amount": 50, "fraud_flag": False, "country": "FR"}]),
            ["accept", "block", "block", "accept"])

    def test_parentheses_change_the_answer(self):
        transaction = {"a": False, "b": True, "c": True}
        self.assertFalse(holds("a AND (b OR c)", transaction))
        self.assertTrue(holds("a AND b OR c", transaction))

    def test_nesting_limit(self):
        at_limit = "(" * MAX_NESTING + "a" + ")" * MAX_NESTING
        for and_first in (False, True):
            self.assertTrue(holds(at_limit, {"a": True}, and_first=and_first))
            deep = "(a AND " * MAX_NESTING + "a" + ")" * MAX_NESTING
            self.assertTrue(holds(deep, {"a": True}, and_first=and_first))
            with self.assertRaises(ValueError):
                holds("(" + at_limit + ")", {"a": True}, and_first=and_first)

    def test_groups_side_by_side_do_not_count_as_nesting(self):
        flat = " AND ".join(["(a)"] * (MAX_NESTING * 30))
        self.assertTrue(holds(flat, {"a": True}))
        self.assertTrue(holds(flat, {"a": True}, and_first=True))


class StringEquality(unittest.TestCase):
    def test_example_either_side(self):
        rules = ['BLOCK if merchant = "Acme"', 'ACCEPT if "US" = country',
                 'BLOCK if country != "US"']
        self.assertEqual(
            apply_rules(rules, [{"merchant": "Acme", "country": "US"},
                                {"merchant": "Bolt", "country": "US"},
                                {"merchant": "Bolt", "country": "FR"}]),
            ["block", "accept", "block"])

    def test_operator_words_inside_text(self):
        shop = {"merchant": "Land and Sea or (Air) = 5 > 4", "ok": True}
        self.assertTrue(holds('merchant = "Land and Sea or (Air) = 5 > 4" AND ok', shop))
        self.assertFalse(holds('merchant = "Land"', shop))

    def test_operator_letters_inside_names(self):
        self.assertTrue(holds("android AND order_ok",
                              {"android": True, "order_ok": True}))

    def test_text_match_is_exact(self):
        self.assertFalse(holds('merchant = "acme"', {"merchant": "Acme"}))
        self.assertFalse(holds('merchant = " Acme"', {"merchant": "Acme"}))
        self.assertTrue(holds('merchant = ""', {"merchant": ""}))

    def test_both_quote_marks(self):
        self.assertTrue(holds('merchant = "Joe\'s"', {"merchant": "Joe's"}))
        self.assertTrue(holds("merchant = 'say \"hi\"'", {"merchant": 'say "hi"'}))

    def test_boolean_literals(self):
        self.assertTrue(holds("trusted = false", {"trusted": False}))
        self.assertTrue(holds("TRUE != trusted", {"trusted": False}))

    def test_unicode_field_names(self):
        self.assertTrue(holds("größe > 3", {"größe": 4}))


class MalformedRules(unittest.TestCase):
    def test_syntax_errors(self):
        bad = ["", "BLOCK", "BLOCK if", "if fraud", "REVIEW if fraud", "BLOCK fraud",
               "BLOCK if if", "BLOCK if a b", "BLOCK if a AND", "BLOCK if AND a",
               "BLOCK if a AND OR b", "BLOCK if (a", "BLOCK if a)", "BLOCK if ()",
               'BLOCK if (a ")"', "BLOCK if a ( b )", "BLOCK if amount >",
               "BLOCK if > 5", "BLOCK if 1 < amount < 5", "BLOCK if 5 = 5",
               "BLOCK if 5", 'BLOCK if "text"', "BLOCK if true", "BLOCK if amount > (5)",
               "BLOCK if merchant = Acme", 'BLOCK if merchant = "Acme',
               'BLOCK if merchant > "Acme"', "BLOCK if a >= true", "BLOCK if amount > 10,000",
               "BLOCK if amount > 1.2.3", "BLOCK if amount > 10k", "BLOCK if amount > 5.", "BLOCK if amount > 5AND a",
               "BLOCK if amount > \u0665", "BLOCK if amount > \u00b2", "BLOCK if a & b",
               "BLOCK if a = b"]
        for rule in bad:
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                RuleProcessor().add_rule(rule)


class Records(unittest.TestCase):
    def test_example(self):
        records = ["id=t1, card_name=Visa, merchant_name=Acme",
                   "id=t2, card_name=Amex, merchant_name=Bolt",
                   "id=t3, card_name=Visa, merchant_name=Land and Sea",
                   "id=t4, card_name=Visa, merchant_name=Bolt"]
        rules = ['card_name != "Amex"', 'merchant_name != "Land and Sea"']
        self.assertEqual(filter_records(rules, records), [records[0], records[3]])

    def test_no_rules_repeats_and_missing_fields(self):
        records = ["id=1", "id=1", "id=2"]
        self.assertEqual(filter_records([], records), records)
        self.assertEqual(filter_records(['card_name != "Amex"'], records), records)
        self.assertEqual(filter_records(['id != "2"'], records), ["id=1", "id=1"])
        self.assertEqual(filter_records(['card_name = "Amex"'], records), [])

    def test_parse_record(self):
        self.assertEqual(parse_record('id = 7,name="Smith, Sons = Co" , note=Joe\'s a=b,empty='),
                         {"id": "7", "name": "Smith, Sons = Co", "note": "Joe's a=b", "empty": ""})

    def test_bad_records(self):
        for text in ("", "id", "id=1,", ",id=1", "=1", "id=1,id=2", 'id="1', 'id="1"x',
                     "two words=1"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_record(text)

    def test_values_are_text(self):
        with self.assertRaises(ValueError):
            filter_records(["amount > 5"], ["amount=9"])


class RandomAgainstBruteForce(unittest.TestCase):
    """The generator builds the rule text and its truth value side by side."""

    def term(self, rng, transaction, depth, and_first):
        roll = rng.random()
        if depth and roll < 0.35:
            text, value = self.condition(rng, transaction, depth - 1, and_first)
            return f"({text})", value
        if roll < 0.55:
            name = rng.choice(["f", "g"])
            return name, transaction[name]
        if roll < 0.75:
            shop = rng.choice(["x and y", "or", "(z)"])
            same = transaction["shop"] == shop
            symbol = rng.choice(["=", "!="])
            sides = [f'"{shop}"', "shop"]
            rng.shuffle(sides)
            return f" {symbol} ".join(sides), same if symbol == "=" else not same
        bound, symbol = rng.randint(-3, 3), rng.choice([">", ">=", "<", "<=", "=", "!="])
        left, right = transaction["n"], bound
        sides = ["n", str(bound)]
        if rng.random() < 0.5:
            left, right, sides = right, left, sides[::-1]
        value = {">": left > right, ">=": left >= right, "<": left < right,
                 "<=": left <= right, "=": left == right, "!=": left != right}[symbol]
        return f" {symbol} ".join(sides), value

    def condition(self, rng, transaction, depth, and_first):
        text, value = self.term(rng, transaction, depth, and_first)
        values, joiners = [value], []
        for _ in range(rng.randint(0, 3)):
            joiner = rng.choice(["AND", "OR", "and", "or"])
            more, value = self.term(rng, transaction, depth, and_first)
            text += f" {joiner} {more}"
            joiners.append(joiner.lower())
            values.append(value)
        if and_first:
            source = " ".join(str(v) + " " + j for v, j in zip(values, joiners + [""]))
            return text, eval(source)  # Python gives AND the higher rank
        total = values[0]
        for joiner, value in zip(joiners, values[1:]):
            total = (total and value) if joiner == "and" else (total or value)
        return text, total

    def test_random_rule_lists(self):
        rng = random.Random(20261226)
        for case in range(4000):
            and_first = case % 2 == 1
            transaction = {"f": rng.random() < 0.5, "g": rng.random() < 0.5,
                           "n": rng.randint(-3, 3),
                           "shop": rng.choice(["x and y", "or", "(z)"])}
            rules, truths = [], []
            for _ in range(rng.randint(0, 4)):
                action = rng.choice(["accept", "block"])
                text, value = self.condition(rng, transaction, 3, and_first)
                rules.append(f"{action} if {text}")
                truths.append((action, value))
            default = rng.choice(["accept", "block"])
            expected = next((action for action, value in truths if value), default)
            self.assertEqual(
                apply_rules(rules, [transaction], default=default, and_first=and_first),
                [expected], (rules, transaction, default, and_first))


if __name__ == "__main__":
    unittest.main()
