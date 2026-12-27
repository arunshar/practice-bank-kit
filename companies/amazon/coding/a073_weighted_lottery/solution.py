"""a073: Weighted lottery that picks k winners."""

from __future__ import annotations

import heapq
import random
from bisect import bisect_right
from itertools import accumulate
from typing import Callable, Dict, Hashable, Iterable, List, Optional, Sequence, Tuple

MIN_BID = 1
MAX_BID = 100


def _is_whole(value: object) -> bool:
    """bool is a subclass of int, so it needs its own check."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_bid(bid: object, limit: Optional[int] = MAX_BID) -> None:
    if not _is_whole(bid) or bid < MIN_BID or (limit is not None and bid > limit):
        raise ValueError(f"invalid bid: {bid!r}")


def _check_k(k: object, people: Optional[int] = None) -> None:
    if not _is_whole(k) or k < 0:
        raise ValueError(f"k must be a whole number that is 0 or more: {k!r}")
    if people is not None and k > people:
        raise ValueError(f"cannot pick {k} different winners from {people} people")


def _source(rng: Optional[random.Random]) -> random.Random:
    # The operating system's source cannot be predicted from earlier results.
    return rng if rng is not None else random.SystemRandom()


def pick_winners(
    bids: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> List[int]:
    """Return k different 0-based person numbers in draw order.

    In each draw, a person who has not won yet has a chance equal to their bid
    divided by the sum of the bids of all people who have not won yet.
    Raise ValueError for a bid outside MIN_BID..MAX_BID, or k outside 0..len(bids).
    """
    _check_k(k, len(bids))
    # groups[b] holds the people whose bid is b. There are at most 100 groups.
    groups: List[List[int]] = [[] for _ in range(MAX_BID + 1)]
    for person, bid in enumerate(bids):
        _check_bid(bid)
        groups[bid].append(person)

    rng = _source(rng)
    tickets_left = sum(bids)  # A person with bid b holds b tickets.
    winners: List[int] = []
    for _ in range(k):
        ticket = rng.randrange(tickets_left)
        for bid in range(MIN_BID, MAX_BID + 1):
            group = groups[bid]
            group_tickets = bid * len(group)
            if ticket < group_tickets:
                # Each member owns a block of `bid` tickets in a row.
                spot = ticket // bid
                winners.append(group[spot])
                # Order inside a group does not matter, so fill the hole
                # with the last member. This removal takes O(1) time.
                group[spot] = group[-1]
                group.pop()
                tickets_left -= bid
                break
            ticket -= group_tickets
    return winners


def pick_winners_with_repeats(
    bids: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> List[int]:
    """Return k person numbers in draw order, where a person can win many times.

    In every draw, each person has a chance equal to their bid divided by the
    sum of all bids. k may be larger than len(bids).
    Raise ValueError for a bad bid, a negative k, or k > 0 with no people.
    """
    _check_k(k)
    for bid in bids:
        _check_bid(bid)
    if k and not bids:
        raise ValueError("cannot draw from an empty lottery")
    rng = _source(rng)
    # Person i owns the tickets from ends[i - 1] up to but not including ends[i].
    ends = list(accumulate(bids))
    return [bisect_right(ends, rng.randrange(ends[-1])) for _ in range(k)]


def pick_winners_large_bids(
    bids: Sequence[int], k: int, rng: Optional[random.Random] = None
) -> List[int]:
    """Follow the rules of pick_winners, but allow any positive whole bid.

    Return k different 0-based person numbers in draw order.
    Raise ValueError for a bid below 1, or k outside 0..len(bids).
    """
    n = len(bids)
    _check_k(k, n)
    for bid in bids:
        _check_bid(bid, limit=None)

    # Fenwick tree: tree[j] is the sum of the last (j & -j) bids that end at
    # 1-based position j. This loop builds it in O(n).
    tree = [0] + list(bids)
    for j in range(1, n + 1):
        parent = j + (j & -j)
        if parent <= n:
            tree[parent] += tree[j]

    rng = _source(rng)
    tickets_left = sum(bids)
    top_step = 1 << n.bit_length()
    winners: List[int] = []
    for _ in range(k):
        ticket = rng.randrange(tickets_left)
        # Find the longest prefix whose sum is at most `ticket`.
        # The next person after that prefix owns the ticket.
        position = 0
        step = top_step
        while step:
            nxt = position + step
            if nxt <= n and tree[nxt] <= ticket:
                position = nxt
                ticket -= tree[nxt]
            step >>= 1
        person = position  # 0-based number of 1-based position + 1
        winners.append(person)
        tickets_left -= bids[person]
        j = person + 1
        while j <= n:
            tree[j] -= bids[person]
            j += j & -j
    return winners


def pick_winners_from_stream(
    bids: Iterable[int], k: int, rng: Optional[random.Random] = None
) -> List[int]:
    """Follow the rules of pick_winners when bids can be read only once.

    Return k different 0-based arrival numbers in draw order. Read the whole
    input, and keep an amount of data that depends on k only.
    Raise ValueError for a bad bid, a negative k, or fewer than k people.
    """
    _check_k(k)
    rng = _source(rng)
    # Each person gets a random waiting time with rate `bid`. The k shortest
    # times win. The heap stores negated times, so heap[0] is the longest kept.
    heap: List[Tuple[float, int]] = []
    for person, bid in enumerate(bids):
        _check_bid(bid)
        wait = rng.expovariate(bid)
        if len(heap) < k:
            heapq.heappush(heap, (-wait, -person))
        elif k and wait < -heap[0][0]:
            heapq.heapreplace(heap, (-wait, -person))
    if len(heap) < k:
        raise ValueError(f"cannot pick {k} different winners from {len(heap)} people")
    # Largest pair first means shortest time first, then earliest arrival.
    return [-negated for _, negated in sorted(heap, reverse=True)]


def pick_winners_few_reads(
    count: int,
    read_bid: Callable[[int], int],
    k: int,
    rng: Optional[random.Random] = None,
) -> List[int]:
    """Follow the rules of pick_winners when each bid is slow to read.

    read_bid(i) returns the bid of person i, for 0 <= i < count. Return k
    different person numbers in draw order. When k is much smaller than count,
    read far fewer than count bids. Raise ValueError for a bad count, a bad k,
    or a bad bid among those that were read.
    """
    if not _is_whole(count) or count < 0:
        raise ValueError(f"count must be a whole number that is 0 or more: {count!r}")
    _check_k(k, count)
    rng = _source(rng)
    known: Dict[int, int] = {}
    winners: List[int] = []
    won = set()
    while len(winners) < k:
        person = rng.randrange(count)
        if person in won:
            continue
        if person not in known:
            bid = read_bid(person)
            _check_bid(bid)
            known[person] = bid
        # Accept with chance bid / MAX_BID. Otherwise start the draw again.
        if rng.randrange(MAX_BID) < known[person]:
            winners.append(person)
            won.add(person)
    return winners


class LiveLottery:
    """A lottery whose people and bids can change between draws."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = _source(rng)
        self._groups: List[List[Hashable]] = [[] for _ in range(MAX_BID + 1)]
        self._where: Dict[Hashable, Tuple[int, int]] = {}  # person -> (bid, spot)
        self._tickets = 0

    def __len__(self) -> int:
        """Return the number of people who are in the lottery now."""
        return len(self._where)

    def set_bid(self, person: Hashable, bid: int) -> None:
        """Add a person, or replace the bid of a person who is present.

        Raise ValueError for a bad bid and leave the lottery unchanged.
        """
        _check_bid(bid)
        if person in self._where:
            self.remove(person)
        self._where[person] = (bid, len(self._groups[bid]))
        self._groups[bid].append(person)
        self._tickets += bid

    def remove(self, person: Hashable) -> None:
        """Take a person out. Raise ValueError if the person is not present."""
        if person not in self._where:
            raise ValueError(f"unknown person: {person!r}")
        bid, spot = self._where.pop(person)
        group = self._groups[bid]
        last = group.pop()
        if spot < len(group):  # The person was not the last member.
            group[spot] = last
            self._where[last] = (bid, spot)
        self._tickets -= bid

    def draw(self) -> Hashable:
        """Pick one present person, take them out and return them.

        Each person's chance is their bid divided by the sum of present bids.
        Raise ValueError if nobody is present.
        """
        if not self._where:
            raise ValueError("cannot draw from an empty lottery")
        ticket = self._rng.randrange(self._tickets)
        for bid in range(MIN_BID, MAX_BID + 1):
            group_tickets = bid * len(self._groups[bid])
            if ticket < group_tickets:
                winner = self._groups[bid][ticket // bid]
                self.remove(winner)
                return winner
            ticket -= group_tickets
        raise AssertionError("ticket count does not match the groups")
