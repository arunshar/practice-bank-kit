"""Replays random bids, withdrawals and auction removals against list models that scan every live bid in arrival order for the lowest amount."""
from __future__ import annotations

import random
import unittest
from collections import Counter

SEED = 20261211
RANDOM_STEPS_PER_CLASS = 500

NAMES = ["ann", "bo", "cy"]
HUGE = [10**18, -(10**18), 2**63, -(2**63) - 1, 0, -1, 1]
AUCTION_IDS = [0, 1, "A", "B"]


def scan_lowest(bids):
    """Return the earliest bid with the smallest amount, or None.

    Each bid is a tuple whose item 1 is the amount, and the list is in arrival
    order. The strict comparison keeps the earlier bid when two amounts tie.
    """
    best = None
    for bid in bids:
        if best is None or bid[1] < best[1]:
            best = bid
    return best


class ModelAuction:
    """One auction kept as a plain list of live bids in arrival order."""

    def __init__(self):
        self.live = []  # (placement index, amount, bidder)
        self.placed = 0

    def place_bid(self, bidder, amount):
        self.live.append((self.placed, amount, bidder))
        self.placed += 1

    def withdraw_bid(self, index):
        for i, bid in enumerate(self.live):
            if bid[0] == index:
                del self.live[i]
                return True
        return False

    def lowest_bid(self):
        best = scan_lowest(self.live)
        return None if best is None else (best[1], best[2])

    def __len__(self):
        return len(self.live)


class ModelBounded:
    """The bounded auction kept as a plain list of live bids in arrival order."""

    def __init__(self, lo, hi):
        if lo > hi:
            raise ValueError("lo must be at most hi")
        self.lo, self.hi = lo, hi
        self.live = []  # (arrival index, amount, bidder)
        self.arrivals = 0

    def place_bid(self, bidder, amount):
        if not self.lo <= amount <= self.hi:
            raise ValueError("amount out of range")
        self.live.append((self.arrivals, amount, bidder))
        self.arrivals += 1

    def withdraw_bid(self, bidder, amount):
        # The bank's own tests fix that the earliest matching bid is the one withdrawn.
        for i, bid in enumerate(self.live):
            if bid[1] == amount and bid[2] == bidder:
                del self.live[i]
                return True
        return False

    def lowest_bid(self):
        best = scan_lowest(self.live)
        return None if best is None else (best[1], best[2])

    def __len__(self):
        return len(self.live)


class ModelHouse:
    """Several auctions kept as one list of bids in global arrival order plus a status per id."""

    def __init__(self):
        self.status = {}  # auction id -> "active" or "removed"
        self.bids = []  # (auction id, amount, bidder) in arrival order across all auctions

    def create_auction(self, auction_id):
        if auction_id in self.status:
            raise ValueError("auction exists or was removed")
        self.status[auction_id] = "active"

    def place_bid(self, auction_id, bidder, amount):
        if self.status.get(auction_id) == "removed":
            raise KeyError(auction_id)
        self.status[auction_id] = "active"
        self.bids.append((auction_id, amount, bidder))

    def remove_auction(self, auction_id):
        if self.status.get(auction_id) != "active":
            return False
        self.status[auction_id] = "removed"
        self.bids = [bid for bid in self.bids if bid[0] != auction_id]
        return True

    def lowest_bid(self, auction_id):
        best = scan_lowest([bid for bid in self.bids if bid[0] == auction_id])
        return None if best is None else (best[1], best[2])

    def global_lowest(self):
        best = scan_lowest(self.bids)
        return None if best is None else (best[1], best[0], best[2])

    def active_auctions(self):
        return [aid for aid, state in self.status.items() if state == "active"]


def outcome(fn, *args):
    """Call fn and return ("ok", value) or ("raise", exception type)."""
    try:
        return ("ok", fn(*args))
    except Exception as exc:  # the class under test may raise anything
        return ("raise", type(exc))


def agrees(want, got, compare_value):
    if want[0] == "raise":
        return got[0] == "raise" and issubclass(got[1], want[1])
    if got[0] != "ok":
        return False
    return not compare_value or got[1] == want[1]


