import random
import unittest
from datetime import time, timezone
from decimal import Decimal, localcontext
from fractions import Fraction

from solution import (
    AmountOff,
    PercentOff,
    PriceAdjustment,
    PriceCalculator,
    PriceCatalog,
    PriceRule,
    SalesTax,
    ShowtimeSchedule,
    Ticket,
    catalog_from_config,
)

FORMATS = {"standard": "10.00", "3D": "13.50", "IMAX": "18.00"}
SHOWTIMES = {"morning": "0.80", "afternoon": "1.00", "night": "1.25"}
SEAT_TIERS = {"standard": "1.00", "premium": "1.30", "VIP": "1.75"}
ADD_ONS = {"seat_selection": "2.00", "extra_legroom": "4.50", "blanket": "3.25"}


def make_catalog():
    catalog = PriceCatalog()
    for name, value in FORMATS.items():
        catalog.add_format(name, value)
    for name, value in SHOWTIMES.items():
        catalog.add_showtime(name, value)
    for name, value in SEAT_TIERS.items():
        catalog.add_seat_tier(name, value)
    for name, value in ADD_ONS.items():
        catalog.add_add_on(name, value)
    return catalog


def one_ticket_catalog(base, showtime="1", tier="1"):
    """A catalog in which every kind has the single label x, except add-ons."""
    catalog = PriceCatalog()
    catalog.add_format("x", base)
    catalog.add_showtime("x", showtime)
    catalog.add_seat_tier("x", tier)
    return catalog


X = ("x", "x", "x")


class ExampleTests(unittest.TestCase):
    def check(self, expected, *ticket):
        price = PriceCalculator(make_catalog()).price(Ticket(*ticket))
        self.assertIsInstance(price, Decimal)
        self.assertEqual(str(price), expected)

    def test_plain_ticket(self):
        self.check("10.00", "standard", "afternoon", "standard")

    def test_both_multipliers_without_add_ons(self):
        self.check("25.20", "IMAX", "morning", "VIP")

    def test_two_add_ons(self):
        self.check("30.47", "3D", "night", "premium", ["seat_selection", "blanket"])

    def test_three_add_ons(self):
        self.check("60.70", "IMAX", "night", "VIP",
                   ["seat_selection", "extra_legroom", "blanket"])

    def test_exact_half_goes_up(self):
        self.check("18.13", "standard", "night", "standard", ["extra_legroom"])


