"""Tests for j018. They import only from the module `solution`."""
import random
import unittest
from fractions import Fraction

from solution import process_events, process_partial_refund_events


class SourceExamples(unittest.TestCase):
    def test_part1(self):
        events = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,ADD_GIFTCARD,cust2,gc2,2000,15",
                  "3,CHARGE,chg1,cust2,3000,10000", "4,CHARGE,chg2,cust1,3000,10000"]
        self.assertEqual(process_events(events, []), ["", "", "1000,gc2:2000", "0,gc1:3000"])

    def test_part2(self):
        events = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,ADD_GIFTCARD,cust1,gc2,4000,5",
                  "3,CHARGE,chg1,cust1,6000,10000", "11,CHARGE,chg2,cust1,1000,10000"]
        self.assertEqual(process_events(events, []), ["", "", "0,gc1:2000,gc2:4000", "1000"])

    def test_part3(self):
        events = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,CHARGE,chg1,cust1,15000,90210"]
        rates = ["80000-89999:0.02", "90000-99999:0.05"]
        self.assertEqual(process_events(events, rates), ["", "10500,gc1:5000"])

    def test_part4(self):
        events = ["1,ADD_GIFTCARD,cust1,gc1,5000,10", "2,CHARGE,chg1,cust1,15000,90210",
                  "3,REFUND,chg1,12000"]
        self.assertEqual(process_events(events, ["90000-99999:0.05"]),
                         ["", "10500,gc1:5000", "10500,1500"])

    def test_refund_card_is_reused(self):
        events = ["1,ADD_GIFTCARD,cust_1,gc_1,10000,10", "2,CHARGE,chg_1,cust_1,20000,15000",
                  "3,REFUND,chg_1,21000", "15,CHARGE,chg_2,cust_1,5000,15000",
                  "16,ADD_GIFTCARD,cust_1,gc_2,3000,20", "17,CHARGE,chg_3,cust_1,9000,15000"]
        self.assertEqual(process_events(events, ["10000-20000:0.10"]),
                         ["", "11000,gc_1:10000", "11000,10000", "0,REFUND_chg_1:5000", "",
                          "1100,REFUND_chg_1:5000,gc_2:3000"])


