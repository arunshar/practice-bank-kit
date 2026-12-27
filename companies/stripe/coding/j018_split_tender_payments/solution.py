"""j018: Split tender payments with gift cards, surcharges and refunds.

One function covers the four cumulative parts:
  process_events                  split, expiry order, ZIP surcharge, one refund per charge
The variant changes the refund rule only:
  process_partial_refund_events   several refunds per charge
"""
from __future__ import annotations

import heapq
import re
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

# [0-9] is deliberate. \d and str.isdigit also accept digits outside ASCII.
_DIGITS = re.compile(r"[0-9]+")
_ZIP = re.compile(r"[0-9]{5}")
_RATE_LINE = re.compile(r"([0-9]{5})-([0-9]{5}):([0-9]+(?:\.[0-9]+)?)")

# (has no expiry, valid_before, card_id). Tuples compare left to right, so a card
# without an expiry sorts after every dated card, and card_id breaks a tie.
_CardKey = tuple[bool, int, str]


def _parse_count(text: str, name: str) -> int:
    """Read a non-negative whole number made of ASCII digits."""
    if not _DIGITS.fullmatch(text):
        raise ValueError(f"{name} must be a non-negative whole number, got {text!r}")
    return int(text)


def _require_id(text: str, name: str) -> str:
    if not text:
        raise ValueError(f"{name} must not be empty")
    return text


class _RateTable:
    """Exact surcharge rate for a ZIP, from sorted ranges that do not overlap."""

    def __init__(self, lines: Sequence[str]) -> None:
        ranges: list[tuple[str, str, Fraction]] = []
        for line in lines:
            match = _RATE_LINE.fullmatch(line)
            if match is None:
                raise ValueError(f"bad surcharge range {line!r}")
            start, end, rate = match.groups()
            if start > end:
                raise ValueError(f"surcharge range runs backwards: {line!r}")
            ranges.append((start, end, Fraction(rate)))
        ranges.sort()
        for left, right in zip(ranges, ranges[1:]):
            if right[0] <= left[1]:  # both ends are inclusive, so touching is an overlap
                raise ValueError(f"surcharge ranges overlap at {right[0]}")
        self._ranges = ranges
        self._starts = [start for start, _, _ in ranges]

    def rate(self, zip_code: str) -> Fraction:
        # Five-digit strings of equal length compare in the same order as numbers.
        index = bisect_right(self._starts, zip_code) - 1
        if index >= 0 and zip_code <= self._ranges[index][1]:
            return self._ranges[index][2]
        return Fraction(0)


@dataclass
class _Charge:
    """What a later refund needs to know about a charge."""
    customer_id: str
    card_left: int   # credit card money not yet refunded, surcharge included
    gift_left: int   # gift card money not yet refunded
    refunded: bool = False
    has_store_credit: bool = False


