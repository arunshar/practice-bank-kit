import random
import unittest

from solution import effective_day, process_ledger, settlement_day

MILLION = 1_000_000


def brute_effective(day, hour, method):
    """Walk hour by hour until the request falls in an open business hour."""
    if method == "STABLECOIN":
        return day
    cutoff = {"WIRE": 17, "ACH": 20}[method]
    names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    while names[day % 7] in ("Sat", "Sun") or hour >= cutoff:
        hour += 1
        if hour == 24:
            day, hour = day + 1, 0
    return day


def brute_settlement(day, hour, method):
    submitted = brute_effective(day, hour, method)
    if method != "ACH":
        return submitted
    return brute_effective(submitted + 1, 0, "ACH")


def brute_ledger(commands, enforce_limits):
    """Keep every accepted request and add up the whole list each time."""
    start, accepted, out = {}, [], []
    for command in commands:
        parts = command.split(" ")
        if parts[0] == "INIT":
            if parts[1] not in start:
                start[parts[1]] = int(parts[-1])
            continue
        clock = [int(x) for x in parts[1].split(",")]
        day, hour = clock[0], clock[1] if len(clock) == 2 else 0
        name = parts[2]
        if parts[0] == "BALANCE":
            if name not in start:
                out.append("FAILURE")
                continue
            total = start[name]
            for who, _, _, settles, amount in accepted:
                if who == name and settles <= day:
                    total += amount
            out.append(str(total))
            continue
        if name not in start:
            continue
        method, amount = parts[3], int(parts[4])
        eff = brute_effective(day, hour, method)
        if method == "ACH" and enforce_limits:
            same = [(e, a) for who, m, e, _, a in accepted if who == name and m == "ACH"]
            in_day = sum(a for e, a in same if e == eff)
            monday = eff - (eff - 1) % 7
            in_week = sum(a for e, a in same if monday <= e < monday + 7)
            if in_day + amount > 5 * MILLION or in_week + amount > 10 * MILLION:
                continue
        accepted.append((name, method, eff, brute_settlement(day, hour, method), amount))
    return ",".join(out)


def random_commands(rng, with_hours):
    names = ["a", "b", "ghost"]
    commands = [f"INIT {rng.choice(names[:2])} {rng.randrange(5)}" for _ in range(rng.randrange(4))]
    clock = 24 * rng.randrange(1, 8)
    for _ in range(rng.randrange(1, 40)):
        clock += rng.choice([1, 1, 2, 3, 7, 24]) if with_hours else rng.choice([0, 0, 24, 48])
        day, hour = divmod(clock, 24)
        stamp = f"{day},{hour}" if with_hours else str(day)
        name = rng.choice(names[:2] * 4 + names[2:])
        if rng.random() < 0.35:
            commands.append(f"BALANCE {stamp} {name}")
        else:
            method = rng.choice(["WIRE", "ACH", "ACH", "STABLECOIN"])
            amount = rng.choice([1, 7, MILLION, 2 * MILLION, 3 * MILLION, 5 * MILLION, 5 * MILLION + 1])
            commands.append(f"FUND {stamp} {name} {method} {amount}")
    commands.append(f"BALANCE {clock // 24 + 7} a")
    return commands


class SourceExamples(unittest.TestCase):
    def test_part_1(self):
        commands = ["INIT acct_1 10000", "FUND 1 acct_1 WIRE 5000", "FUND 1 acct_1 ACH 3000",
                    "BALANCE 1 acct_1", "BALANCE 2 acct_1"]
        self.assertEqual(process_ledger(commands), "15000,18000")

    def test_part_2(self):
        commands = ["INIT acct_1 0", "FUND 5 acct_1 WIRE 5000", "BALANCE 5 acct_1",
                    "FUND 6 acct_1 STABLECOIN 1000", "BALANCE 6 acct_1", "FUND 6 acct_1 ACH 2000",
                    "BALANCE 8 acct_1", "BALANCE 9 acct_1"]
        self.assertEqual(process_ledger(commands), "5000,6000,6000,8000")

    def test_part_3(self):
        commands = ["INIT acct_1 0", "FUND 1,16 acct_1 WIRE 5000", "FUND 1,17 acct_1 WIRE 3000",
                    "BALANCE 1,18 acct_1", "BALANCE 2,0 acct_1"]
        self.assertEqual(process_ledger(commands), "5000,8000")

    def test_part_4(self):
        commands = ["INIT acct_1 0", "FUND 1,10 acct_1 ACH 5000000", "FUND 1,11 acct_1 ACH 1000",
                    "FUND 1,21 acct_1 ACH 4000000", "BALANCE 2,0 acct_1", "BALANCE 3,0 acct_1",
                    "FUND 3,10 acct_1 ACH 2000000", "BALANCE 4,0 acct_1"]
        self.assertEqual(process_ledger(commands), "5000000,9000000,9000000")
        self.assertEqual(process_ledger(commands, enforce_limits=False), "5001000,9001000,11001000")