# Single auction scripts. ("place", bidder, amount) places a bid. ("withdraw", k)
# withdraws the id that the k-th place_bid returned, counting from 0.
# ("withdraw_unknown", start) withdraws the first int at or above start that
# place_bid never returned.
SINGLE_EDGES = [
    [],
    [("withdraw_unknown", 999), ("withdraw_unknown", -1)],
    [("place", "alice", 50), ("place", "bob", 30), ("place", "carol", 40), ("place", "dave", 30)],
    [("place", "x", 7), ("place", "y", 7), ("place", "z", 7),
     ("withdraw", 0), ("withdraw", 1), ("withdraw", 2), ("withdraw", 2)],
    [("place", "big", 10**18), ("place", "neg", -5), ("place", "low", -(10**18)),
     ("place", "top", 2**63), ("withdraw", 2), ("withdraw", 1), ("withdraw", 0)],
    [("place", "alice", 50), ("place", "bob", 30), ("place", "carol", 40),
     ("withdraw", 1), ("withdraw", 1), ("withdraw_unknown", 999)],
    [("place", "x", 1), ("place", "y", 2), ("place", "z", 3),
     ("withdraw", 1), ("withdraw", 0), ("withdraw", 1), ("place", "w", 0)],
    [("place", "a", 5), ("place", "a", 5), ("place", "b", 5), ("place", "a", 4),
     ("withdraw", 3), ("withdraw", 0), ("withdraw", 1)],
    [("place", "p", 1), ("place", "q", 2), ("withdraw", 0), ("withdraw", 1),
     ("place", "r", 3), ("withdraw", 0), ("place", "s", 3), ("withdraw", 2)],
]

# Bounded scripts: (lo, hi, ops). Each op is ("place_bid" or "withdraw_bid", bidder, amount).
BOUNDED_EDGES = [
    (1, 100, [("place_bid", "alice", 50), ("place_bid", "bob", 30), ("place_bid", "carol", 40),
              ("withdraw_bid", "bob", 30)]),
    (1, 10, [("place_bid", "x", 0), ("place_bid", "x", 11), ("withdraw_bid", "x", 99),
             ("place_bid", "hi", 10), ("place_bid", "lo1", 1), ("place_bid", "lo2", 1),
             ("withdraw_bid", "lo1", 1), ("withdraw_bid", "ghost", 1), ("withdraw_bid", "lo2", 1),
             ("withdraw_bid", "hi", 10), ("withdraw_bid", "hi", 10)]),
    (5, 1, []),
    (2, 1, []),
    (0, 0, []),
    (7, 7, [("place_bid", "p", 7), ("place_bid", "q", 6), ("place_bid", "q", 8),
            ("withdraw_bid", "p", 7), ("withdraw_bid", "p", 7), ("place_bid", "q", 7)]),
    (-3, 3, [("place_bid", "lo", -3), ("place_bid", "hi", 3), ("withdraw_bid", "hi", 3),
             ("withdraw_bid", "lo", -3), ("place_bid", "again", 0), ("place_bid", "bad", -4),
             ("withdraw_bid", "bad", -4)]),
    (1, 5, [("place_bid", "x", 3), ("place_bid", "y", 3), ("place_bid", "x", 3),
            ("withdraw_bid", "x", 3), ("withdraw_bid", "y", 3), ("withdraw_bid", "x", 3),
            ("withdraw_bid", "x", 3)]),
    (10**12, 10**12 + 3, [("place_bid", "a", 10**12 + 3), ("place_bid", "b", 10**12),
                          ("place_bid", "c", 10**12 - 1), ("place_bid", "d", 0),
                          ("withdraw_bid", "b", 10**12), ("place_bid", "e", 10**12 + 1)]),
]

