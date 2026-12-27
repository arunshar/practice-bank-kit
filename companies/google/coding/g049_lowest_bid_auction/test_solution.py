"""Tests for g049. Run with: practicebank test g049 --target solution"""

import random
import unittest

from solution import AuctionHouse, BoundedLowestBidAuction, LowestBidAuction


def brute_lowest(bids):
    """bids: list of (seq, amount, bidder). Lowest amount, earliest seq wins."""
    if not bids:
        return None
    seq, amount, bidder = min(bids, key=lambda b: (b[1], b[0]))
    return amount, bidder


class TestLowestBidAuction(unittest.TestCase):
    def test_empty(self):
        a = LowestBidAuction()
        self.assertIsNone(a.lowest_bid())
        self.assertEqual(len(a), 0)

    def test_single(self):
        a = LowestBidAuction()
        a.place_bid("alice", 50)
        self.assertEqual(a.lowest_bid(), (50, "alice"))

    def test_sequence_example(self):
        # Walk-through example from question.md.
        a = LowestBidAuction()
        a.place_bid("alice", 50)
        self.assertEqual(a.lowest_bid(), (50, "alice"))
        a.place_bid("bob", 30)
        self.assertEqual(a.lowest_bid(), (30, "bob"))
        a.place_bid("carol", 40)
        self.assertEqual(a.lowest_bid(), (30, "bob"))
        a.place_bid("dave", 30)
        self.assertEqual(a.lowest_bid(), (30, "bob"))

    def test_ties_go_to_earliest(self):
        a = LowestBidAuction()
        for name in ["x", "y", "z"]:
            a.place_bid(name, 7)
        self.assertEqual(a.lowest_bid(), (7, "x"))

    def test_withdraw(self):
        a = LowestBidAuction()
        a.place_bid("alice", 50)
        bob = a.place_bid("bob", 30)
        a.place_bid("carol", 40)
        self.assertTrue(a.withdraw_bid(bob))
        self.assertEqual(a.lowest_bid(), (40, "carol"))
        self.assertFalse(a.withdraw_bid(bob))
        self.assertFalse(a.withdraw_bid(999))
        self.assertEqual(len(a), 2)

    def test_large_and_negative_values(self):
        a = LowestBidAuction()
        a.place_bid("big", 10**18)
        a.place_bid("neg", -5)
        self.assertEqual(a.lowest_bid(), (-5, "neg"))


class TestBounded(unittest.TestCase):
    def test_example(self):
        # Bids in [1, 100], from question.md.
        a = BoundedLowestBidAuction(1, 100)
        self.assertIsNone(a.lowest_bid())
        a.place_bid("alice", 50)
        a.place_bid("bob", 30)
        a.place_bid("carol", 40)
        self.assertEqual(a.lowest_bid(), (30, "bob"))
        self.assertTrue(a.withdraw_bid("bob", 30))
        self.assertEqual(a.lowest_bid(), (40, "carol"))

    def test_out_of_range(self):
        a = BoundedLowestBidAuction(1, 10)
        with self.assertRaises(ValueError):
            a.place_bid("x", 0)
        with self.assertRaises(ValueError):
            a.place_bid("x", 11)
        with self.assertRaises(ValueError):
            BoundedLowestBidAuction(5, 1)
        self.assertFalse(a.withdraw_bid("x", 99))

    def test_edges_and_ties(self):
        a = BoundedLowestBidAuction(1, 10)
        a.place_bid("hi", 10)
        a.place_bid("lo1", 1)
        a.place_bid("lo2", 1)
        self.assertEqual(a.lowest_bid(), (1, "lo1"))
        self.assertTrue(a.withdraw_bid("lo1", 1))
        self.assertEqual(a.lowest_bid(), (1, "lo2"))
        self.assertFalse(a.withdraw_bid("ghost", 1))
        a.withdraw_bid("lo2", 1)
        self.assertEqual(a.lowest_bid(), (10, "hi"))
        a.withdraw_bid("hi", 10)
        self.assertIsNone(a.lowest_bid())
        self.assertEqual(len(a), 0)


class TestAuctionHouse(unittest.TestCase):
    def test_example(self):
        # Two auctions, then remove the one holding the global minimum.
        h = AuctionHouse()
        h.place_bid("A", "alice", 50)
        h.place_bid("A", "bob", 30)
        h.place_bid("B", "carol", 20)
        h.place_bid("B", "dave", 60)
        self.assertEqual(h.lowest_bid("A"), (30, "bob"))
        self.assertEqual(h.lowest_bid("B"), (20, "carol"))
        self.assertEqual(h.global_lowest(), (20, "B", "carol"))
        self.assertTrue(h.remove_auction("B"))
        self.assertIsNone(h.lowest_bid("B"))
        self.assertEqual(h.global_lowest(), (30, "A", "bob"))
        self.assertFalse(h.remove_auction("B"))
        with self.assertRaises(KeyError):
            h.place_bid("B", "eve", 1)

    def test_empty_and_create(self):
        h = AuctionHouse()
        self.assertIsNone(h.global_lowest())
        h.create_auction("A")
        self.assertIsNone(h.lowest_bid("A"))
        with self.assertRaises(ValueError):
            h.create_auction("A")
        self.assertEqual(h.active_auctions(), ["A"])
        h.remove_auction("A")
        self.assertIsNone(h.global_lowest())


