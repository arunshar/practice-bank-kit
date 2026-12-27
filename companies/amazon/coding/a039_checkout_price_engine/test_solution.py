import random
import unittest
from fractions import Fraction

from solution import (
    BuyXGetY,
    Customer,
    Discount,
    FixedOff,
    LineItem,
    PercentOff,
    PriceEngine,
    Stacking,
    Tier,
    TierUnitPrice,
)


def units_off(rule, quantity):
    """Return the free units, read from the cents off a line at 1 cent per unit."""
    return rule.apply(LineItem("p", 1, quantity))


def total(items, discounts, tier="standard", stacking="add"):
    cart = [LineItem(*row) for row in items]
    engine = PriceEngine(discounts, Stacking(stacking))
    return engine.compute_total(cart, Customer(Tier(tier)))


class QuestionExamples(unittest.TestCase):
    def test_example_1_full_cart(self):
        cart = [("book", 1250, 2), ("mug", 800, 6), ("pen", 199, 3)]
        rules = [
            PercentOff(10, ["book"], [Tier.PREMIUM]),
            BuyXGetY(2, 1, ["mug"]),
            FixedOff(500, ["pen"]),
        ]
        self.assertEqual(total(cart, rules, "premium"), 5547)
        self.assertEqual(total(cart, rules, "standard"), 5797)

    def test_example_2_buy_three_get_two(self):
        for quantity, whole, partial in [
            (2, 0, 0), (3, 0, 0), (4, 0, 1), (5, 2, 2), (9, 2, 3), (10, 4, 4),
        ]:
            with self.subTest(quantity=quantity):
                item = LineItem("p", 100, quantity)
                self.assertEqual(BuyXGetY(3, 2).apply(item), whole * 100)
                self.assertEqual(
                    BuyXGetY(3, 2, allow_partial=True).apply(item), partial * 100
                )

    def test_example_3_stacking(self):
        percent, fixed = PercentOff(10), FixedOff(200)
        cart = [("p", 1000, 1)]
        for stacking, percent_first, fixed_first in [
            ("add", 700, 700), ("best", 800, 800), ("sequential", 700, 720),
        ]:
            with self.subTest(stacking=stacking):
                self.assertEqual(
                    total(cart, [percent, fixed], stacking=stacking), percent_first)
                self.assertEqual(
                    total(cart, [fixed, percent], stacking=stacking), fixed_first)

    def test_example_4_rounding_and_floor(self):
        self.assertEqual(total([("p", 5, 1)], [PercentOff(10)]), 4)
        self.assertEqual(total([("p", 4, 1)], [PercentOff(10)]), 4)
        self.assertEqual(total([("p", 100, 3)], [FixedOff(500)]), 0)

    def test_example_5_member_price(self):
        rule = TierUnitPrice(Tier.PREMIUM, 700)
        self.assertEqual(total([("p", 900, 2)], [rule], "premium"), 1400)
        self.assertEqual(total([("p", 900, 2)], [rule], "standard"), 1800)
        self.assertEqual(total([("p", 600, 2)], [rule], "premium"), 1200)


class DiscountRules(unittest.TestCase):
    def test_percent_eligibility(self):
        rule = PercentOff(10, ["a"], [Tier.PREMIUM])
        premium, standard = Customer(Tier.PREMIUM), Customer(Tier.STANDARD)
        self.assertTrue(rule.is_eligible(LineItem("a", 1, 1), premium))
        self.assertFalse(rule.is_eligible(LineItem("b", 1, 1), premium))
        self.assertFalse(rule.is_eligible(LineItem("a", 1, 1), standard))
        self.assertTrue(PercentOff(10).is_eligible(LineItem("b", 1, 1), standard))

    def test_percent_apply(self):
        item = LineItem("a", 333, 3)
        self.assertEqual(PercentOff(1).apply(item), 10)
        self.assertEqual(PercentOff(100).apply(item), 999)
        self.assertEqual(PercentOff(50).apply(item), 500)
        self.assertEqual(PercentOff(50).apply(item, 100), 50)
        self.assertEqual(PercentOff(50).apply(item, 0), 0)

    def test_fixed_is_per_line_and_capped(self):
        item = LineItem("a", 100, 3)
        self.assertEqual(FixedOff(50).apply(item), 50)
        self.assertEqual(FixedOff(300).apply(item), 300)
        self.assertEqual(FixedOff(301).apply(item), 300)
        self.assertEqual(FixedOff(50).apply(item, 20), 20)

    def test_free_units(self):
        self.assertEqual(
            [units_off(BuyXGetY(1, 1), q) for q in range(1, 6)], [0, 1, 1, 2, 2])
        self.assertEqual(
            [units_off(BuyXGetY(1, 2, allow_partial=True), q) for q in range(1, 6)],
            [0, 1, 2, 2, 3])

    def test_free_units_after_an_earlier_discount(self):
        # 300 minus 10 percent leaves 270 for three units, so one unit is 90.
        cart = [("p", 100, 3)]
        rules = [PercentOff(10), BuyXGetY(2, 1)]
        self.assertEqual(total(cart, rules, stacking="sequential"), 180)
        self.assertEqual(total(cart, rules, stacking="add"), 170)

    def test_kinds(self):
        self.assertEqual(
            [PercentOff.kind, FixedOff.kind, BuyXGetY.kind],
            ["PERCENT_OFF", "FIXED_OFF", "BUY_X_GET_Y"])