# Auction house scripts. Each op is (method name, *args).
HOUSE_EDGES = [
    [],
    [("place_bid", "A", "alice", 50), ("place_bid", "A", "bob", 30), ("place_bid", "B", "carol", 20),
     ("place_bid", "B", "dave", 60), ("remove_auction", "B"), ("remove_auction", "B"),
     ("place_bid", "B", "eve", 1)],
    [("create_auction", "A"), ("create_auction", "A"), ("remove_auction", "A"),
     ("create_auction", "A"), ("place_bid", "A", "x", 1), ("remove_auction", "A")],
    [("place_bid", "A", "a1", 1), ("place_bid", "B", "b1", 5), ("place_bid", "B", "b2", 0),
     ("place_bid", "A", "a2", 2), ("remove_auction", "A"), ("remove_auction", "B"),
     ("create_auction", "A")],
    [("place_bid", "A", "x", 5), ("place_bid", 0, "x", 5), ("place_bid", "B", "x", 5),
     ("place_bid", 1, "x", 5), ("remove_auction", "A"), ("remove_auction", 0),
     ("place_bid", "B", "y", 4), ("place_bid", 1, "z", 4)],
    [("place_bid", 0, "big", 10**18), ("place_bid", 1, "neg", -(2**63) - 1),
     ("place_bid", 0, "low", -(10**18)), ("remove_auction", 1), ("remove_auction", 0)],
    [("create_auction", "A"), ("place_bid", "A", "x", 3), ("create_auction", "A"),
     ("place_bid", "B", "y", 3), ("create_auction", "B"), ("remove_auction", "A")],
    [("remove_auction", "Z"), ("create_auction", 0), ("remove_auction", 0), ("remove_auction", 0)],
]


def amount_pool(rng):
    if rng.random() < 0.25:
        return HUGE
    start = rng.randint(-4, 2)
    return list(range(start, start + rng.randint(1, 6)))


def bidder_for(rng, step, unique):
    return f"b{step}" if unique else rng.choice(NAMES)


def gen_single(rng):
    pool, unique = amount_pool(rng), rng.random() < 0.5
    script, placed = [], 0
    for step in range(rng.randint(0, 25)):
        roll = rng.random()
        if placed and roll < 0.35:
            script.append(("withdraw", rng.randrange(placed)))
        elif roll < 0.42:
            script.append(("withdraw_unknown", rng.choice([-1, 0, placed, placed + 5, 10**9])))
        else:
            script.append(("place", bidder_for(rng, step, unique), rng.choice(pool)))
            placed += 1
    return script


def gen_bounded(rng):
    if rng.random() < 0.05:
        lo = rng.randint(-5, 5)
        return lo, lo - rng.randint(1, 3), []
    lo = rng.choice([-5, -1, 0, 1, 10**12])
    hi = lo + rng.randint(0, 7)
    script, live = [], []
    for _ in range(rng.randint(0, 25)):
        roll = rng.random()
        if live and roll < 0.35:
            amount, bidder = rng.choice(live)
            live.remove((amount, bidder))
            script.append(("withdraw_bid", bidder, amount))
        elif roll < 0.5:
            amount, bidder = rng.randint(lo - 2, hi + 2), rng.choice(NAMES)
            if (amount, bidder) in live:
                live.remove((amount, bidder))
            script.append(("withdraw_bid", bidder, amount))
        else:
            if rng.random() < 0.15:
                amount = rng.choice([lo - 1, hi + 1, lo - 10**6])
            else:
                amount = rng.randint(lo, hi)
            bidder = rng.choice(NAMES)
            script.append(("place_bid", bidder, amount))
            if lo <= amount <= hi:
                live.append((amount, bidder))
    return lo, hi, script


def gen_house(rng):
    pool, unique = amount_pool(rng), rng.random() < 0.5
    script, state = [], {}  # auction id -> "active", "removed" or "retired"
    for step in range(rng.randint(0, 30)):
        usable = [aid for aid in AUCTION_IDS if state.get(aid) != "retired"]
        if not usable:
            break
        aid = rng.choice(usable)
        roll = rng.random()
        if roll < 0.12:
            script.append(("create_auction", aid))
            state.setdefault(aid, "active")
        elif roll < 0.25:
            script.append(("remove_auction", aid))
            if state.get(aid) == "active":
                state[aid] = "removed"
            elif aid not in state:
                # The contract only says this call returns False. It does not say
                # whether the id may be used later, so the generator retires it.
                state[aid] = "retired"
        else:
            script.append(("place_bid", aid, bidder_for(rng, step, unique), rng.choice(pool)))
            state.setdefault(aid, "active")
    return script