class GiftCardRules(unittest.TestCase):
    def test_no_events(self):
        self.assertEqual(process_events([], []), [])

    def test_customer_without_cards(self):
        self.assertEqual(process_events(["1,CHARGE,a,c,700,00501"], []), ["700"])

    def test_expiry_is_strict(self):
        for now, expected in ((9, "0,g:100"), (10, "100"), (11, "100")):
            with self.subTest(now=now):
                out = process_events(["1,ADD_GIFTCARD,c,g,100,10", f"{now},CHARGE,a,c,100,10000"], [])
                self.assertEqual(out[1], expected)

    def test_card_that_is_expired_when_added(self):
        self.assertEqual(process_events(["5,ADD_GIFTCARD,c,g,100,5", "5,CHARGE,a,c,100,10000"], []),
                         ["", "100"])

    def test_expired_card_does_not_block_a_valid_one(self):
        events = ["1,ADD_GIFTCARD,c,old,100,3", "1,ADD_GIFTCARD,c,new,100,9", "3,CHARGE,a,c,150,10000"]
        self.assertEqual(process_events(events, [])[-1], "50,new:100")

    def test_expiry_compares_as_numbers(self):
        events = ["1,ADD_GIFTCARD,c,a,100,10", "1,ADD_GIFTCARD,c,b,100,9", "2,CHARGE,x,c,100,10000"]
        self.assertEqual(process_events(events, [])[-1], "0,b:100")

    def test_equal_expiry_uses_smaller_card_id_as_text(self):
        events = ["1,ADD_GIFTCARD,c,gc9,100,50", "1,ADD_GIFTCARD,c,gc10,100,50",
                  "2,CHARGE,x,c,100,10000", "3,CHARGE,y,c,100,10000"]
        self.assertEqual(process_events(events, [])[2:], ["0,gc10:100", "0,gc9:100"])

    def test_no_expiry_field_is_used_last(self):
        events = ["1,ADD_GIFTCARD,c,a,100,", "1,ADD_GIFTCARD,c,z,100,1000000000000",
                  "2,CHARGE,x,c,100,10000", "3,CHARGE,y,c,100,10000"]
        self.assertEqual(process_events(events, [])[2:], ["0,z:100", "0,a:100"])

    def test_two_cards_without_expiry_tie_on_card_id(self):
        events = ["1,ADD_GIFTCARD,c,b,100,", "1,ADD_GIFTCARD,c,a,100,", "2,CHARGE,x,c,60,10000",
                  "2,CHARGE,y,c,60,10000"]
        self.assertEqual(process_events(events, [])[2:], ["0,a:60", "0,a:40,b:20"])

    def test_exact_balance_and_drained_card_is_not_listed(self):
        events = ["1,ADD_GIFTCARD,c,a,100,9", "2,CHARGE,x,c,100,10000", "3,CHARGE,y,c,1,10000"]
        self.assertEqual(process_events(events, [])[1:], ["0,a:100", "1"])

    def test_zero_amounts(self):
        events = ["1,ADD_GIFTCARD,c,a,0,9", "1,ADD_GIFTCARD,c,b,50,10",
                  "2,CHARGE,x,c,0,10000", "2,CHARGE,y,c,20,10000"]
        self.assertEqual(process_events(events, [])[2:], ["0", "0,b:20"])

    def test_equal_timestamps_run_in_input_order(self):
        events = ["2,CHARGE,x,c,10,10000", "2,ADD_GIFTCARD,c,a,10,9", "2,CHARGE,y,c,10,10000"]
        self.assertEqual(process_events(events, []), ["10", "", "0,a:10"])

    def test_customers_do_not_share_cards(self):
        events = ["1,ADD_GIFTCARD,c,a,10,9", "2,CHARGE,x,d,10,10000", "2,CHARGE,y,c,10,10000"]
        self.assertEqual(process_events(events, [])[1:], ["10", "0,a:10"])


class SurchargeRules(unittest.TestCase):
    def test_range_ends_are_inclusive_and_order_is_free(self):
        rates = ["90000-90000:0.5", "00501-00600:0.1", "20000-29999:1"]
        cases = {"00500": "100", "00501": "110", "00600": "110", "00601": "100", "19999": "100",
                 "20000": "200", "29999": "200", "30000": "100", "89999": "100", "90000": "150",
                 "90001": "100"}
        for zip_code, expected in cases.items():
            with self.subTest(zip_code=zip_code):
                self.assertEqual(process_events([f"1,CHARGE,a,c,100,{zip_code}"], rates), [expected])

    def test_adjacent_ranges(self):
        rates = ["10000-14999:0.01", "15000-19999:0.02"]
        events = ["1,CHARGE,a,c,100,14999", "1,CHARGE,b,c,100,15000"]
        self.assertEqual(process_events(events, rates), ["101", "102"])

    def test_no_surcharge_when_gift_card_covers_all(self):
        # The balance equals the amount before the surcharge, so the card pays nothing.
        events = ["1,ADD_GIFTCARD,c,g,1000,9", "2,CHARGE,a,c,1000,10000"]
        self.assertEqual(process_events(events, ["10000-10000:0.05"])[-1], "0,g:1000")

    def test_decimal_rate_is_exact(self):
        # Truncating the float product 100 * 1.15 gives 114.
        self.assertEqual(process_events(["1,CHARGE,a,c,100,10000"], ["10000-10000:0.15"]), ["115"])
        # This value is too large for a 53-bit float.
        self.assertEqual(process_events(["1,CHARGE,a,c,100000000000000000100,10000"],
                                        ["10000-10000:0.07"]), ["107000000000000000107"])

    def test_fractional_surcharge_is_rejected(self):
        with self.assertRaises(ValueError):
            process_events(["1,CHARGE,a,c,10,10000"], ["10000-10000:0.05"])