class _Terminal:
    def __init__(self, surcharge_rates: Sequence[str], many_refunds: bool) -> None:
        self._rates = _RateTable(surcharge_rates)
        self._many_refunds = many_refunds
        # Invariant: a key is in its customer's heap exactly while the card has money
        # and has not been discarded as expired.
        self._heaps: defaultdict[str, list[_CardKey]] = defaultdict(list)
        self._balance: dict[str, int] = {}  # one entry per card_id ever issued
        self._charges: dict[str, _Charge] = {}
        self._now = 0

    def handle(self, event: str) -> str:
        fields = event.split(",")
        if len(fields) < 2:
            raise ValueError(f"bad event {event!r}")
        now = _parse_count(fields[0], "timestamp")
        if now < self._now:
            raise ValueError(f"event is out of time order: {event!r}")
        self._now = now

        kind, args = fields[1], fields[2:]
        if kind == "ADD_GIFTCARD" and len(args) == 4:
            return self._add_card(*args)
        if kind == "CHARGE" and len(args) == 4:
            return self._charge(now, *args)
        if kind == "REFUND" and len(args) == 2:
            return self._refund(*args)
        raise ValueError(f"bad event {event!r}")

    # ---------- one method per event ----------

    def _add_card(self, customer_id: str, card_id: str, amount: str, valid_before: str) -> str:
        _require_id(customer_id, "customer_id")
        expiry = None if valid_before == "" else _parse_count(valid_before, "valid_before")
        self._issue(customer_id, card_id, _parse_count(amount, "amount"), expiry)
        return ""

    def _charge(self, now: int, charge_id: str, customer_id: str, amount: str, zip_code: str) -> str:
        _require_id(charge_id, "charge_id")
        _require_id(customer_id, "customer_id")
        if charge_id in self._charges:
            raise ValueError(f"charge_id {charge_id!r} was already used")
        if not _ZIP.fullmatch(zip_code):
            raise ValueError(f"zip_code must be five digits, got {zip_code!r}")

        total = _parse_count(amount, "amount")
        used = self._draw(customer_id, total, now)
        gift_total = sum(cents for _, cents in used)

        # The split is settled before the surcharge, which touches the card part only.
        card_total = (total - gift_total) * (1 + self._rates.rate(zip_code))
        if card_total.denominator != 1:
            raise ValueError(f"surcharge on {charge_id!r} is not a whole number of cents")

        self._charges[charge_id] = _Charge(customer_id, int(card_total), gift_total)
        parts = [str(int(card_total))]
        parts += [f"{card_id}:{cents}" for card_id, cents in sorted(used)]
        return ",".join(parts)

    def _refund(self, charge_id: str, refund_amount: str) -> str:
        charge = self._charges.get(charge_id)
        if charge is None:
            raise ValueError(f"refund names an unknown charge {charge_id!r}")
        if charge.refunded and not self._many_refunds:
            raise ValueError(f"charge {charge_id!r} was already refunded")
        amount = _parse_count(refund_amount, "refund_amount")
        if amount > charge.card_left + charge.gift_left:
            raise ValueError(f"refund on {charge_id!r} is more than what was paid")

        to_card = min(amount, charge.card_left)
        to_gift = amount - to_card
        if to_gift:
            card_id = f"REFUND_{charge_id}"
            if charge.has_store_credit:
                self._top_up(charge.customer_id, card_id, to_gift)
            else:
                self._issue(charge.customer_id, card_id, to_gift, None)
                charge.has_store_credit = True
        charge.card_left -= to_card
        charge.gift_left -= to_gift
        charge.refunded = True
        return f"{to_card},{to_gift}"

    # ---------- gift card storage ----------

    def _issue(self, customer_id: str, card_id: str, amount: int, expiry: int | None) -> None:
        _require_id(card_id, "card_id")
        if card_id in self._balance:
            raise ValueError(f"card_id {card_id!r} was already used")
        self._balance[card_id] = amount
        if amount:  # an empty card can never be debited, so it never enters the heap
            heapq.heappush(self._heaps[customer_id], (expiry is None, expiry or 0, card_id))

    def _top_up(self, customer_id: str, card_id: str, amount: int) -> None:
        """Add store credit to an existing non-expiring card."""
        if self._balance[card_id] == 0:  # it was drained, so its key left the heap
            heapq.heappush(self._heaps[customer_id], (True, 0, card_id))
        self._balance[card_id] += amount

    def _draw(self, customer_id: str, amount: int, now: int) -> list[tuple[str, int]]:
        """Take up to amount from the customer's valid cards, as (card_id, cents) pairs."""
        used: list[tuple[str, int]] = []
        heap = self._heaps.get(customer_id, [])
        while amount and heap:
            no_expiry, valid_before, card_id = heap[0]
            if not no_expiry and now >= valid_before:
                heapq.heappop(heap)  # time never goes back, so the money is lost for good
                continue
            take = min(amount, self._balance[card_id])
            used.append((card_id, take))
            amount -= take
            self._balance[card_id] -= take
            if self._balance[card_id] == 0:
                heapq.heappop(heap)
        return used


def process_events(events: Sequence[str], surcharge_rates: Sequence[str]) -> list[str]:
    """Return one output string per event, in input order, under the rules of Parts 1 to 4.

    ADD_GIFTCARD gives "". CHARGE gives "CC_CHARGE_AMOUNT,CARD_ID:AMOUNT_USED,...".
    REFUND gives "CC_REFUND,GC_REFUND". A charge accepts at most one refund.
    Raise ValueError on input that breaks a rule in the Assumptions list.
    """
    terminal = _Terminal(surcharge_rates, many_refunds=False)
    return [terminal.handle(event) for event in events]


def process_partial_refund_events(events: Sequence[str], surcharge_rates: Sequence[str]) -> list[str]:
    """Return the same output as process_events, but accept several refunds per charge.

    The refunds of one charge together never exceed what was paid for it. All store
    credit of one charge goes to its single card REFUND_{charge_id}.
    Raise ValueError on input that breaks a rule in the Assumptions list.
    """
    terminal = _Terminal(surcharge_rates, many_refunds=True)
    return [terminal.handle(event) for event in events]
