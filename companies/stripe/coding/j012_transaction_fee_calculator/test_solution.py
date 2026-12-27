import random
import unittest

from solution import (COUNTRY_FEES, calculate_basic_fees, calculate_discounted_fees,
                      calculate_regional_fees, calculate_status_fees, discount_percent,
                      get_fee_config)

HEADER = "id,reference,amount,currency,date,merchant_id,buyer_country,transaction_type,payment_provider,status"
OUT = "id,transaction_type,payment_provider,fee"
DONE, FAILED, PENDING = "payment_completed", "payment_failed", "payment_pending"


def line(id_, amount, provider="card", country="us", status=DONE, merchant="m_1", date="2026-01-05"):
    return f"{id_},ref,{amount},eur,{date},{merchant},{country},payment,{provider},{status}"


def table(*lines):
    return "\n".join((HEADER,) + lines)


def fees_of(output):
    """The fee column of an output CSV whose cells hold no commas."""
    return [int(text.rsplit(",", 1)[1]) for text in output.split("\n")[1:]]


FOUR = (line("py_1", 1000, "card", "ie"),
        line("py_2", 2500, "card", "us", FAILED),
        line("py_3", 3400, "klarna", "ie"),
        line("py_4", 5000, "bank_transfer", "fr"))


class SourceExamples(unittest.TestCase):
    def test_part_1(self):
        self.assertEqual(calculate_basic_fees(table(*FOUR)),
                         OUT + "\npy_1,payment,card,59\npy_2,payment,card,102"
                         "\npy_3,payment,klarna,169\npy_4,payment,bank_transfer,40")

    def test_part_2(self):
        data = table(*FOUR, line("py_5", 2000, "card", "ie", PENDING))
        self.assertEqual(calculate_regional_fees(data),
                         OUT + "\npy_1,payment,card,39\npy_2,payment,card,0"
                         "\npy_3,payment,klarna,125\npy_4,payment,bank_transfer,40"
                         "\npy_5,payment,card,0")

    def test_part_3_eleventh_payment(self):
        data = table(*(line(f"t{i}", 1500, "card", "ie") for i in range(1, 12)))
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES)), [48] * 10 + [43])


class Rules(unittest.TestCase):
    def test_get_fee_config(self):
        self.assertEqual(get_fee_config("ie", "card"), (0.019, 20))
        self.assertEqual(get_fee_config("ie", "klarna"), (0.025, 40))
        self.assertEqual(get_fee_config("ie", "bank_transfer"), (0.008, 0))
        self.assertEqual(get_fee_config("de", "card"), (0.029, 30))
        with self.assertRaises(ValueError):
            get_fee_config("ie", "cash")

    def test_ireland_bank_transfer_differs_between_parts(self):
        data = table(line("a", 5000, "bank_transfer", "ie"))
        self.assertEqual(fees_of(calculate_regional_fees(data)), [40])
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES)), [30])

    def test_country_match_is_case_sensitive(self):
        self.assertEqual(fees_of(calculate_regional_fees(table(line("a", 1000, "card", "IE")))), [59])

    def test_part_1_ignores_status(self):
        self.assertEqual(fees_of(calculate_basic_fees(table(line("a", 1000, status=FAILED)))), [59])

    def test_unlisted_status_is_not_charged(self):
        data = table(line("a", 1000, status="payment_refunded"))
        self.assertEqual(fees_of(calculate_regional_fees(data)), [0])
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES)), [0])

    def test_zero_amount_pays_the_fixed_fee(self):
        data = table(line("a", 0), line("b", 0, "bank_transfer"))
        self.assertEqual(fees_of(calculate_basic_fees(data)), [30, 0])

    def test_discount_tier_edges(self):
        want = {1: 0, 10: 0, 11: 10, 50: 10, 51: 15, 100: 15, 101: 20, 5000: 20}
        self.assertEqual({n: discount_percent(n) for n in want}, want)
        for bad in (0, -1):
            with self.assertRaises(ValueError):
                discount_percent(bad)

    def test_tier_edges_inside_the_file(self):
        data = table(*(line(str(i), 100000, "bank_transfer", "fr") for i in range(1, 103)))
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES)),
                         [800] * 10 + [720] * 40 + [680] * 50 + [640] * 2)

    def test_only_completed_rows_move_the_count(self):
        rows = [line(str(i), 100000, "bank_transfer") for i in range(10)]
        rows += [line("f", 100000, "bank_transfer", status=FAILED),
                 line("p", 100000, "bank_transfer", status=PENDING),
                 line("other", 100000, "bank_transfer", merchant="m_2"),
                 line("x", 100000, "bank_transfer")]
        self.assertEqual(fees_of(calculate_discounted_fees(table(*rows), COUNTRY_FEES)),
                         [800] * 10 + [0, 0, 800, 720])

    def test_fallback_to_default(self):
        fees = {"ie": {"card": (0.01, 1)}, "default": {"card": (0.02, 2), "klarna": (0.03, 3)}}
        data = table(line("a", 1000, "card", "ie"), line("b", 1000, "klarna", "ie"),
                     line("c", 1000, "card", "zz"))
        self.assertEqual(fees_of(calculate_discounted_fees(data, fees)), [11, 33, 22])

    def test_exact_arithmetic_at_a_whole_cent(self):
        # 750 * 3.6% is exactly 27, but the float product is a little below 27.
        self.assertEqual(int(750 * 0.036), 26)
        fees = {"default": {"card": (0.036, 0)}}
        self.assertEqual(fees_of(calculate_discounted_fees(table(line("a", 750)), fees)), [27])