class RefundRules(unittest.TestCase):
    RATES = ["10000-10000:0.10"]
    PAID = ["1,ADD_GIFTCARD,c,g,500,5", "2,CHARGE,a,c,1500,10000"]  # card 1100, gift 500

    def test_split_of_refund(self):
        for amount, expected in ((0, "0,0"), (1000, "1000,0"), (1099, "1099,0"), (1100, "1100,0"),
                                 (1101, "1100,1"), (1600, "1100,500")):
            with self.subTest(amount=amount):
                out = process_events(self.PAID + [f"3,REFUND,a,{amount}"], self.RATES)
                self.assertEqual(out[-1], expected)

    def test_refund_creates_card_only_for_a_remainder(self):
        out = process_events(self.PAID + ["3,REFUND,a,1100", "4,CHARGE,b,c,100,20000"], self.RATES)
        self.assertEqual(out[-1], "100")

    def test_refund_after_original_card_expired_never_expires(self):
        out = process_events(self.PAID + ["99,REFUND,a,1600", "999999,CHARGE,b,c,600,20000"], self.RATES)
        self.assertEqual(out[-2:], ["1100,500", "100,REFUND_a:500"])

    def test_refund_goes_to_the_customer_of_the_charge(self):
        events = self.PAID + ["3,REFUND,a,1600", "4,CHARGE,b,other,100,20000", "4,CHARGE,d,c,100,20000"]
        self.assertEqual(process_events(events, self.RATES)[-2:], ["100", "0,REFUND_a:100"])

    def test_original_card_keeps_only_its_unspent_money(self):
        events = ["1,ADD_GIFTCARD,c,g,500,50", "2,CHARGE,a,c,300,20000", "3,REFUND,a,300",
                  "4,CHARGE,b,c,600,20000"]
        self.assertEqual(process_events(events, self.RATES)[1:],
                         ["0,g:300", "0,300", "100,REFUND_a:300,g:200"])

    def test_refund_of_a_charge_paid_with_store_credit(self):
        events = self.PAID + ["3,REFUND,a,1600", "4,CHARGE,b,c,500,20000", "5,REFUND,b,500",
                              "6,CHARGE,d,c,500,20000"]
        self.assertEqual(process_events(events, self.RATES)[-3:],
                         ["0,REFUND_a:500", "0,500", "0,REFUND_b:500"])

    def test_bad_refunds(self):
        for tail in (["3,REFUND,a,1601"], ["3,REFUND,nope,1"], ["3,REFUND,a,1", "4,REFUND,a,1"],
                     ["3,REFUND,a,0", "4,REFUND,a,0"], ["3,REFUND,a,-1"]):
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                process_events(self.PAID + tail, self.RATES)

    def test_half_used_card_expires_and_loses_its_rest(self):
        events = ["1,ADD_GIFTCARD,c,g,500,5", "4,CHARGE,a,c,200,20000", "5,CHARGE,b,c,300,20000",
                  "5,REFUND,a,200", "5,ADD_GIFTCARD,c,h,50,6", "5,CHARGE,d,c,300,20000"]
        self.assertEqual(process_events(events, self.RATES),
                         ["", "0,g:200", "300", "0,200", "", "50,REFUND_a:200,h:50"])

    def test_refund_of_a_charge_whose_id_looks_like_a_refund(self):
        events = ["1,ADD_GIFTCARD,c,g,30,", "1,CHARGE,a,c,10,20000", "1,CHARGE,REFUND_a,c,10,20000",
                  "1,REFUND,REFUND_a,10", "1,REFUND,a,10", "1,CHARGE,z,c,30,20000"]
        self.assertEqual(process_events(events, [])[-1], "0,REFUND_REFUND_a:10,REFUND_a:10,g:10")

    def test_zero_refund_makes_no_card(self):
        # REFUND_a is still a free id after a refund of 0.
        events = self.PAID + ["3,REFUND,a,0", "3,ADD_GIFTCARD,c,REFUND_a,7,9", "3,CHARGE,b,c,7,20000"]
        self.assertEqual(process_events(events, self.RATES)[-3:], ["0,0", "", "0,REFUND_a:7"])

    def test_refund_card_id_collision(self):
        events = ["1,ADD_GIFTCARD,c,REFUND_a,10,", "2,CHARGE,a,c,10,20000", "3,REFUND,a,10"]
        with self.assertRaises(ValueError):
            process_events(events, [])


