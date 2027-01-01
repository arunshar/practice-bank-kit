"""Split a new refund over the earlier payments of one booking."""

from __future__ import annotations

import heapq
from datetime import date
from typing import Any, Callable, Hashable, Iterable, NamedTuple, Sequence

METHOD_ORDER = ("CREDIT", "CREDIT_CARD", "PAYPAL")


class Payment(NamedTuple):
    """One payment. The amount is a whole number of 0 or more."""

    payment_id: Hashable
    method: str
    paid_on: date
    amount: int


class Allocation(NamedTuple):
    """One part of the new refund."""

    refund_label: str
    payment_id: Hashable
    method: str
    amount: int


def _check_amount(amount: int, label: str) -> None:
    # type() is used on purpose: isinstance(True, int) is True.
    if type(amount) is not int or amount < 0:
        raise ValueError(f"{label} must be an integer of 0 or more, got {amount!r}")


def _check_payment(payment: Payment) -> None:
    _check_amount(payment.amount, "payment amount")
    if type(payment.paid_on) is not date:
        raise ValueError(f"the date must be a datetime.date, got {payment.paid_on!r}")


def _label(index: int) -> str:
    """0 is a, 25 is z, 26 is aa, 27 is ab, and so on."""
    text = ""
    index += 1
    while index:
        index, letter = divmod(index - 1, 26)
        text = chr(ord("a") + letter) + text
    return text


def _rank_methods(method_priority: Sequence[str]) -> dict[str, int]:
    rank = {method: index for index, method in enumerate(method_priority)}
    if len(rank) != len(method_priority):
        raise ValueError("method_priority repeats a method")
    return rank


def _priority_key(rank: dict[str, int]) -> Callable[[Payment], tuple[int, int]]:
    """Smaller keys are refunded earlier: the method first, then the newest date."""

    def key(payment: Payment) -> tuple[int, int]:
        if payment.method not in rank:
            raise ValueError(f"method {payment.method!r} has no priority")
        return rank[payment.method], -payment.paid_on.toordinal()

    return key


def _remaining_by_id(
    payments: Sequence[Payment], prior_refunds: Iterable[Sequence]
) -> dict[Hashable, int]:
    """Validate the history and return what each payment can still give back."""
    remaining: dict[Hashable, int] = {}
    for payment in payments:
        _check_payment(payment)
        if payment.payment_id in remaining:
            raise ValueError(f"duplicate payment id {payment.payment_id!r}")
        remaining[payment.payment_id] = payment.amount
    for _, payment_id, amount in prior_refunds:
        _check_amount(amount, "prior refund amount")
        if payment_id not in remaining:
            raise ValueError(f"unknown payment id {payment_id!r}")
        if amount > remaining[payment_id]:
            raise ValueError(f"payment {payment_id!r} is over-refunded")
        remaining[payment_id] -= amount
    return remaining


def allocate_refund_by_key(
    payments: Sequence[Sequence],
    prior_refunds: Sequence[Sequence],
    refund_amount: int,
    order_key: Callable[[Payment], Any],
    short_fill: bool = False,
) -> list[Allocation]:
    """Return the parts of the refund when a smaller order_key(payment) is used first.

    Payments with equal keys are used in list order. The labels, the errors and
    short_fill work as in allocate_refund, and method names are not checked here.
    """
    history = [Payment(*payment) for payment in payments]
    remaining = _remaining_by_id(history, prior_refunds)
    _check_amount(refund_amount, "refund amount")
    if refund_amount > sum(remaining.values()) and not short_fill:
        raise ValueError("the refund is larger than what is left to refund")

    parts: list[Allocation] = []
    left = refund_amount
    for payment in sorted(history, key=order_key):  # sorted() keeps equal keys in list order
        if left == 0:
            break
        taken = min(left, remaining[payment.payment_id])
        if taken > 0:  # skip payments of 0 and payments that were drained earlier
            parts.append(Allocation(_label(len(parts)), payment.payment_id, payment.method, taken))
            left -= taken
    return parts