class ClarifyingQuestions(unittest.TestCase):
    def test_round_first(self):
        # Base 51.35. Discount first gives 46.215. Floor first gives 51 * 0.9 = 45.9.
        data = table(*(line(str(i), 1650, "card", "ie") for i in range(11)))
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES))[-1], 46)
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES, round_first=True))[-1], 45)

    def test_shared_or_per_country_count(self):
        rows = [line(str(i), 100000, "bank_transfer", "fr") for i in range(10)]
        data = table(*rows, line("x", 100000, "bank_transfer", "us"))
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES))[-1], 720)
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES, per_country=True))[-1], 800)

    def test_monthly_reset(self):
        rows = [line(str(i), 100000, "bank_transfer", date="2026-01-31") for i in range(10)]
        data = table(*rows, line("jan", 100000, "bank_transfer", date="2026-01-01"),
                     line("feb", 100000, "bank_transfer", date="2026-02-01"),
                     line("next_year", 100000, "bank_transfer", date="2027-01-01"))
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES))[-3:], [720] * 3)
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES, reset_monthly=True))[-3:],
                         [720, 800, 800])

    def test_monthly_reset_needs_a_valid_date(self):
        data = table(line("a", 1000, date="05/01/2026"))
        self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES)), [59])
        with self.assertRaises(ValueError):
            calculate_discounted_fees(data, COUNTRY_FEES, reset_monthly=True)


class StatusVariant(unittest.TestCase):
    RULES = {("default", "card", DONE): (0.021, 30), ("default", "klarna", DONE): (0.015, 50),
             ("default", "card", FAILED): (0, 5), ("ie", "card", DONE): (0.01, 10)}

    def test_rate_per_status(self):
        data = table(line("a", 1000), line("b", 3400, "klarna"), line("c", 1000, status=FAILED),
                     line("d", 1000, country="ie"), line("e", 1000, country="ie", status=FAILED))
        self.assertEqual(calculate_status_fees(data, self.RULES),
                         OUT + "\na,payment,card,51\nb,payment,klarna,101\nc,payment,card,5"
                         "\nd,payment,card,20\ne,payment,card,5")

    def test_missing_rule(self):
        with self.assertRaises(ValueError):
            calculate_status_fees(table(line("a", 1000, status=PENDING)), self.RULES)


class Parsing(unittest.TestCase):
    def all_parts(self):
        return (calculate_basic_fees, calculate_regional_fees,
                lambda data: calculate_discounted_fees(data, COUNTRY_FEES))

    def test_no_rows(self):
        for part in self.all_parts():
            for data in ("", "  \n\n", HEADER, HEADER + "\n"):
                self.assertEqual(part(data), OUT)

    def test_line_endings_blank_lines_and_spaces(self):
        data = HEADER.replace(",", ", ") + "\r\n\r\n" + line("a", " 1000 ") + "\r\n\r\n"
        self.assertEqual(calculate_basic_fees(data), OUT + "\na,payment,card,59")

    def test_columns_are_found_by_name(self):
        names = HEADER.split(",")
        cells = line("a", 1000, "klarna").split(",")
        data = ",".join(reversed(names)) + ",note\n" + ",".join(reversed(cells)) + ",hello"
        self.assertEqual(calculate_basic_fees(data), OUT + "\na,payment,klarna,85")

    def test_quoted_cells(self):
        self.assertEqual(calculate_basic_fees(table(line('"a,1"', 1000))), OUT + '\n"a,1",payment,card,59')

    def test_bad_rows_raise(self):
        good = line("a", 1000)
        bad = [table("a,ref,1000"), table(good + ",extra"), table(line('"a', 1000)),
               HEADER.replace("status", "state") + "\n" + good,
               HEADER + ",id\n" + good + ",a"]
        bad += [table(line("a", amount)) for amount in ("", "-5", "10.5", "1_000", "\u0661\u0662", "abc")]
        for part in self.all_parts():
            for data in bad:
                with self.subTest(data=data), self.assertRaises(ValueError):
                    part(data)

    def test_bad_amount_raises_on_an_unpaid_row(self):
        for part in self.all_parts():
            with self.assertRaises(ValueError):
                part(table(line("a", "x", status=FAILED)))

    def test_unknown_provider(self):
        for part in self.all_parts():
            with self.assertRaises(ValueError):
                part(table(line("a", 1000, "cash")))
        unpaid = table(line("a", 1000, "cash", status=FAILED))
        with self.assertRaises(ValueError):
            calculate_basic_fees(unpaid)
        self.assertEqual(fees_of(calculate_regional_fees(unpaid)), [0])
        self.assertEqual(fees_of(calculate_discounted_fees(unpaid, COUNTRY_FEES)), [0])

    def test_blank_merchant(self):
        with self.assertRaises(ValueError):
            calculate_discounted_fees(table(line("a", 1000, merchant="")), COUNTRY_FEES)
        unpaid = table(line("a", 1000, merchant="", status=FAILED))
        self.assertEqual(fees_of(calculate_discounted_fees(unpaid, COUNTRY_FEES)), [0])

    def test_negative_rule(self):
        for rule in ((-0.01, 30), (0.01, -30)):
            with self.assertRaises(ValueError):
                calculate_discounted_fees(table(line("a", 1000)), {"default": {"card": rule}})


