"""Split a refund over the earlier payments of one booking."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from datetime import date
from typing import Iterable, Sequence


@dataclass(frozen=True)
class Payment:
    """One payment. The amount is a positive whole number of cents."""

    payment_id: str
    method: str
    paid_on: date
    amount: int


@dataclass(frozen=True)
class Refund:
    """Money, in cents, that goes back to one payment."""

    payment_id: str
    amount: int


def _check_amount(amount: int, label: str) -> None:
    # type() is used on purpose: isinstance(True, int) is True.
    if type(amount) is not int or amount <= 0:
        raise ValueError(f"{label} must be a positive integer number of cents")


def _rank_methods(method_priority: Sequence[str]) -> dict[str, int]:
    rank = {method: index for index, method in enumerate(method_priority)}
    if len(rank) != len(method_priority):
        raise ValueError("method_priority repeats a method")
    return rank


def _order_key(
    payment: Payment, position: int, rank: dict[str, int]
) -> tuple[int, int, int]:
    """Smaller keys are refunded earlier: method, newest date, latest position."""
    if payment.method not in rank:
        raise ValueError(f"method {payment.method!r} has no priority")
    return (rank[payment.method], -payment.paid_on.toordinal(), -position)


def _remaining_by_id(
    payments: Sequence[Payment], prior_refunds: Iterable[Refund]
) -> dict[str, int]:
    """Validate the history and return the refundable cents of each payment."""
    remaining: dict[str, int] = {}
    for payment in payments:
        _check_amount(payment.amount, "payment amount")
        if payment.payment_id in remaining:
            raise ValueError(f"duplicate payment id {payment.payment_id!r}")
        remaining[payment.payment_id] = payment.amount
    for refund in prior_refunds:
        _check_amount(refund.amount, "prior refund amount")
        if refund.payment_id not in remaining:
            raise ValueError(f"unknown payment id {refund.payment_id!r}")
        if refund.amount > remaining[refund.payment_id]:
            raise ValueError(f"payment {refund.payment_id!r} is over-refunded")
        remaining[refund.payment_id] -= refund.amount
    return remaining


def _pour(
    ordered: Iterable[Payment], remaining: dict[str, int], amount: int
) -> list[Refund]:
    """Take as much as possible from each payment, in the given order."""
    _check_amount(amount, "refund amount")
    if amount > sum(remaining.values()):
        raise ValueError("refund is larger than the refundable total")
    result: list[Refund] = []
    left = amount
    for payment in ordered:
        if left == 0:
            break
        taken = min(left, remaining[payment.payment_id])
        if taken > 0:  # skip payments that were fully refunded earlier
            result.append(Refund(payment.payment_id, taken))
            left -= taken
    return result


def allocate_refund(
    payments: Sequence[Payment],
    prior_refunds: Sequence[Refund],
    amount: int,
    method_priority: Sequence[str],
) -> list[Refund]:
    """Return the refund entries for `amount`, in the order payments are used.

    Methods earlier in `method_priority` come first. Within a method the latest
    date comes first, and on equal dates the later list entry comes first.
    Payments that receive nothing are left out. Raise ValueError for invalid
    input or when `amount` is larger than what is left to refund.
    """
    rank = _rank_methods(method_priority)
    remaining = _remaining_by_id(payments, prior_refunds)
    keyed = [
        (_order_key(payment, position, rank), payment)
        for position, payment in enumerate(payments)
    ]
    keyed.sort(key=lambda pair: pair[0])
    return _pour((payment for _, payment in keyed), remaining, amount)


def allocate_refund_in_history_order(
    payments: Sequence[Payment], prior_refunds: Sequence[Refund], amount: int
) -> list[Refund]:
    """Return the refund entries for `amount`, using payments in list order.

    Methods and dates are ignored. Payments that receive nothing are left out.
    Raise ValueError for invalid input or when `amount` is larger than what is
    left to refund.
    """
    return _pour(payments, _remaining_by_id(payments, prior_refunds), amount)


class RefundLedger:
    """Payments and refunds of one booking that arrive over time.

    Every refund follows the same payment order as `allocate_refund`, applied
    to the payments added so far. A call that raises ValueError changes nothing.
    """

    def __init__(self, method_priority: Sequence[str]) -> None:
        """Start with no payments. Raise ValueError if a method repeats."""
        self._rank = _rank_methods(method_priority)
        self._seen_ids: set[str] = set()
        # Entries are [order key, payment id, cents left]. Keys are unique
        # because each one holds the position, so ids are never compared.
        self._open: list[list] = []
        self._total = 0

    def add_payment(self, payment: Payment) -> None:
        """Add one payment. Raise ValueError if it is invalid or a duplicate."""
        _check_amount(payment.amount, "payment amount")
        if payment.payment_id in self._seen_ids:
            raise ValueError(f"duplicate payment id {payment.payment_id!r}")
        key = _order_key(payment, len(self._seen_ids), self._rank)
        self._seen_ids.add(payment.payment_id)
        heapq.heappush(self._open, [key, payment.payment_id, payment.amount])
        self._total += payment.amount

    def refund(self, amount: int) -> list[Refund]:
        """Issue a refund and return its entries in the order payments are used.

        Raise ValueError if `amount` is invalid or larger than what is left.
        """
        _check_amount(amount, "refund amount")
        if amount > self._total:
            raise ValueError("refund is larger than the refundable total")
        self._total -= amount
        result: list[Refund] = []
        while amount > 0:
            first = self._open[0]
            taken = min(amount, first[2])
            result.append(Refund(first[1], taken))
            amount -= taken
            first[2] -= taken  # the key is unchanged, so the heap stays valid
            if first[2] == 0:
                heapq.heappop(self._open)
        return result

    def refundable(self) -> int:
        """Return the cents that can still be refunded."""
        return self._total