class OwnExamples(unittest.TestCase):
    def test_friday_cutoffs(self):
        commands = ["INIT x 0", "FUND 5,16 x WIRE 1", "FUND 5,17 x WIRE 10", "FUND 5,19 x ACH 100",
                    "FUND 5,20 x ACH 1000", "BALANCE 5,23 x", "BALANCE 7,23 x", "BALANCE 8,0 x",
                    "BALANCE 9,0 x"]
        self.assertEqual(process_ledger(commands), "1,1,111,1111")

    def test_week_uses_the_effective_day(self):
        # Week 1 is full on Wednesday. Friday at 20:00 already counts for week 2.
        commands = ["INIT x 0", "FUND 1,9 x ACH 5000000", "FUND 2,9 x ACH 5000000",
                    "FUND 5,19 x ACH 1", "FUND 5,20 x ACH 5000000", "FUND 6,0 x ACH 1",
                    "FUND 9,9 x ACH 5000000", "FUND 10,9 x ACH 1", "BALANCE 20,0 x"]
        self.assertEqual(process_ledger(commands), "20000000")

    def test_unknown_account(self):
        commands = ["INIT x 5", "FUND 1 ghost WIRE 10", "BALANCE 1 ghost", "BALANCE 1 x"]
        self.assertEqual(process_ledger(commands), "FAILURE,5")


class Days(unittest.TestCase):
    def test_table(self):
        # (day, hour, method, effective, settles)
        rows = [
            (1, 16, "WIRE", 1, 1), (1, 17, "WIRE", 2, 2), (1, 19, "ACH", 1, 2), (1, 20, "ACH", 2, 3),
            (4, 20, "ACH", 5, 8), (5, 16, "WIRE", 5, 5), (5, 17, "WIRE", 8, 8), (5, 19, "ACH", 5, 8),
            (5, 20, "ACH", 8, 9), (6, 0, "WIRE", 8, 8), (6, 23, "ACH", 8, 9), (7, 0, "ACH", 8, 9),
            (7, 23, "WIRE", 8, 8), (5, 23, "STABLECOIN", 5, 5), (6, 12, "STABLECOIN", 6, 6),
            (7, 23, "STABLECOIN", 7, 7), (12, 20, "ACH", 15, 16),
        ]
        for day, hour, method, effective, settles in rows:
            with self.subTest(day=day, hour=hour, method=method):
                self.assertEqual(effective_day(day, hour, method), effective)
                self.assertEqual(settlement_day(day, hour, method), settles)

    def test_every_hour_of_three_weeks(self):
        for method in ("WIRE", "ACH", "STABLECOIN"):
            for day in range(1, 22):
                for hour in range(24):
                    self.assertEqual(effective_day(day, hour, method), brute_effective(day, hour, method))
                    self.assertEqual(settlement_day(day, hour, method), brute_settlement(day, hour, method))

    def test_bad_arguments(self):
        for function in (effective_day, settlement_day):
            for args in [(0, 0, "ACH"), (-1, 0, "WIRE"), (1, 24, "ACH"), (1, -1, "STABLECOIN"), (1, 0, "CARD")]:
                with self.subTest(args=args), self.assertRaises(ValueError):
                    function(*args)