class FormulaTests(unittest.TestCase):
    def test_repeated_add_on_is_charged_twice(self):
        ticket = Ticket("3D", "morning", "premium", ("blanket", "blanket"))
        self.assertEqual(PriceCalculator(make_catalog()).price(ticket), Decimal("20.80"))

    def test_rounds_only_at_the_end(self):
        # The exact value is 0.0125. Rounding after the first multiplier would give
        # 0.03, then 0.015, and then a wrong price of 0.02.
        catalog = one_ticket_catalog("0.05", "0.5", "0.5")
        self.assertEqual(str(PriceCalculator(catalog).price(Ticket(*X))), "0.01")

    def test_just_below_a_half_goes_down(self):
        catalog = one_ticket_catalog("1.0049999999999999999999999999999999999")
        self.assertEqual(str(PriceCalculator(catalog).price(Ticket(*X))), "1.00")

    def test_half_that_binary_floats_get_wrong(self):
        self.assertEqual(round(1.005 * 1, 2), 1.0)  # The float version loses a cent.
        catalog = one_ticket_catalog("1.005")
        self.assertEqual(str(PriceCalculator(catalog).price(Ticket(*X))), "1.01")

    def test_long_values_and_low_decimal_precision(self):
        catalog = one_ticket_catalog("123456789012345678901234567890.12")
        calculator = PriceCalculator(catalog)
        with localcontext() as context:
            context.prec = 5
            self.assertEqual(str(calculator.price(Ticket(*X))),
                             "123456789012345678901234567890.12")
            self.assertEqual(str(calculator.order_total([Ticket(*X)] * 2)),
                             "246913578024691357802469135780.24")

    def test_decimal_places(self):
        catalog = one_ticket_catalog("1234.5675")
        for places, expected in ((0, "1235"), (2, "1234.57"), (3, "1234.568")):
            calculator = PriceCalculator(catalog, places=places)
            self.assertEqual(str(calculator.price(Ticket(*X))), expected)
        for bad in (-1, True, 2.0, "2", None):
            with self.assertRaises(ValueError):
                PriceCalculator(catalog, places=bad)

    def test_int_decimal_and_text_values_agree(self):
        for value in (12, "12", "12.00", Decimal("12")):
            catalog = one_ticket_catalog(value, 1, Decimal("1.5"))
            self.assertEqual(str(PriceCalculator(catalog).price(Ticket(*X))), "18.00")

    def test_random_tickets_against_integer_arithmetic(self):
        rng = random.Random(40)

        def text(hundredths):
            return f"{hundredths // 100}.{hundredths % 100:02d}"

        for _ in range(300):
            formats = {f"f{i}": rng.randint(0, 3000) for i in range(4)}
            showtimes = {f"s{i}": rng.randint(1, 300) for i in range(4)}
            tiers = {f"t{i}": rng.choice([1, 50, 100, 125, 250]) for i in range(4)}
            add_ons = {f"a{i}": rng.randint(0, 900) for i in range(5)}
            catalog = PriceCatalog()
            for table, add in ((formats, catalog.add_format),
                               (showtimes, catalog.add_showtime),
                               (tiers, catalog.add_seat_tier),
                               (add_ons, catalog.add_add_on)):
                for name, value in table.items():
                    add(name, text(value))
            calculator = PriceCalculator(catalog)
            tickets, total = [], 0
            for _ in range(5):
                f, s, t = (rng.choice(list(d)) for d in (formats, showtimes, tiers))
                chosen = rng.choices(list(add_ons), k=rng.randint(0, 6))
                cents = formats[f]
                for name in chosen:
                    cents += add_ons[name]
                # The product counts units of 1/10000 of a cent.
                whole, rest = divmod(cents * showtimes[s] * tiers[t], 10000)
                expected = whole + (1 if rest >= 5000 else 0)
                ticket = Ticket(f, s, t, chosen)
                self.assertEqual(str(calculator.price(ticket)), text(expected))
                tickets.append(ticket)
                total += expected
            self.assertEqual(str(calculator.order_total(tickets)), text(total))


class ExtensionTests(unittest.TestCase):
    def test_new_labels_reach_an_existing_calculator(self):
        catalog = make_catalog()
        calculator = PriceCalculator(catalog)
        ticket = Ticket("4DX", "late_night", "recliner", ["popcorn"])
        with self.assertRaises(ValueError):
            calculator.price(ticket)
        catalog.add_format("4DX", "22.00")
        catalog.add_showtime("late_night", "0.50")
        catalog.add_seat_tier("recliner", "2")
        catalog.add_add_on("popcorn", "6.75")
        self.assertEqual(str(calculator.price(ticket)), "28.75")
        old = Ticket("IMAX", "morning", "VIP")
        self.assertEqual(str(calculator.price(old)), "25.20")

    def test_rule_that_depends_on_the_ticket(self):
        class FreeForVip(PriceRule):
            def value_for(self, ticket):
                return 0 if ticket.seat_tier == "VIP" else "4.50"

        catalog = make_catalog()
        catalog.add_add_on("legroom", FreeForVip())
        calculator = PriceCalculator(catalog)
        self.assertEqual(
            str(calculator.price(Ticket("IMAX", "afternoon", "VIP", ["legroom"]))), "31.50")
        self.assertEqual(
            str(calculator.price(Ticket("IMAX", "afternoon", "standard", ["legroom"]))),
            "22.50")

    def test_rule_that_ignores_the_ticket(self):
        class Constant(PriceRule):
            def value_for(self, ticket):
                return "8.00"

        catalog = make_catalog()
        catalog.add_format("documentary", Constant())
        ticket = Ticket("documentary", "afternoon", "standard")
        self.assertEqual(str(PriceCalculator(catalog).price(ticket)), "8.00")

    def test_bad_values_from_a_custom_rule(self):
        class Returns(PriceRule):
            def __init__(self, value):
                self.value = value

            def value_for(self, ticket):
                return self.value

        for bad in (-1, 1.5, None, Decimal("NaN")):
            with self.assertRaises(ValueError):
                PriceCalculator(one_ticket_catalog(Returns(bad))).price(Ticket(*X))
        with self.assertRaises(ValueError):
            PriceCalculator(one_ticket_catalog(1, Returns(0))).price(Ticket(*X))


