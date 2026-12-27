"""Tests for d027. They import only from solution."""

import random
import unittest
from fractions import Fraction
from math import floor

from solution import (
    CappedPromotion,
    Cart,
    CartItem,
    FixedPromotion,
    MinimumSpendPromotion,
    PairQuote,
    PercentagePromotion,
    Promotion,
    PromotionCatalog,
    Quote,
    best_pair,
    best_promotion,
    best_required_promotion,
)


def cart_of(subtotal, shipping=0):
    return Cart([CartItem("meal", subtotal)], shipping)


def pct(basis_points, name="pct"):
    return PercentagePromotion(name, basis_points)


def off(amount, covers_shipping=True, name="off"):
    return FixedPromotion(name, amount, covers_shipping)


def brute_pay(subtotal, shipping, percentage, fixed):
    """Price one choice from the written rules, with exact fractions."""
    if percentage is not None:
        exact = Fraction(subtotal * percentage.basis_points, 10000)
        subtotal -= floor(exact + Fraction(1, 2))
    if fixed is None:
        return subtotal + shipping
    if fixed.covers_shipping:
        return max(0, subtotal + shipping - fixed.amount_cents)
    return max(0, subtotal - fixed.amount_cents) + shipping


def brute_single(subtotal, shipping, promotions):
    best = (subtotal + shipping, None)
    for p in promotions:
        if isinstance(p, PercentagePromotion):
            pay = brute_pay(subtotal, shipping, p, None)
        else:
            pay = brute_pay(subtotal, shipping, None, p)
        if pay < best[0]:
            best = (pay, p)
    return best


class ExampleTests(unittest.TestCase):
    def test_percentage_wins(self):
        cart = Cart([CartItem("bowl", 1200, 2), CartItem("tea", 600)], 500)
        self.assertEqual((cart.subtotal_cents, cart.total_cents), (3000, 3500))
        promos = [pct(2000), off(500)]
        self.assertEqual(best_promotion(cart, promos), Quote(2900, promos[0]))

    def test_shipping_is_excluded_from_percentage(self):
        promos = [pct(3000), off(400)]
        self.assertEqual(best_promotion(cart_of(1000, 500), promos), Quote(1100, promos[1]))

    def test_fixed_reaches_shipping(self):
        promos = [pct(10000), off(1000)]
        self.assertEqual(best_promotion(cart_of(800, 300), promos), Quote(100, promos[1]))

    def test_payment_stops_at_zero(self):
        promo = off(2000)
        self.assertEqual(best_promotion(cart_of(800, 300), [promo]), Quote(0, promo))

    def test_tie_goes_to_first(self):
        a, b = pct(2500), off(500)
        self.assertIs(best_promotion(cart_of(2000), [a, b]).promotion, a)
        self.assertIs(best_promotion(cart_of(2000), [b, a]).promotion, b)

    def test_no_promotions(self):
        self.assertEqual(best_promotion(cart_of(700, 200), []), Quote(900, None))


class EdgeTests(unittest.TestCase):
    def test_empty_cart_pays_shipping(self):
        self.assertEqual(best_promotion(Cart([], 300), [pct(5000)]), Quote(300, None))
        self.assertEqual(best_promotion(Cart([], 300), [off(100)]).total_cents, 200)
        self.assertEqual(best_promotion(Cart([]), [off(100)]), Quote(0, None))

    def test_zero_savings_are_not_reported(self):
        promos = [pct(0), off(0), pct(1000)]
        self.assertEqual(best_promotion(cart_of(4), promos), Quote(4, None))

    def test_half_cent_rounds_up(self):
        self.assertEqual(pct(1000).discount_cents(cart_of(4)), 0)
        self.assertEqual(pct(1000).discount_cents(cart_of(5)), 1)
        self.assertEqual(pct(1000).discount_cents(cart_of(14)), 1)
        self.assertEqual(pct(1000).discount_cents(cart_of(15)), 2)
        self.assertEqual(pct(1250).discount_cents(cart_of(1000)), 125)

    def test_rounding_happens_once_per_cart(self):
        three_lines = Cart([CartItem(n, 5) for n in "abc"])
        self.assertEqual(pct(1000).discount_cents(three_lines), 2)

    def test_large_amounts_stay_exact(self):
        big = 10**17 + 1
        self.assertEqual(best_promotion(cart_of(big), [off(1)]).total_cents, 10**17)

    def test_promotions_may_be_a_generator(self):
        quote = best_promotion(cart_of(1000), (off(a) for a in (100, 300, 200)))
        self.assertEqual(quote.total_cents, 700)

    def test_cart_copies_its_items(self):
        items = [CartItem("a", 100)]
        cart = Cart(items, 0)
        items.append(CartItem("b", 900))
        self.assertEqual(cart.total_cents, 100)