class Edges(unittest.TestCase):
    def test_no_queries(self):
        self.assertEqual(process_ledger([]), "")
        self.assertEqual(process_ledger(["INIT x 1", "FUND 1 x WIRE 1"]), "")

    def test_query_sees_only_earlier_commands(self):
        commands = ["INIT x 0", "BALANCE 1 x", "FUND 1 x WIRE 5", "BALANCE 1 x"]
        self.assertEqual(process_ledger(commands), "0,5")

    def test_only_first_init_counts(self):
        self.assertEqual(process_ledger(["INIT x 5", "INIT x 9", "BALANCE 1 x"]), "5")

    def test_init_with_currency(self):
        self.assertEqual(process_ledger(["INIT acct_1 USD 100", "BALANCE 1 acct_1"]), "100")

    def test_exact_daily_limit(self):
        commands = ["INIT x 0", "FUND 1,1 x ACH 4999999", "FUND 1,2 x ACH 2", "FUND 1,3 x ACH 1",
                    "FUND 1,4 x ACH 1", "BALANCE 2,0 x"]
        self.assertEqual(process_ledger(commands), "5000000")

    def test_one_request_over_the_daily_limit(self):
        commands = ["INIT x 0", "FUND 1 x ACH 5000001", "FUND 1 x ACH 5000000", "BALANCE 2 x"]
        self.assertEqual(process_ledger(commands), "5000000")

    def test_weekly_rejection_uses_no_daily_quota(self):
        # On Wednesday 1 unit is left in the week. 2 is rejected and 1 is accepted.
        commands = ["INIT x 0", "FUND 1,0 x ACH 5000000", "FUND 2,0 x ACH 4999999",
                    "FUND 3,0 x ACH 2", "FUND 3,1 x ACH 1", "FUND 4,0 x ACH 1",
                    "FUND 8,0 x ACH 5000000", "BALANCE 9,0 x"]
        self.assertEqual(process_ledger(commands), "15000000")

    def test_daily_rejection_uses_no_weekly_quota(self):
        commands = ["INIT x 0", "FUND 1,0 x ACH 5000000", "FUND 1,1 x ACH 5000000",
                    "FUND 2,0 x ACH 5000000", "BALANCE 3,0 x"]
        self.assertEqual(process_ledger(commands), "10000000")

    def test_limits_are_per_account_and_only_for_ach(self):
        commands = ["INIT x 0", "INIT y 0", "FUND 1,0 x ACH 5000000", "FUND 1,1 y ACH 5000000",
                    "FUND 1,2 x WIRE 9000000", "FUND 1,3 x STABLECOIN 90000000", "FUND 1,4 y ACH 1",
                    "BALANCE 2,0 x", "BALANCE 2,1 y"]
        self.assertEqual(process_ledger(commands), "104000000,5000000")

    def test_weekend_and_monday_share_one_daily_limit(self):
        commands = ["INIT x 0", "FUND 5,20 x ACH 2000000", "FUND 6,1 x ACH 2000000",
                    "FUND 8,1 x ACH 1000001", "FUND 8,2 x ACH 1000000", "BALANCE 9,0 x"]
        self.assertEqual(process_ledger(commands), "5000000")

    def test_rejected_weekend_request_leaves_monday_free(self):
        commands = ["INIT x 0", "FUND 5,20 x ACH 5000001", "FUND 7,23 x ACH 5000000",
                    "FUND 8,19 x ACH 1", "FUND 8,20 x ACH 5000000", "BALANCE 9,0 x", "BALANCE 10,0 x"]
        self.assertEqual(process_ledger(commands), "5000000,10000000")

    def test_faster_methods_overtake_a_waiting_ach(self):
        # The ACH of Friday settles on day 8, after the later STABLECOIN and with the WIRE.
        commands = ["INIT x 0", "FUND 5,1 x ACH 1", "FUND 5,18 x WIRE 10", "FUND 6,3 x STABLECOIN 100",
                    "BALANCE 6,4 x", "BALANCE 7,23 x", "BALANCE 8,0 x"]
        self.assertEqual(process_ledger(commands), "100,100,111")

    def test_extra_whitespace(self):
        self.assertEqual(process_ledger(["INIT  x 5\n", " BALANCE 1,0  x \n"]), "5")

    def test_mixed_timestamp_shapes(self):
        commands = ["INIT x 0", "FUND 1,16 x WIRE 5", "BALANCE 2 x", "FUND 2,17 x WIRE 1",
                    "BALANCE 2,18 x", "BALANCE 3 x"]
        self.assertEqual(process_ledger(commands), "5,5,6")

    def test_equal_timestamps_keep_input_order(self):
        commands = ["INIT x 0", "BALANCE 1,5 x", "FUND 1,5 x WIRE 2", "BALANCE 1,5 x"]
        self.assertEqual(process_ledger(commands), "0,2")

    def test_amount_near_64_bit_maximum(self):
        commands = ["INIT x 9223372036854775806", "FUND 1 x WIRE 1", "BALANCE 1 x"]
        self.assertEqual(process_ledger(commands), "9223372036854775807")

    def test_malformed(self):
        bad = [
            "", "NOPE", "INIT x", "INIT x -1", "INIT x usd 5", "INIT x USDT 5", "INIT x 1 2 3",
            "FUND 0 x ACH 1", "FUND -1 x ACH 1", "FUND 1,24 x ACH 1", "FUND 1, x ACH 1",
            "FUND 1,2,3 x ACH 1", "FUND ,3 x ACH 1", "FUND 1 x ACH 0", "FUND 1 x ACH -5",
            "FUND 1 x CARD 5", "FUND 1 x ach 5", "FUND 1 x ACH", "FUND 1 x ACH \u0665",
            "FUND \u0661 x ACH 5", "FUND 1 ghost CARD 5", "BALANCE 1", "BALANCE x", "BALANCE 1.5 x",
            "BALANCE 0 x", "BALANCE 1 x y",
        ]
        for command in bad:
            with self.subTest(command=command), self.assertRaises(ValueError):
                process_ledger(["INIT x 0", command])

    def test_order_errors(self):
        for later in ["BALANCE 1 x", "BALANCE 2,3 x", "FUND 2 x WIRE 1", "INIT y 0", "INIT x 0"]:
            with self.subTest(later=later), self.assertRaises(ValueError):
                process_ledger(["INIT x 0", "BALANCE 2,4 x", later])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(25)
        for trial in range(3000):
            commands = random_commands(rng, with_hours=trial % 2 == 0)
            for limits in (True, False):
                self.assertEqual(process_ledger(commands, enforce_limits=limits),
                                 brute_ledger(commands, limits), commands)


if __name__ == "__main__":
    unittest.main()