class ValidationTests(unittest.TestCase):
    def test_unknown_labels(self):
        calculator = PriceCalculator(make_catalog())
        for ticket in (
            Ticket("imax", "night", "VIP"),
            Ticket("IMAX", "Night", "VIP"),
            Ticket("IMAX", "night", "vip"),
            Ticket("IMAX", "night", "VIP", ["blanket", "pillow"]),
            Ticket("premium", "night", "VIP"),  # This label is a tier, not a format.
        ):
            with self.assertRaises(ValueError):
                calculator.price(ticket)
            with self.assertRaises(ValueError):
                calculator.order_total([ticket])

    def test_bad_numbers(self):
        bad = ("-1", -1, Decimal("-0.01"), 1.5, True, None, "", " 1", "1 ", "1.", ".5",
               "+1", "1e3", "1_0", "1/2", "1\n", "NaN", "\u0661\u0662", Decimal("NaN"),
               Decimal("Infinity"))
        catalog = PriceCatalog()
        for add in (catalog.add_format, catalog.add_showtime,
                    catalog.add_seat_tier, catalog.add_add_on):
            for value in bad:
                with self.subTest(value=value), self.assertRaises(ValueError):
                    add("label", value)
            add("label", "1")  # A rejected value must not reserve the label.

    def test_zero_price_is_allowed_and_zero_multiplier_is_not(self):
        catalog = PriceCatalog()
        catalog.add_format("free", 0)
        catalog.add_add_on("sticker", "0.00")
        for zero in (0, "0", "0.00", Decimal("0")):
            with self.assertRaises(ValueError):
                catalog.add_showtime("slot", zero)
            with self.assertRaises(ValueError):
                catalog.add_seat_tier("tier", zero)
        catalog.add_showtime("slot", "0.01")
        catalog.add_seat_tier("tier", "0.01")
        ticket = Ticket("free", "slot", "tier", ["sticker"])
        self.assertEqual(str(PriceCalculator(catalog).price(ticket)), "0.00")

    def test_labels_when_adding(self):
        catalog = make_catalog()
        for add, existing in ((catalog.add_format, "IMAX"), (catalog.add_showtime, "night"),
                              (catalog.add_seat_tier, "VIP"), (catalog.add_add_on, "blanket")):
            for bad in (existing, "", "  ", None, 3):
                with self.assertRaises(ValueError):
                    add(bad, "1.00")

    def test_ticket_labels(self):
        for args in (("", "a", "b"), ("a", None, "b"), ("a", "b", 3),
                     ("a", "b", "c", "blanket"), ("a", "b", "c", [""]),
                     ("a", "b", "c", [1])):
            with self.assertRaises(ValueError):
                Ticket(*args)

    def test_ticket_keeps_its_own_add_ons(self):
        chosen = ["blanket"]
        ticket = Ticket("standard", "afternoon", "standard", chosen)
        chosen.append("extra_legroom")
        self.assertEqual(str(PriceCalculator(make_catalog()).price(ticket)), "13.25")