class ValidationTests(unittest.TestCase):
    def test_bad_numbers(self):
        for bad in (-1, True, 1.5, "5", None):
            with self.subTest(bad=bad):
                for build in (
                    lambda: CartItem("a", bad),
                    lambda: CartItem("a", 100, bad),
                    lambda: Cart([], bad),
                    lambda: pct(bad),
                    lambda: off(bad),
                    lambda: MinimumSpendPromotion(off(1), bad),
                    lambda: CappedPromotion(off(1), bad),
                ):
                    with self.assertRaises(ValueError):
                        build()

    def test_range_ends(self):
        self.assertEqual(pct(10000).discount_cents(cart_of(700, 50)), 700)
        with self.assertRaises(ValueError):
            pct(10001)
        with self.assertRaises(ValueError):
            CartItem("a", 100, 0)
        self.assertEqual(CartItem("free", 0).unit_price_cents, 0)

    def test_wrong_objects(self):
        with self.assertRaises(ValueError):
            Cart([("a", 100)], 0)
        with self.assertRaises(ValueError):
            best_promotion(cart_of(100), ["10%"])
        with self.assertRaises(ValueError):
            MinimumSpendPromotion("10%", 100)
        with self.assertRaises(ValueError):
            CappedPromotion(None, 100)
        with self.assertRaises(ValueError):
            FixedPromotion("a", 100, "yes")


class RequiredAndEligibilityTests(unittest.TestCase):
    def test_required_reports_a_promotion_that_saves_nothing(self):
        a, b = pct(0, "a"), off(0, name="b")
        cart = cart_of(500, 100)
        self.assertEqual(best_promotion(cart, [a, b]), Quote(600, None))
        self.assertEqual(best_required_promotion(cart, [a, b]), Quote(600, a))
        self.assertEqual(best_required_promotion(cart, [b, a]), Quote(600, b))

    def test_required_still_takes_the_cheapest_and_breaks_ties_early(self):
        zero, five, same = off(0), off(500, name="five"), pct(2500, "same")
        quote = best_required_promotion(cart_of(2000), [zero, five, same])
        self.assertEqual(quote, Quote(1500, five))
        self.assertIs(quote.promotion, five)

    def test_required_skips_offers_that_do_not_apply(self):
        locked = MinimumSpendPromotion(off(500), 1000)
        free = pct(0)
        self.assertEqual(best_required_promotion(cart_of(999), [locked, free]), Quote(999, free))
        self.assertEqual(best_required_promotion(cart_of(999), [locked]), Quote(999, None))
        self.assertEqual(best_required_promotion(cart_of(1000), [locked]), Quote(500, locked))
        self.assertEqual(best_required_promotion(cart_of(999, 1), []), Quote(1000, None))

    def test_applies_to_follows_the_wrappers(self):
        locked = MinimumSpendPromotion(off(500), 1000)
        for promo in (locked, CappedPromotion(locked, 100),
                      MinimumSpendPromotion(locked, 0)):
            self.assertFalse(promo.applies_to(cart_of(999, 5000)))
            self.assertTrue(promo.applies_to(cart_of(1000)))
        self.assertTrue(pct(0).applies_to(Cart([])))
        self.assertTrue(off(100).applies_to(Cart([])))

    def test_eligibility_is_checked_before_the_saving(self):
        class Never(Promotion):
            name = "never"

            def applies_to(self, cart):
                return False

            def discount_cents(self, cart):
                return cart.total_cents

        cart = cart_of(1000, 100)
        for choose in (best_promotion, best_required_promotion):
            self.assertEqual(choose(cart, [Never()]), Quote(1100, None))

    def test_required_rejects_bad_entries(self):
        with self.assertRaises(ValueError):
            best_required_promotion(cart_of(100), ["10%"])