class AuctionDifferential(unittest.TestCase):
    def check(self, want, got, label, history, compare_value=True):
        if not agrees(want, got, compare_value):
            self.fail(f"{label} gave {got!r}, expected {want!r}, seed {SEED} {history!r}")

    def replay_single(self, solution, script):
        history = ["LowestBidAuction()"]
        made = outcome(solution.LowestBidAuction)
        self.check(("ok", None), made, "LowestBidAuction()", history, compare_value=False)
        auction, model, ids = made[1], ModelAuction(), []

        def probe(after):
            self.check(("ok", model.lowest_bid()), outcome(auction.lowest_bid),
                       f"lowest_bid() after {after}", history)
            self.check(("ok", len(model)), outcome(len, auction), f"len() after {after}", history)

        probe("construction")
        for op in script:
            history.append(op)
            if op[0] == "place":
                _, bidder, amount = op
                model.place_bid(bidder, amount)
                got = outcome(auction.place_bid, bidder, amount)
                self.check(("ok", None), got, "place_bid", history, compare_value=False)
                if got[1] in ids:
                    self.fail(f"place_bid repeated the bid id {got[1]!r}, seed {SEED} {history!r}")
                ids.append(got[1])
            elif op[0] == "withdraw":
                want = ("ok", model.withdraw_bid(op[1]))
                self.check(want, outcome(auction.withdraw_bid, ids[op[1]]), "withdraw_bid", history)
            else:
                unknown = op[1]
                while unknown in ids:
                    unknown += 1
                self.check(("ok", False), outcome(auction.withdraw_bid, unknown),
                           f"withdraw_bid({unknown}) of an unknown id", history)
            probe(op)
        return len(script) + 1

    def replay_bounded(self, solution, lo, hi, script):
        history = [f"BoundedLowestBidAuction({lo}, {hi})"]
        try:
            model, want = ModelBounded(lo, hi), ("ok", None)
        except ValueError:
            model, want = None, ("raise", ValueError)
        made = outcome(solution.BoundedLowestBidAuction, lo, hi)
        self.check(want, made, history[0], history, compare_value=False)
        if model is None:
            return 1
        auction = made[1]

        def probe(after):
            self.check(("ok", model.lowest_bid()), outcome(auction.lowest_bid),
                       f"lowest_bid() after {after}", history)
            self.check(("ok", len(model)), outcome(len, auction), f"len() after {after}", history)

        probe("construction")
        for op in script:
            history.append(op)
            name, bidder, amount = op
            want = outcome(getattr(model, name), bidder, amount)
            got = outcome(getattr(auction, name), bidder, amount)
            self.check(want, got, name, history, compare_value=(name == "withdraw_bid"))
            probe(op)
        return len(script) + 1

    def replay_house(self, solution, script):
        history = ["AuctionHouse()"]
        made = outcome(solution.AuctionHouse)
        self.check(("ok", None), made, "AuctionHouse()", history, compare_value=False)
        house, model = made[1], ModelHouse()

        def probe(after):
            self.check(("ok", model.global_lowest()), outcome(house.global_lowest),
                       f"global_lowest() after {after}", history)
            for aid in model.status:
                self.check(("ok", model.lowest_bid(aid)), outcome(house.lowest_bid, aid),
                           f"lowest_bid({aid!r}) after {after}", history)
            # The contract does not fix the order of active_auctions(), so compare it as a multiset.
            self.check(("ok", Counter(model.active_auctions())),
                       outcome(lambda: Counter(house.active_auctions())),
                       f"active_auctions() after {after}", history)

        probe("construction")
        for op in script:
            history.append(op)
            name, args = op[0], op[1:]
            want = outcome(getattr(model, name), *args)
            got = outcome(getattr(house, name), *args)
            self.check(want, got, name, history, compare_value=(name == "remove_auction"))
            probe(op)
        return len(script) + 1

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        for script in SINGLE_EDGES:
            checked += self.replay_single(solution, script)
        for lo, hi, script in BOUNDED_EDGES:
            checked += self.replay_bounded(solution, lo, hi, script)
        for script in HOUSE_EDGES:
            checked += self.replay_house(solution, script)
        per_class = [0, 0, 0]
        while min(per_class) < RANDOM_STEPS_PER_CLASS:
            per_class[0] += self.replay_single(solution, gen_single(rng))
            lo, hi, script = gen_bounded(rng)
            per_class[1] += self.replay_bounded(solution, lo, hi, script)
            per_class[2] += self.replay_house(solution, gen_house(rng))
        checked += sum(per_class)
        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