class ConfigTests(unittest.TestCase):
    def config(self):
        return {"formats": dict(FORMATS), "showtimes": dict(SHOWTIMES),
                "seat_tiers": dict(SEAT_TIERS), "add_ons": dict(ADD_ONS)}

    def test_same_prices_as_the_hand_built_catalog(self):
        from_config = PriceCalculator(catalog_from_config(self.config()))
        by_hand = PriceCalculator(make_catalog())
        for f in FORMATS:
            for s in SHOWTIMES:
                for t in SEAT_TIERS:
                    for add_ons in ((), ("blanket",), tuple(ADD_ONS)):
                        ticket = Ticket(f, s, t, add_ons)
                        self.assertEqual(from_config.price(ticket), by_hand.price(ticket))

    def test_empty_section_is_allowed(self):
        config = self.config()
        config["add_ons"] = {}
        calculator = PriceCalculator(catalog_from_config(config))
        self.assertEqual(str(calculator.price(Ticket("3D", "afternoon", "standard"))), "13.50")

    def test_bad_configs(self):
        missing = self.config()
        del missing["add_ons"]
        extra = self.config()
        extra["snacks"] = {}
        negative = self.config()
        negative["formats"]["IMAX"] = "-18"
        zero = self.config()
        zero["showtimes"]["night"] = "0"
        for config in (missing, extra, negative, zero, {}):
            with self.assertRaises(ValueError):
                catalog_from_config(config)