def allocate_refund(
    payments: Sequence[Sequence],
    prior_refunds: Sequence[Sequence],
    refund_amount: int,
    short_fill: bool = False,
) -> list[Allocation]:
    """Return the parts of a new refund as (refund_label, payment_id, method, amount).

    Methods are used in the order of METHOD_ORDER. Within a method the latest date
    is used first, and equal dates follow the list. Payments that give nothing are
    left out. Labels run a, b, c and so on. Raise ValueError for invalid input. Also
    raise it when refund_amount is larger than what is left, unless short_fill is
    True. In that case return everything that is left.
    """
    return allocate_refund_with_priority(
        payments, prior_refunds, refund_amount, METHOD_ORDER, short_fill
    )


def allocate_refund_with_priority(
    payments: Sequence[Sequence],
    prior_refunds: Sequence[Sequence],
    refund_amount: int,
    method_priority: Sequence[str],
    short_fill: bool = False,
) -> list[Allocation]:
    """Return the same result as allocate_refund for another list of methods.

    Raise ValueError when a method repeats in method_priority, or when a payment
    uses a method that is not in it.
    """
    key = _priority_key(_rank_methods(method_priority))
    return allocate_refund_by_key(payments, prior_refunds, refund_amount, key, short_fill)


def allocate_refund_in_history_order(
    payments: Sequence[Sequence], prior_refunds: Sequence[Sequence], refund_amount: int
) -> list[Allocation]:
    """Return the parts of the refund when payments are used in list order.

    Methods and dates do not matter. Raise ValueError as allocate_refund does,
    except that any method name is allowed.
    """
    return allocate_refund_by_key(payments, prior_refunds, refund_amount, lambda payment: 0)


class RefundLedger:
    """Payments and refunds of one booking that arrive over time.

    Every refund follows the rule of allocate_refund, applied to the payments added
    so far. A call that raises ValueError changes nothing.
    """

    def __init__(self, method_priority: Sequence[str] = METHOD_ORDER) -> None:
        """Start with no payments. Raise ValueError if a method repeats."""
        self._key = _priority_key(_rank_methods(method_priority))
        self._seen_ids: set[Hashable] = set()
        # Entries are [order key, position, payment, amount left]. Positions are
        # unique, so payments are never compared.
        self._open: list[list] = []
        self._total = 0

    def add_payment(self, payment: Sequence) -> None:
        """Add one payment. Raise ValueError if it is invalid or its id was used."""
        payment = Payment(*payment)
        _check_payment(payment)
        if payment.payment_id in self._seen_ids:
            raise ValueError(f"duplicate payment id {payment.payment_id!r}")
        entry = [self._key(payment), len(self._seen_ids), payment, payment.amount]
        self._seen_ids.add(payment.payment_id)
        if payment.amount > 0:
            heapq.heappush(self._open, entry)
            self._total += payment.amount

    def refund(self, refund_amount: int) -> list[Allocation]:
        """Issue a refund and return its parts. The labels start at a in every call.

        Raise ValueError if refund_amount is invalid or larger than what is left.
        """
        _check_amount(refund_amount, "refund amount")
        if refund_amount > self._total:
            raise ValueError("the refund is larger than what is left to refund")
        self._total -= refund_amount
        parts: list[Allocation] = []
        left = refund_amount
        while left > 0:
            first = self._open[0]
            _, _, payment, open_amount = first
            taken = min(left, open_amount)
            parts.append(Allocation(_label(len(parts)), payment.payment_id, payment.method, taken))
            left -= taken
            first[3] -= taken  # the order key is unchanged, so the heap stays valid
            if first[3] == 0:
                heapq.heappop(self._open)
        return parts

    def refundable(self) -> int:
        """Return the amount that can still be refunded."""
        return self._total