# Rates in tenths of a percent, typed separately from the solution's table.
PER_MILLE = {"ie": {"card": (19, 20), "klarna": (25, 40), "bank_transfer": (6, 0)},
             "de": {"card": (25, 25), "klarna": (30, 45), "bank_transfer": (7, 0)},
             "fr": {"card": (27, 28), "klarna": (32, 48), "bank_transfer": (8, 0)},
             "us": {"card": (29, 30), "klarna": (35, 50), "bank_transfer": (8, 0)}}


def brute_force(rows):
    """Recount the merchant's earlier completed rows for every row, with integers only."""
    out = [OUT]
    for i, (id_, amount, provider, country, status, merchant) in enumerate(rows):
        fee = 0
        if status == DONE:
            nth = 1 + sum(1 for r in rows[:i] if r[4] == DONE and r[5] == merchant)
            keep = 100 - (0 if nth < 11 else 10 if nth < 51 else 15 if nth < 101 else 20)
            rate, fixed = PER_MILLE[country][provider]
            fee = (amount * rate + fixed * 1000) * keep // 100000
        out.append(f"{id_},payment,{provider},{fee}")
    return "\n".join(out)


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(12)
        for case in range(60):
            merchants = [f"m_{k}" for k in range(rng.randint(1, 3))]
            rows = [(f"t{i}", rng.choice([rng.randint(0, 300), rng.randint(0, 10**7)]),
                     rng.choice(["card", "klarna", "bank_transfer"]), rng.choice(list(PER_MILLE)),
                     rng.choice([DONE, DONE, DONE, FAILED, PENDING]), rng.choice(merchants))
                    for i in range(rng.randint(0, 250))]
            data = table(*(line(*row) for row in rows))
            self.assertEqual(calculate_discounted_fees(data, COUNTRY_FEES), brute_force(rows), case)


class Adversarial(unittest.TestCase):
    def test_date_shape_is_strict_only_when_it_is_read(self):
        for date in ("2026-1-5", "2026-02-30", "\u0662\u0660\u0662\u0666-01-05", "05/01/2026"):
            data = table(line("a", 1000, date=date))
            with self.subTest(date=date), self.assertRaises(ValueError):
                calculate_discounted_fees(data, COUNTRY_FEES, reset_monthly=True)
            self.assertEqual(fees_of(calculate_discounted_fees(data, COUNTRY_FEES)), [59])
            unpaid = table(line("a", 1000, date=date, status=FAILED))
            self.assertEqual(fees_of(calculate_discounted_fees(unpaid, COUNTRY_FEES, reset_monthly=True)), [0])

    def test_interleaved_merchants_reach_the_tier_separately(self):
        rows = [line(f"{m}{i}", 100000, "bank_transfer", "fr", merchant=m)
                for i in range(11) for m in ("m_1", "M_1")]
        self.assertEqual(fees_of(calculate_discounted_fees(table(*rows), COUNTRY_FEES)),
                         [800] * 20 + [720] * 2)

    def test_duplicate_ids_are_separate_payments(self):
        rows = [line("same", 100000, "bank_transfer", "fr")] * 11
        self.assertEqual(fees_of(calculate_discounted_fees(table(*rows), COUNTRY_FEES)), [800] * 10 + [720])

    def test_space_after_a_closing_quote(self):
        with self.assertRaises(ValueError):
            calculate_basic_fees(table(line('"a" ', 1000)))


if __name__ == "__main__":
    unittest.main()