class ScheduleTests(unittest.TestCase):
    def schedule(self):
        return ShowtimeSchedule(
            {"night": time(18), "morning": time(6), "afternoon": time(12)})

    def test_each_boundary(self):
        cases = [
            (time(0), "night"), (time(5, 59, 59, 999999), "night"),
            (time(6), "morning"), (time(11, 59, 59, 999999), "morning"),
            (time(12), "afternoon"), (time(17, 59, 59, 999999), "afternoon"),
            (time(18), "night"), (time(23, 59, 59, 999999), "night"),
        ]
        for moment, expected in cases:
            with self.subTest(moment=moment):
                self.assertEqual(self.schedule().slot_at(moment), expected)

    def test_one_slot_covers_the_day(self):
        schedule = ShowtimeSchedule({"all_day": time(9)})
        for moment in (time(0), time(8, 59), time(9), time(23, 59)):
            self.assertEqual(schedule.slot_at(moment), "all_day")

    def test_every_minute_against_a_scan(self):
        rng = random.Random(41)
        for _ in range(5):
            minutes = rng.sample(range(1440), 5)
            starts = {f"s{m}": time(m // 60, m % 60) for m in minutes}
            schedule = ShowtimeSchedule(starts)
            for now in range(1440):
                started = [m for m in minutes if m <= now]
                expected = max(started) if started else max(minutes)
                self.assertEqual(
                    schedule.slot_at(time(now // 60, now % 60)), f"s{expected}")

    def test_bad_schedules_and_moments(self):
        for starts in ({}, {"a": time(6), "b": time(6)}, {"": time(6)}, {"a": 6},
                       {"a": time(6, tzinfo=timezone.utc)}):
            with self.assertRaises(ValueError):
                ShowtimeSchedule(starts)
        for moment in (6, "06:00", None, time(6, tzinfo=timezone.utc)):
            with self.assertRaises(ValueError):
                self.schedule().slot_at(moment)


class AdjustmentTests(unittest.TestCase):
    def price(self, base, *adjustments):
        calculator = PriceCalculator(one_ticket_catalog(base), adjustments)
        return str(calculator.price(Ticket(*X)))

    def test_order_matters(self):
        self.assertEqual(self.price("20", PercentOff(10), AmountOff(5)), "13.00")
        self.assertEqual(self.price("20", AmountOff(5), PercentOff(10)), "13.50")

    def test_tax(self):
        self.assertEqual(self.price("20", SalesTax("8.875")), "21.78")
        self.assertEqual(self.price("20", SalesTax(0)), "20.00")

    def test_discount_limits(self):
        self.assertEqual(self.price("20", PercentOff(100)), "0.00")
        self.assertEqual(self.price("20", PercentOff(0)), "20.00")
        self.assertEqual(self.price("20", AmountOff("20.01")), "0.00")
        self.assertEqual(self.price("20", AmountOff("19.99")), "0.01")
        for make, value in ((PercentOff, "100.01"), (PercentOff, -1), (AmountOff, -1),
                            (SalesTax, -1), (SalesTax, 8.5)):
            with self.assertRaises(ValueError):
                make(value)

    def test_adjustments_round_once(self):
        # 0.05 x 0.5 = 0.025, and 0.025 x 0.5 = 0.0125, which rounds down to 0.01.
        self.assertEqual(self.price("0.05", PercentOff(50), PercentOff(50)), "0.01")

    def test_custom_adjustment(self):
        class NightSurcharge(PriceAdjustment):
            def apply(self, amount, ticket):
                return amount + 1 if ticket.showtime == "night" else amount

        class Broken(PriceAdjustment):
            def apply(self, amount, ticket):
                return -1

        calculator = PriceCalculator(make_catalog(), [NightSurcharge()])
        self.assertEqual(str(calculator.price(Ticket("IMAX", "night", "standard"))), "23.50")
        self.assertEqual(str(calculator.price(Ticket("IMAX", "morning", "standard"))), "14.40")
        with self.assertRaises(ValueError):
            self.price("20", Broken())

    def test_order_total_adds_rounded_prices(self):
        # Each ticket is 18.125 before rounding. Adding first would give 36.25.
        calculator = PriceCalculator(make_catalog())
        ticket = Ticket("standard", "night", "standard", ["extra_legroom"])
        self.assertEqual(str(calculator.order_total([ticket, ticket])), "36.26")
        self.assertEqual(str(calculator.order_total(iter([ticket]))), "18.13")
        self.assertEqual(str(calculator.order_total([])), "0.00")


class AdversarialTests(unittest.TestCase):
    def test_exact_fraction_from_a_rule(self):
        class OneThird(PriceRule):
            def value_for(self, ticket):
                return Fraction(1, 3)

        # 10 / 3 rounds down, and 5 / 3 rounds up.
        for base, expected in (("10", "3.33"), ("5", "1.67"), ("0.03", "0.01")):
            catalog = one_ticket_catalog(base, OneThird())
            self.assertEqual(str(PriceCalculator(catalog).price(Ticket(*X))), expected)

    def test_multiplier_covers_the_add_ons(self):
        catalog = one_ticket_catalog(0, "0.5", "3")
        catalog.add_add_on("blanket", "0.01")
        calculator = PriceCalculator(catalog)
        # 0.015 is an exact half, so it goes up.
        self.assertEqual(str(calculator.price(Ticket(*X, ["blanket"]))), "0.02")
        self.assertEqual(str(calculator.price(Ticket(*X, ["blanket"] * 1000))), "15.00")

    def test_labels_from_other_scripts_and_lookalikes(self):
        catalog = make_catalog()
        catalog.add_format("\uff13D", "99")  # a full-width 3, not the ASCII one
        calculator = PriceCalculator(catalog)
        self.assertEqual(
            str(calculator.price(Ticket("3D", "afternoon", "standard"))), "13.50")
        self.assertEqual(
            str(calculator.price(Ticket("\uff13D", "afternoon", "standard"))), "99.00")
        with self.assertRaises(ValueError):
            catalog.add_format("other", "\uff11\uff10")

    def test_duck_typed_rule_is_rejected(self):
        class NotARule:
            def value_for(self, ticket):
                return 1

        with self.assertRaises(ValueError):
            PriceCatalog().add_format("x", NotARule())


if __name__ == "__main__":
    unittest.main()
