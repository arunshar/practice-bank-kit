import random
import unittest

from solution import TIE_EARLIEST, TIE_NAME, AdAuction


class BruteAuction:
    """Keeps a flat list of active bids and recomputes every answer from it."""

    def __init__(self, by_name):
        self.by_name = by_name
        self.bids = []  # [advertiser, slot, amount], oldest first
        self.results = {}  # closed slot -> winner or None
        self.budgets = {}

    def _best(self, slot):
        best = None
        for advertiser, bid_slot, amount in self.bids:
            if bid_slot != slot:
                continue
            if best is None or amount > best[1]:
                best = (advertiser, amount)
            elif amount == best[1] and self.by_name and advertiser < best[0]:
                best = (advertiser, amount)
        return best

    def _used(self, advertiser):
        used = sum(b[2] for b in self.bids if b[0] == advertiser)
        for winner in self.results.values():
            if winner and winner[0] == advertiser:
                used += winner[1]
        return used

    def submit_bid(self, advertiser, slot, amount):
        if slot in self.results:
            return False
        before = self.bids
        self.bids = [b for b in before if (b[0], b[1]) != (advertiser, slot)]
        self.bids.append([advertiser, slot, amount])
        if advertiser in self.budgets and self._used(advertiser) > self.budgets[advertiser]:
            self.bids = before
            return False
        return True

    def cancel_bid(self, advertiser, slot):
        kept = [b for b in self.bids if (b[0], b[1]) != (advertiser, slot)]
        removed = len(kept) < len(self.bids)
        self.bids = kept
        return removed

    def get_winning_bid(self, slot):
        return self.results[slot] if slot in self.results else self._best(slot)

    def top_advertisers(self, n, settled_only=False):
        winners = list(self.results.values())
        if not settled_only:
            winners += [self._best(s) for s in {b[1] for b in self.bids}]
        totals = {}
        for winner in winners:
            if winner:
                totals[winner[0]] = totals.get(winner[0], 0) + winner[1]
        return sorted(totals.items(), key=lambda p: (-p[1], p[0]))[:n]

    def close_slot(self, slot):
        if slot in self.results:
            return None
        self.results[slot] = self._best(slot)
        self.bids = [b for b in self.bids if b[1] != slot]
        return self.results[slot]

    def set_budget(self, advertiser, budget):
        if budget < self._used(advertiser):
            return False
        self.budgets[advertiser] = budget
        return True

    def get_budget_remaining(self, advertiser):
        if advertiser not in self.budgets:
            return None
        return self.budgets[advertiser] - self._used(advertiser)


class ScriptCase(unittest.TestCase):
    def run_script(self, auction, script):
        for step, (method, args, expected) in enumerate(script, 1):
            with self.subTest(step=step, call=method, args=args):
                self.assertEqual(getattr(auction, method)(*args), expected)