class PartialRefundVariant(unittest.TestCase):
    PAID = ["1,ADD_GIFTCARD,c,g,500,5", "2,CHARGE,a,c,1500,10000"]
    RATES = ["10000-10000:0.10"]

    def test_card_first_across_refunds(self):
        events = self.PAID + ["3,REFUND,a,1000", "4,REFUND,a,300", "5,REFUND,a,300",
                              "6,CHARGE,b,c,600,20000"]
        self.assertEqual(process_partial_refund_events(events, self.RATES)[2:],
                         ["1000,0", "100,200", "0,300", "100,REFUND_a:500"])

    def test_top_up_after_the_store_credit_was_drained(self):
        events = self.PAID + ["3,REFUND,a,1200", "4,CHARGE,b,c,100,20000", "5,REFUND,a,50",
                              "6,CHARGE,d,c,60,20000"]
        self.assertEqual(process_partial_refund_events(events, self.RATES)[2:],
                         ["1100,100", "0,REFUND_a:100", "0,50", "10,REFUND_a:50"])

    def test_top_up_while_one_cent_is_left(self):
        events = self.PAID + ["3,REFUND,a,1200", "4,CHARGE,b,c,99,20000", "5,REFUND,a,50",
                              "6,CHARGE,d,c,51,20000", "7,CHARGE,e,c,5,20000"]
        self.assertEqual(process_partial_refund_events(events, self.RATES)[3:],
                         ["0,REFUND_a:99", "0,50", "0,REFUND_a:51", "5"])

    def test_total_is_capped(self):
        with self.assertRaises(ValueError):
            process_partial_refund_events(self.PAID + ["3,REFUND,a,1600", "4,REFUND,a,1"], self.RATES)


class Validation(unittest.TestCase):
    def test_bad_events(self):
        cases = [
            [""], ["1"], ["1,VOID,a"], ["1,CHARGE,a,c,10"], ["1,REFUND,a,1,2"],
            ["-1,CHARGE,a,c,10,10000"], ["1,CHARGE,a,c,-10,10000"], ["1,CHARGE,a,c,1.5,10000"],
            ["1,CHARGE,a,c,\u0661\u0662,10000"], ["1,CHARGE,a,c,\u00b2,10000"],
            ["1,CHARGE,a,c,10,1000"], ["1,CHARGE,a,c,10,100000"],
            ["1,CHARGE,a,c,10,1000\u0661"], ["1,CHARGE,,c,10,10000"], ["1,CHARGE,a,,10,10000"],
            ["1,ADD_GIFTCARD,c,,10,9"], ["1,ADD_GIFTCARD,,g,10,9"], ["1,ADD_GIFTCARD,c,g,10,never"],
            ["2,CHARGE,a,c,10,10000", "1,CHARGE,b,c,10,10000"],
            ["1,CHARGE,a,c,10,10000", "1,CHARGE,a,c,10,10000"],
            ["1,ADD_GIFTCARD,c,g,10,9", "1,ADD_GIFTCARD,d,g,10,9"],
        ]
        for events in cases:
            with self.subTest(events=events), self.assertRaises(ValueError):
                process_events(events, [])

    def test_bad_ranges(self):
        for rates in (["1000-2000:0.1"], ["20000-10000:0.1"], ["10000-20000:-0.1"], ["10000-20000"],
                      ["10000-20000:"], ["10000-20000:0.1", "20000-30000:0.1"],
                      ["10000-90000:0.1", "20000-30000:0.1"], ["10000-20000:0.\u0661"]):
            with self.subTest(rates=rates), self.assertRaises(ValueError):
                process_events([], rates)