class Engine(unittest.TestCase):
    def test_empty_and_no_discounts(self):
        self.assertEqual(total([], [PercentOff(10)]), 0)
        self.assertEqual(total([("a", 10, 2), ("b", 5, 1)], []), 25)
        self.assertEqual(total([("a", 0, 2)], [FixedOff(5), PercentOff(100)]), 0)

    def test_line_floor_does_not_leak_to_other_lines(self):
        cart = [("a", 100, 1), ("b", 1000, 1)]
        self.assertEqual(total(cart, [FixedOff(500, ["a"])]), 1000)

    def test_quote_lines(self):
        engine = PriceEngine([FixedOff(80), PercentOff(50), FixedOff(9)])
        quote = engine.quote([LineItem("a", 100, 1), LineItem("b", 200, 2)], Customer())
        self.assertEqual(
            [(q.product_id, q.subtotal, q.applied, q.total) for q in quote.lines],
            [
                ("a", 100, (("FIXED_OFF", 80), ("PERCENT_OFF", 20)), 0),
                ("b", 400, (("FIXED_OFF", 80), ("PERCENT_OFF", 200), ("FIXED_OFF", 9)), 111),
            ])
        self.assertEqual((quote.subtotal, quote.discount, quote.total), (500, 389, 111))

    def test_best_tie_goes_to_the_earliest(self):
        cart = [LineItem("a", 1000, 1)]
        for rules, winner in [
            ([PercentOff(10), FixedOff(100)], "PERCENT_OFF"),
            ([FixedOff(100), PercentOff(10)], "FIXED_OFF"),
        ]:
            quote = PriceEngine(rules, Stacking.BEST).quote(cart, Customer())
            self.assertEqual(quote.lines[0].applied, ((winner, 100),))

    def test_new_kind_needs_no_engine_change(self):
        class FixedAnswer(Discount):
            kind = "TEST"

            def __init__(self, answer):
                super().__init__()
                self.answer = answer

            def apply(self, item, amount_due=None):
                return self.answer

        for stacking in ("add", "best", "sequential"):
            self.assertEqual(total([("a", 100, 1)], [FixedAnswer(30)], stacking=stacking), 70)
            self.assertEqual(total([("a", 100, 1)], [FixedAnswer(900)], stacking=stacking), 0)
            for bad in (-1, 1.5, None):
                with self.assertRaises(ValueError):
                    total([("a", 100, 1)], [FixedAnswer(bad)], stacking=stacking)


class BadInput(unittest.TestCase):
    def test_value_errors(self):
        item = LineItem("a", 100, 1)
        cases = [
            lambda: LineItem("", 1, 1),
            lambda: LineItem("a", -1, 1),
            lambda: LineItem("a", 1.5, 1),
            lambda: LineItem("a", 1, 0),
            lambda: LineItem("a", 1, -2),
            lambda: LineItem("a", 1, True),
            lambda: Customer("premium"),
            lambda: PercentOff(0),
            lambda: PercentOff(101),
            lambda: PercentOff(-5),
            lambda: PercentOff(10, "abc"),
            lambda: PercentOff(10, []),
            lambda: PercentOff(10, [""]),
            lambda: PercentOff(10, None, []),
            lambda: PercentOff(10, None, ["premium"]),
            lambda: FixedOff(0),
            lambda: FixedOff(-1),
            lambda: BuyXGetY(0, 1),
            lambda: BuyXGetY(1, 0),
            lambda: TierUnitPrice(Tier.PREMIUM, -1),
            lambda: TierUnitPrice("premium", 1),
            lambda: PercentOff(10).apply(item, 101),
            lambda: PercentOff(10).apply(item, -1),
            lambda: PriceEngine(["PERCENT_OFF"]),
            lambda: PriceEngine([], "add"),
            lambda: total([("a", 1, 1), ("a", 1, 2)], []),
        ]
        for number, case in enumerate(cases):
            with self.subTest(case=number), self.assertRaises(ValueError):
                case()


def cents(value):
    """Round a Fraction to cents with a half going up."""
    return (value + Fraction(1, 2)).__floor__()