class ExampleTests(ScriptCase):
    def test_example_1_bids_and_ranking(self):
        self.run_script(AdAuction(), [
            ("submit_bid", ("ana", "s1", 50), True),
            ("submit_bid", ("bo", "s1", 70), True),
            ("get_winning_bid", ("s1",), ("bo", 70)),
            ("submit_bid", ("ana", "s2", 40), True),
            ("submit_bid", ("ana", "s1", 90), True),
            ("get_winning_bid", ("s1",), ("ana", 90)),
            ("top_advertisers", (5,), [("ana", 130)]),
            ("cancel_bid", ("ana", "s1"), True),
            ("get_winning_bid", ("s1",), ("bo", 70)),
            ("cancel_bid", ("ana", "s1"), False),
            ("top_advertisers", (5,), [("bo", 70), ("ana", 40)]),
            ("top_advertisers", (1,), [("bo", 70)]),
            ("get_winning_bid", ("s9",), None),
        ])

    def test_example_2_closing(self):
        auction = AdAuction()
        self.run_script(auction, [
            ("submit_bid", ("ana", "s1", 30), True),
            ("submit_bid", ("bo", "s1", 20), True),
            ("submit_bid", ("bo", "s2", 50), True),
            ("close_slot", ("s1",), ("ana", 30)),
            ("submit_bid", ("cy", "s1", 99), False),
            ("cancel_bid", ("ana", "s1"), False),
            ("get_winning_bid", ("s1",), ("ana", 30)),
            ("close_slot", ("s1",), None),
            ("top_advertisers", (5,), [("bo", 50), ("ana", 30)]),
        ])
        self.assertEqual(auction.top_advertisers(5, settled_only=True), [("ana", 30)])
        self.run_script(auction, [
            ("close_slot", ("s3",), None),
            ("submit_bid", ("ana", "s3", 5), False),
        ])

    def test_example_3_budgets(self):
        self.run_script(AdAuction(), [
            ("set_budget", ("ana", 100), True),
            ("submit_bid", ("ana", "s1", 60), True),
            ("get_budget_remaining", ("ana",), 40),
            ("submit_bid", ("ana", "s2", 50), False),
            ("submit_bid", ("ana", "s2", 40), True),
            ("get_budget_remaining", ("ana",), 0),
            ("submit_bid", ("ana", "s1", 70), False),
            ("get_winning_bid", ("s1",), ("ana", 60)),
            ("submit_bid", ("ana", "s1", 50), True),
            ("get_budget_remaining", ("ana",), 10),
            ("submit_bid", ("bo", "s1", 55), True),
            ("close_slot", ("s1",), ("bo", 55)),
            ("get_budget_remaining", ("ana",), 60),
            ("close_slot", ("s2",), ("ana", 40)),
            ("get_budget_remaining", ("ana",), 60),
            ("set_budget", ("ana", 39), False),
            ("set_budget", ("ana", 40), True),
            ("get_budget_remaining", ("ana",), 0),
            ("get_budget_remaining", ("bo",), None),
        ])

    def test_example_4_tied_bids(self):
        self.run_script(AdAuction(), [
            ("submit_bid", ("bo", "s1", 10), True),
            ("submit_bid", ("ana", "s1", 10), True),
            ("get_winning_bid", ("s1",), ("bo", 10)),
            ("submit_bid", ("bo", "s1", 10), True),
            ("get_winning_bid", ("s1",), ("ana", 10)),
        ])