class BruteForce:
    """A direct model: scan every card and every range on each charge."""

    def __init__(self, rates):
        self.rates = rates   # list of (start, end, whole percent)
        self.cards = []      # dicts, never removed
        self.paid = {}       # charge_id -> [customer, card money left, gift money left]

    def add(self, customer, card_id, amount, expiry):
        self.cards.append({"who": customer, "id": card_id, "left": amount, "end": expiry})

    def charge(self, now, charge_id, customer, amount, zip_code):
        used, rest = {}, amount
        while rest:
            usable = [c for c in self.cards if c["who"] == customer and c["left"]
                      and (c["end"] is None or now < c["end"])]
            if not usable:
                break
            card = min(usable, key=lambda c: (float("inf") if c["end"] is None else c["end"], c["id"]))
            take = min(rest, card["left"])
            card["left"] -= take
            rest -= take
            used[card["id"]] = take
        percent = next((p for a, b, p in self.rates if a <= int(zip_code) <= b), 0)
        total = Fraction(rest * (100 + percent), 100)
        assert total.denominator == 1
        self.paid[charge_id] = [customer, int(total), amount - rest]
        return ",".join([str(total)] + [f"{k}:{used[k]}" for k in sorted(used)])

    def refund(self, charge_id, amount):
        customer, card, _ = self.paid[charge_id]
        to_card = min(card, amount)
        to_gift = amount - to_card
        self.paid[charge_id][1] -= to_card
        self.paid[charge_id][2] -= to_gift
        name = "REFUND_" + charge_id
        for existing in self.cards:
            if existing["id"] == name:
                existing["left"] += to_gift
                break
        else:
            self.add(customer, name, to_gift, None)
        return f"{to_card},{to_gift}"


def random_case(rng, many_refunds):
    """Build (events, rates, expected). Gift money stays a multiple of 100, so rates come out whole."""
    cuts = sorted(rng.sample(range(100000), 6))
    ranges = [(cuts[i], cuts[i + 1], rng.choice([0, 1, 5, 7, 15, 29])) for i in (0, 2, 4)]
    model = BruteForce(ranges)
    rates = [f"{a:05d}-{b:05d}:{p / 100:.2f}" for a, b, p in ranges]
    rng.shuffle(rates)
    events, expected, refunded = [], [], set()
    now = 0
    for i in range(rng.randint(1, 40)):
        now += rng.choice([0, 0, 1, 1, 2, 5])
        who = rng.choice(["ann", "bob"])
        roll = rng.random()
        open_charges = [c for c in model.paid if many_refunds or c not in refunded]
        if roll < 0.45:
            card_id = rng.choice(["gc", "GC", "S", "a"]) + str(i)
            amount = 100 * rng.randint(0, 6)
            expiry = rng.choice([None, now, now + 1, now + 2, now + 4, now + 12])
            model.add(who, card_id, amount, expiry)
            events.append(f"{now},ADD_GIFTCARD,{who},{card_id},{amount},{'' if expiry is None else expiry}")
            expected.append("")
        elif roll < 0.8 or not open_charges:
            amount = 100 * rng.randint(0, 14)
            zip_code = f"{rng.choice(cuts + [rng.randrange(100000)]):05d}"
            events.append(f"{now},CHARGE,ch{i},{who},{amount},{zip_code}")
            expected.append(model.charge(now, f"ch{i}", who, amount, zip_code))
        else:
            charge_id = rng.choice(open_charges)
            _, card, gift = model.paid[charge_id]
            amount = rng.choice([rng.randint(0, card), card + 100 * rng.randint(0, gift // 100)])
            refunded.add(charge_id)
            events.append(f"{now},REFUND,{charge_id},{amount}")
            expected.append(model.refund(charge_id, amount))
    return events, rates, expected


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(18)
        for _ in range(1500):
            events, rates, expected = random_case(rng, many_refunds=False)
            self.assertEqual(process_events(events, rates), expected, (events, rates))

    def test_variant_against_brute_force(self):
        rng = random.Random(1800)
        for _ in range(1500):
            events, rates, expected = random_case(rng, many_refunds=True)
            self.assertEqual(process_partial_refund_events(events, rates), expected, (events, rates))

    def test_many_cards_and_many_charges(self):
        n = 20000
        events = [f"0,ADD_GIFTCARD,c,g{i:05d},2,{n + i + 1}" for i in range(n)]
        events += [f"{i},CHARGE,x{i},c,1,10000" for i in range(n)]
        out = process_events(events, [])
        self.assertEqual(out[n:], [f"0,g{i // 2:05d}:1" for i in range(n)])


if __name__ == "__main__":
    unittest.main()