class NewTypeTests(unittest.TestCase):
    def test_free_shipping_needs_no_other_change(self):
        class FreeShipping(Promotion):
            name = "free shipping"

            def discount_cents(self, cart):
                return cart.shipping_cents

        free = FreeShipping()
        self.assertEqual(best_promotion(cart_of(1000, 400), [pct(2000), free]), Quote(1000, free))

    def test_broken_type_is_rejected(self):
        class Broken(Promotion):
            name = "broken"

            def __init__(self, saving):
                self.saving = saving

            def discount_cents(self, cart):
                return self.saving

        for saving in (-1, 1001):
            with self.assertRaises(ValueError):
                best_promotion(cart_of(1000), [Broken(saving)])
        self.assertEqual(best_promotion(cart_of(1000), [Broken(1000)]).total_cents, 0)

    def test_base_type_is_abstract(self):
        with self.assertRaises(TypeError):
            Promotion()


class VariantTests(unittest.TestCase):
    def test_items_only_fixed(self):
        promo = off(1000, covers_shipping=False)
        self.assertEqual(best_promotion(cart_of(800, 300), [promo]), Quote(300, promo))
        self.assertEqual(promo.discount_cents(cart_of(1500, 300)), 1000)

    def test_minimum_spend_boundary(self):
        promo = MinimumSpendPromotion(off(500, name="five"), 2000)
        self.assertEqual(promo.name, "five")
        self.assertEqual(promo.discount_cents(cart_of(1999, 900)), 0)
        self.assertEqual(promo.discount_cents(cart_of(2000)), 500)

    def test_cap_boundary(self):
        promo = CappedPromotion(pct(5000, "half"), 600)
        self.assertEqual(promo.name, "half")
        self.assertEqual([promo.discount_cents(cart_of(s)) for s in (1198, 1200, 1202)],
                         [599, 600, 600])

    def test_rules_combine(self):
        promo = MinimumSpendPromotion(CappedPromotion(pct(5000), 600), 1000)
        self.assertEqual([promo.discount_cents(cart_of(s)) for s in (999, 1000, 5000)],
                         [0, 500, 600])

    def test_pair_example(self):
        p10, p20, f5, f8 = pct(1000), pct(2000), off(500), off(800)
        self.assertEqual(best_pair(cart_of(3000, 500), [p10, f5, p20, f8]),
                         PairQuote(2100, p20, f8))

    def test_pair_with_one_type_or_none(self):
        p, f = pct(1000), off(300)
        self.assertEqual(best_pair(cart_of(1000, 100), [p]), PairQuote(1000, p, None))
        self.assertEqual(best_pair(cart_of(1000, 100), [f]), PairQuote(800, None, f))
        self.assertEqual(best_pair(cart_of(1000, 100), []), PairQuote(1100, None, None))

    def test_pair_fixed_unused_when_nothing_left(self):
        p, f = pct(10000), off(300)
        self.assertEqual(best_pair(cart_of(1000), [f, p]), PairQuote(0, p, None))

    def test_pair_ties_go_to_first(self):
        p1, p2 = pct(1000, "p1"), pct(1000, "p2")
        f1, f2 = off(900, name="f1"), off(950, name="f2")
        quote = best_pair(cart_of(1000), [p1, p2, f1, f2])
        self.assertEqual((quote.percentage.name, quote.fixed.name), ("p1", "f1"))

    def test_other_types_rejected(self):
        promo = CappedPromotion(pct(100), 5)
        with self.assertRaises(ValueError):
            best_pair(cart_of(100), [promo])
        with self.assertRaises(ValueError):
            PromotionCatalog([promo])

    def test_catalog(self):
        catalog = PromotionCatalog([pct(1000), off(500), pct(2000), off(900, False), off(300)])
        self.assertEqual(catalog.lowest_total_cents(cart_of(10000, 100)), 8100)
        self.assertEqual(catalog.lowest_total_cents(cart_of(2000, 100)), 1200)
        self.assertEqual(catalog.lowest_total_cents(cart_of(100, 600)), 200)
        self.assertEqual(PromotionCatalog([]).lowest_total_cents(cart_of(100, 600)), 700)