def slow_amount(rule, quantity, due):
    """Work out one discount by walking over the units one at a time."""
    name = rule[0]
    if name == "percent":
        return cents(Fraction(due) * Fraction(rule[1], 100))
    if name == "fixed":
        taken = 0
        while taken < rule[1] and taken < due:
            taken += 1
        return taken
    if name == "tier":
        return max(0, due - sum(rule[1] for _ in range(quantity)))
    _, x, y, partial = rule
    units, free = list(range(quantity)), 0
    while units:
        group, units = units[:x + y], units[x + y:]
        if partial or len(group) == x + y:
            free += len(group[x:])
    return cents(sum((Fraction(due, quantity) for _ in range(free)), Fraction(0)))


def slow_total(cart, rules, tier, stacking):
    answer = 0
    for product, price, quantity in cart:
        full = price * quantity
        usable = [r for r, products, tiers in rules
                  if (products is None or product in products)
                  and (tiers is None or tier in tiers)]
        if stacking == "sequential":
            due = full
            for rule in usable:
                due -= slow_amount(rule, quantity, due)
        else:
            amounts = [slow_amount(r, quantity, full) for r in usable] or [0]
            due = max(0, full - (sum(amounts) if stacking == "add" else max(amounts)))
        answer += due
    return answer


def build(rule, products, tiers):
    limits = (products, None if tiers is None else [Tier(t) for t in tiers])
    if rule[0] == "percent":
        return PercentOff(rule[1], *limits)
    if rule[0] == "fixed":
        return FixedOff(rule[1], *limits)
    if rule[0] == "tier":
        return TierUnitPrice(Tier(tiers[0]), rule[1], products)
    return BuyXGetY(rule[1], rule[2], *limits, allow_partial=rule[3])


class Randomized(unittest.TestCase):
    def test_against_unit_by_unit_reference(self):
        rng = random.Random(39)
        for _ in range(4000):
            names = rng.sample("abcd", rng.randint(0, 4))
            cart = [(n, rng.randint(0, 60), rng.randint(1, 12)) for n in names]
            rules = []
            for _ in range(rng.randint(0, 4)):
                rule = rng.choice([
                    ("percent", rng.randint(1, 100)),
                    ("fixed", rng.randint(1, 300)),
                    ("buy", rng.randint(1, 4), rng.randint(1, 4), rng.random() < 0.5),
                    ("tier", rng.randint(0, 60)),
                ])
                products = rng.choice([None, rng.sample("abcd", rng.randint(1, 3))])
                tiers = rng.choice([None, ["standard"], ["premium"]])
                if rule[0] == "tier":
                    tiers = tiers or ["premium"]
                rules.append((rule, products, tiers))
            tier = rng.choice(["standard", "premium"])
            stacking = rng.choice(["add", "best", "sequential"])
            with self.subTest(cart=cart, rules=rules, tier=tier, stacking=stacking):
                self.assertEqual(
                    total(cart, [build(*r) for r in rules], tier, stacking),
                    slow_total(cart, rules, tier, stacking))

    def test_order_does_not_change_add_or_best(self):
        rng = random.Random(40)
        for _ in range(300):
            cart = [("a", rng.randint(0, 500), rng.randint(1, 9))]
            rules = [PercentOff(rng.randint(1, 60)), FixedOff(rng.randint(1, 900)),
                     BuyXGetY(rng.randint(1, 3), rng.randint(1, 3))]
            shuffled = rng.sample(rules, 3)
            for stacking in ("add", "best"):
                self.assertEqual(total(cart, rules, stacking=stacking),
                                 total(cart, shuffled, stacking=stacking))


class Adversarial(unittest.TestCase):
    def test_limits_that_are_not_collections(self):
        for make in (
            lambda: PercentOff(10, tiers=Tier.PREMIUM),
            lambda: PercentOff(10, product_ids=7),
            lambda: PercentOff(10, product_ids=[["a"]]),
            lambda: PriceEngine(PercentOff(10)),
        ):
            with self.assertRaises(ValueError):
                make()

    def test_free_units_around_each_multiple(self):
        rule = BuyXGetY(3, 2)
        for k in range(1, 50):
            self.assertEqual(units_off(rule, 5 * k - 1), 2 * (k - 1))
            self.assertEqual(units_off(rule, 5 * k), 2 * k)
            self.assertEqual(units_off(rule, 5 * k + 3), 2 * k)

    def test_huge_quantity_is_exact(self):
        quantity = 3 * 10**20
        self.assertEqual(
            total([("a", 199, quantity)], [BuyXGetY(2, 1)]), 199 * 2 * 10**20)

    def test_discounts_after_the_line_reaches_zero(self):
        rules = [PercentOff(100), FixedOff(5), BuyXGetY(1, 1),
                 TierUnitPrice(Tier.STANDARD, 0)]
        for stacking in ("add", "best", "sequential"):
            engine = PriceEngine(rules, Stacking(stacking))
            quote = engine.quote([LineItem("a", 7, 4)], Customer())
            self.assertEqual(quote.total, 0)
            self.assertEqual(quote.lines[0].applied, (("PERCENT_OFF", 28),))


if __name__ == "__main__":
    unittest.main()