class TestRandomized(unittest.TestCase):
    def test_single_auction_vs_brute(self):
        rng = random.Random(49)
        for _ in range(200):
            heap_a = LowestBidAuction()
            bucket_a = BoundedLowestBidAuction(1, 20)
            live = []  # (seq, amount, bidder, heap_id)
            for step in range(rng.randint(0, 40)):
                if live and rng.random() < 0.3:
                    i = rng.randrange(len(live))
                    seq, amount, bidder, bid_id = live.pop(i)
                    self.assertTrue(heap_a.withdraw_bid(bid_id))
                    self.assertTrue(bucket_a.withdraw_bid(bidder, amount))
                else:
                    amount = rng.randint(1, 20)
                    bidder = f"b{step}"
                    bid_id = heap_a.place_bid(bidder, amount)
                    bucket_a.place_bid(bidder, amount)
                    live.append((step, amount, bidder, bid_id))
                expect = brute_lowest([(s, a, b) for s, a, b, _ in live])
                self.assertEqual(heap_a.lowest_bid(), expect)
                self.assertEqual(bucket_a.lowest_bid(), expect)

    def test_auction_house_vs_brute(self):
        rng = random.Random(4949)
        for _ in range(150):
            h = AuctionHouse()
            bids = {}  # auction -> list of (seq, amount, bidder)
            removed = set()
            for step in range(rng.randint(0, 50)):
                ids = [x for x in range(5) if x not in removed]
                if ids and rng.random() < 0.1:
                    aid = rng.choice(ids)
                    self.assertEqual(h.remove_auction(aid), aid in bids)
                    bids.pop(aid, None)
                    removed.add(aid)
                elif ids:
                    aid = rng.choice(ids)
                    amount = rng.randint(-100, 100)
                    h.place_bid(aid, f"b{step}", amount)
                    bids.setdefault(aid, []).append((step, amount, f"b{step}"))
                all_bids = [(s, a, b, aid) for aid, lst in bids.items() for s, a, b in lst]
                if all_bids:
                    s, a, b, aid = min(all_bids, key=lambda t: (t[1], t[0]))
                    self.assertEqual(h.global_lowest(), (a, aid, b))
                else:
                    self.assertIsNone(h.global_lowest())
                for aid, lst in bids.items():
                    self.assertEqual(h.lowest_bid(aid), brute_lowest(lst))


class TestAdversarial(unittest.TestCase):
    def test_bounded_same_bidder_twice_same_amount(self):
        a = BoundedLowestBidAuction(1, 5)
        a.place_bid("x", 3)
        a.place_bid("y", 3)
        a.place_bid("x", 3)
        self.assertTrue(a.withdraw_bid("x", 3))
        self.assertEqual(a.lowest_bid(), (3, "y"))
        self.assertTrue(a.withdraw_bid("y", 3))
        self.assertEqual(a.lowest_bid(), (3, "x"))
        self.assertEqual(len(a), 1)

    def test_bounded_withdraw_non_minimum_keeps_pointer(self):
        a = BoundedLowestBidAuction(-3, 3)
        a.place_bid("lo", -3)
        a.place_bid("hi", 3)
        self.assertTrue(a.withdraw_bid("hi", 3))
        self.assertEqual(a.lowest_bid(), (-3, "lo"))
        self.assertTrue(a.withdraw_bid("lo", -3))
        self.assertIsNone(a.lowest_bid())
        a.place_bid("again", 0)
        self.assertEqual(a.lowest_bid(), (0, "again"))

    def test_bounded_single_value_range(self):
        a = BoundedLowestBidAuction(7, 7)
        a.place_bid("p", 7)
        self.assertEqual(a.lowest_bid(), (7, "p"))
        with self.assertRaises(ValueError):
            a.place_bid("q", 6)

    def test_heap_withdraw_buried_bid_then_surface(self):
        a = LowestBidAuction()
        x = a.place_bid("x", 1)
        y = a.place_bid("y", 2)
        a.place_bid("z", 3)
        self.assertTrue(a.withdraw_bid(y))
        self.assertEqual(a.lowest_bid(), (1, "x"))
        self.assertTrue(a.withdraw_bid(x))
        self.assertEqual(a.lowest_bid(), (3, "z"))
        self.assertFalse(a.withdraw_bid(y))

    def test_remove_auction_with_buried_entries(self):
        h = AuctionHouse()
        h.place_bid("A", "a1", 1)
        h.place_bid("B", "b1", 5)
        h.place_bid("B", "b2", 0)
        h.place_bid("A", "a2", 2)
        self.assertEqual(h.global_lowest(), (0, "B", "b2"))
        h.remove_auction("A")
        self.assertEqual(h.global_lowest(), (0, "B", "b2"))
        h.remove_auction("B")
        self.assertIsNone(h.global_lowest())
        with self.assertRaises(ValueError):
            h.create_auction("A")

    def test_large_input(self):
        a = LowestBidAuction()
        ids = [a.place_bid(f"b{i}", 100000 - i) for i in range(100000)]
        for bid_id in ids[::-1][:99999]:
            a.withdraw_bid(bid_id)
        self.assertEqual(a.lowest_bid(), (100000, "b0"))


if __name__ == "__main__":
    unittest.main()