class AdversarialTests(unittest.TestCase):
    def test_order_of_a_mixed_three_way_tie(self):
        a, b, c = off(250, False, "a"), pct(2500, "b"), off(250, True, "c")
        for promos in ([a, b, c], [b, c, a], [c, a, b]):
            quote = best_promotion(cart_of(1000, 50), [pct(2400, "less")] + promos)
            self.assertEqual((quote.total_cents, quote.promotion), (800, promos[0]))

    def test_rounding_can_turn_a_larger_percentage_into_a_tie(self):
        ten, eleven = pct(1000, "ten"), pct(1100, "eleven")
        self.assertIs(best_promotion(cart_of(10), [ten, eleven]).promotion, ten)
        self.assertIs(best_pair(cart_of(10), [ten, eleven]).percentage, ten)

    def test_items_only_amount_beats_a_larger_looking_percentage(self):
        # All the money is in shipping, so only the full-bill coupon helps.
        whole, items = off(300, True, "whole"), off(5000, False, "items")
        cart = Cart([CartItem("free", 0, 3)], 900)
        self.assertEqual(best_promotion(cart, [pct(10000), items, whole]), Quote(600, whole))
        self.assertEqual(best_pair(cart, [pct(10000), items, whole]), PairQuote(600, None, whole))

    def test_wrapper_order_does_not_matter(self):
        for subtotal in (0, 999, 1000, 1001, 5000):
            cart = cart_of(subtotal, 700)
            one = MinimumSpendPromotion(CappedPromotion(off(900), 600), 1000)
            two = CappedPromotion(MinimumSpendPromotion(off(900), 1000), 600)
            self.assertEqual(one.discount_cents(cart), two.discount_cents(cart))


class AdversarialInputTests(unittest.TestCase):
    def test_non_ascii_digit_strings_are_not_numbers(self):
        for bad in ("\u0661\u0660", "\uff15", "\u00b2"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    off(bad)
                with self.assertRaises(ValueError):
                    Cart([], bad)

    def test_duplicates_of_one_object_and_equal_twins(self):
        first, twin = off(300), off(300)
        self.assertEqual(first, twin)
        cart = cart_of(1000)
        self.assertIs(best_promotion(cart, [first, twin, first]).promotion, first)
        self.assertIs(best_required_promotion(cart, [twin, first]).promotion, twin)

    def test_items_only_amount_on_an_empty_cart(self):
        promo = off(100, covers_shipping=False)
        self.assertEqual(best_promotion(Cart([], 300), [promo]), Quote(300, None))
        self.assertEqual(best_required_promotion(Cart([], 300), [promo]), Quote(300, promo))

    def test_nested_minimums_use_the_strictest(self):
        promo = off(100)
        for minimum in (500, 2000, 0):
            promo = MinimumSpendPromotion(promo, minimum)
        self.assertEqual(best_promotion(cart_of(1999), [promo]), Quote(1999, None))
        self.assertEqual(best_promotion(cart_of(2000), [promo]), Quote(1900, promo))


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(27)
        for _ in range(4000):
            top = rng.choice((12, 60, 3000))
            items = [CartItem("i", rng.randint(0, top), rng.randint(1, 3))
                     for _ in range(rng.randint(0, 3))]
            shipping = rng.randint(0, top)
            cart = Cart(items, shipping)
            subtotal = sum(i.unit_price_cents * i.quantity for i in items)
            promos = []
            for k in range(rng.randint(0, 6)):
                if rng.random() < 0.5:
                    promos.append(pct(rng.choice((0, 500, 1000, 1250, 3333, 9999, 10000)), str(k)))
                else:
                    promos.append(off(rng.randint(0, 2 * top), rng.random() < 0.6, str(k)))

            pay, chosen = brute_single(subtotal, shipping, promos)
            quote = best_promotion(cart, promos)
            self.assertEqual(quote.total_cents, pay)
            self.assertIs(quote.promotion, chosen)

            # A required promotion: the cheapest single one, and the earliest in a tie.
            forced = best_required_promotion(cart, promos)
            if promos:
                pays = [brute_pay(subtotal, shipping, p, None) if isinstance(p, PercentagePromotion)
                        else brute_pay(subtotal, shipping, None, p) for p in promos]
                self.assertEqual(forced.total_cents, min(pays))
                self.assertIs(forced.promotion, promos[pays.index(min(pays))])
            else:
                self.assertEqual(forced, Quote(subtotal + shipping, None))

            self.assertEqual(PromotionCatalog(promos).lowest_total_cents(cart), pay)

            percentages = [None] + [p for p in promos if isinstance(p, PercentagePromotion)]
            fixed = [None] + [p for p in promos if isinstance(p, FixedPromotion)]
            best = min(brute_pay(subtotal, shipping, p, f) for p in percentages for f in fixed)
            pair = best_pair(cart, promos)
            self.assertEqual(pair.total_cents, best)
            self.assertEqual(brute_pay(subtotal, shipping, pair.percentage, pair.fixed), best)


if __name__ == "__main__":
    unittest.main()