class EdgeTests(ScriptCase):
    def test_empty_auction(self):
        self.run_script(AdAuction(), [
            ("top_advertisers", (3,), []),
            ("cancel_bid", ("ana", "s1"), False),
            ("get_winning_bid", ("s1",), None),
            ("get_budget_remaining", ("ana",), None),
        ])

    def test_tie_by_name(self):
        self.run_script(AdAuction(tie_break=TIE_NAME), [
            ("submit_bid", ("bo", "s1", 10), True),
            ("submit_bid", ("cy", "s1", 10), True),
            ("get_winning_bid", ("s1",), ("bo", 10)),
            ("submit_bid", ("ana", "s1", 10), True),
            ("get_winning_bid", ("s1",), ("ana", 10)),
            ("submit_bid", ("cy", "s1", 11), True),
            ("close_slot", ("s1",), ("cy", 11)),
        ])

    def test_leader_can_lower_its_own_bid(self):
        self.run_script(AdAuction(), [
            ("submit_bid", ("ana", "s1", 90), True),
            ("submit_bid", ("bo", "s1", 50), True),
            ("submit_bid", ("ana", "s1", 60), True),
            ("top_advertisers", (5,), [("ana", 60)]),
            ("submit_bid", ("ana", "s1", 40), True),
            ("get_winning_bid", ("s1",), ("bo", 50)),
            ("top_advertisers", (5,), [("bo", 50)]),
        ])

    def test_cancelled_bid_does_not_return_after_same_amount(self):
        # The second bid of 10 is newer than bo's bid, so bo wins the tie.
        self.run_script(AdAuction(), [
            ("submit_bid", ("ana", "s1", 10), True),
            ("submit_bid", ("bo", "s1", 10), True),
            ("submit_bid", ("cy", "s1", 20), True),
            ("cancel_bid", ("ana", "s1"), True),
            ("submit_bid", ("ana", "s1", 10), True),
            ("cancel_bid", ("cy", "s1"), True),
            ("get_winning_bid", ("s1",), ("bo", 10)),
        ])

    def test_refused_replacement_keeps_place_in_tie(self):
        self.run_script(AdAuction(), [
            ("set_budget", ("ana", 10), True),
            ("submit_bid", ("ana", "s1", 10), True),
            ("submit_bid", ("bo", "s1", 10), True),
            ("submit_bid", ("ana", "s1", 11), False),
            ("get_winning_bid", ("s1",), ("ana", 10)),
            ("get_budget_remaining", ("ana",), 0),
        ])

    def test_ranking_ties_and_sizes(self):
        self.run_script(AdAuction(), [
            ("submit_bid", ("cy", "s1", 7), True),
            ("submit_bid", ("ana", "s2", 7), True),
            ("submit_bid", ("bo", "s3", 8), True),
            ("top_advertisers", (0,), []),
            ("top_advertisers", (2,), [("bo", 8), ("ana", 7)]),
            ("top_advertisers", (9,), [("bo", 8), ("ana", 7), ("cy", 7)]),
        ])

    def test_ranking_adds_open_and_closed_slots(self):
        auction = AdAuction()
        auction.submit_bid("ana", "s1", 5)
        auction.submit_bid("ana", "s2", 6)
        auction.close_slot("s1")
        self.assertEqual(auction.top_advertisers(1), [("ana", 11)])
        self.assertEqual(auction.top_advertisers(1, settled_only=True), [("ana", 5)])

    def test_budget_counts_earlier_bids_and_cancel_gives_back(self):
        self.run_script(AdAuction(), [
            ("submit_bid", ("ana", "s1", 30), True),
            ("set_budget", ("ana", 29), False),
            ("get_budget_remaining", ("ana",), None),
            ("set_budget", ("ana", 30), True),
            ("submit_bid", ("ana", "s2", 1), False),
            ("get_winning_bid", ("s2",), None),
            ("cancel_bid", ("ana", "s1"), True),
            ("get_budget_remaining", ("ana",), 30),
            ("set_budget", ("ana", 0), True),
            ("submit_bid", ("ana", "s1", 1), False),
        ])

    def test_second_close_does_not_charge_twice(self):
        self.run_script(AdAuction(), [
            ("set_budget", ("ana", 10), True),
            ("submit_bid", ("ana", "s1", 4), True),
            ("close_slot", ("s1",), ("ana", 4)),
            ("close_slot", ("s1",), None),
            ("get_budget_remaining", ("ana",), 6),
            ("top_advertisers", (5,), [("ana", 4)]),
        ])

    def test_many_bidders_leave_in_order(self):
        amounts = list(range(1, 5001))
        random.Random(56).shuffle(amounts)
        auction = AdAuction()
        for amount in amounts:
            auction.submit_bid(f"a{amount}", "s", amount)
        for amount in range(5000, 0, -1):
            self.assertEqual(auction.get_winning_bid("s"), (f"a{amount}", amount))
            self.assertTrue(auction.cancel_bid(f"a{amount}", "s"))
        self.assertIsNone(auction.get_winning_bid("s"))

    def test_name_tie_break_ignores_outdated_equal_bids(self):
        self.run_script(AdAuction(tie_break=TIE_NAME), [
            ("submit_bid", ("ana", "s1", 10), True),
            ("submit_bid", ("ana", "s1", 3), True),
            ("submit_bid", ("bo", "s1", 10), True),
            ("get_winning_bid", ("s1",), ("bo", 10)),
            ("submit_bid", ("ana", "s1", 10), True),
            ("get_winning_bid", ("s1",), ("ana", 10)),
            ("cancel_bid", ("ana", "s1"), True),
            ("get_winning_bid", ("s1",), ("bo", 10)),
        ])

    def test_close_releases_only_the_holds_of_that_slot(self):
        self.run_script(AdAuction(), [
            ("set_budget", ("ana", 20), True),
            ("submit_bid", ("ana", "s1", 5), True),
            ("submit_bid", ("ana", "s2", 6), True),
            ("submit_bid", ("bo", "s1", 9), True),
            ("cancel_bid", ("bo", "s1"), True),
            ("submit_bid", ("bo", "s1", 4), True),
            ("close_slot", ("s1",), ("ana", 5)),
            ("get_budget_remaining", ("ana",), 9),
            ("submit_bid", ("ana", "s2", 16), False),
            ("submit_bid", ("ana", "s2", 15), True),
            ("top_advertisers", (5,), [("ana", 20)]),
        ])

    def test_ids_are_compared_exactly(self):
        # The two ids differ only in the kind of digit.
        self.run_script(AdAuction(), [
            ("submit_bid", ("a1", "s1", 5), True),
            ("submit_bid", ("a\u0661", "s1", 5), True),
            ("cancel_bid", ("a1", "s1"), True),
            ("get_winning_bid", ("s1",), ("a\u0661", 5)),
        ])


class ValidationTests(unittest.TestCase):
    def assert_refused(self, call, *args):
        with self.subTest(args=args), self.assertRaises(ValueError):
            call(*args)

    def test_bad_numbers(self):
        auction = AdAuction()
        for bad in (0, -1, 1.5, True, "5", None):
            self.assert_refused(auction.submit_bid, "ana", "s1", bad)
        for bad in (-1, 1.5, True, None):
            self.assert_refused(auction.set_budget, "ana", bad)
            self.assert_refused(auction.top_advertisers, bad)
        self.assertIsNone(auction.get_winning_bid("s1"))

    def test_bad_ids(self):
        auction = AdAuction()
        for bad in ("", None, 7):
            self.assert_refused(auction.submit_bid, bad, "s1", 1)
            self.assert_refused(auction.submit_bid, "ana", bad, 1)
            self.assert_refused(auction.cancel_bid, bad, "s1")
            self.assert_refused(auction.cancel_bid, "ana", bad)
            self.assert_refused(auction.get_winning_bid, bad)
            self.assert_refused(auction.close_slot, bad)
            self.assert_refused(auction.set_budget, bad, 1)
            self.assert_refused(auction.get_budget_remaining, bad)

    def test_bad_input_is_refused_on_a_closed_slot_too(self):
        auction = AdAuction()
        auction.close_slot("s1")
        self.assert_refused(auction.submit_bid, "ana", "s1", 0)

    def test_bad_tie_break(self):
        self.assert_refused(AdAuction, "random")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(2056)
        names = ["ana", "bo", "cy", "di"]
        for game in range(300):
            by_name = game % 2 == 1
            fast = AdAuction(tie_break=TIE_NAME if by_name else TIE_EARLIEST)
            slow = BruteAuction(by_name)
            slots = [f"s{i}" for i in range(rng.randint(1, 6))]
            for step in range(60):
                who, slot = rng.choice(names), rng.choice(slots)
                roll = rng.random()
                if roll < 0.62:
                    call = ("submit_bid", (who, slot, rng.randint(1, 6)))
                elif roll < 0.80:
                    call = ("cancel_bid", (who, slot))
                elif roll < 0.95:
                    call = ("set_budget", (who, rng.randint(0, 20)))
                else:
                    call = ("close_slot", (slot,))
                method, args = call
                where = (game, step, call)
                self.assertEqual(getattr(fast, method)(*args), getattr(slow, method)(*args), where)
                for name in names:
                    self.assertEqual(fast.get_budget_remaining(name), slow.get_budget_remaining(name), where)
                for s in slots:
                    self.assertEqual(fast.get_winning_bid(s), slow.get_winning_bid(s), where)
                n = rng.randint(0, 5)
                for settled in (False, True):
                    self.assertEqual(fast.top_advertisers(n, settled_only=settled),
                                     slow.top_advertisers(n, settled_only=settled), where)


if __name__ == "__main__":
    unittest.main()
