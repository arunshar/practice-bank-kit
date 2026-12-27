"""Settle shared bills in a group.

Every function works on net balances: a positive balance means that the group
owes the person money, and a negative balance means that the person owes it.
"""

from itertools import combinations
from typing import Any, Dict, List, Mapping, Sequence, Set

# A bill or a payback: {"payer": str, "amount": int, "payees": [str, ...]}.
Transaction = Dict[str, Any]

# Largest number of people with a nonzero balance that settle_minimum accepts.
MAX_UNSETTLED_PEOPLE = 16

_REQUIRED_KEYS = ("payer", "amount", "payees")


def net_balances(transactions: Sequence[Mapping[str, Any]]) -> Dict[str, int]:
    """Return {person: balance} for everyone named in the transactions.

    Raise ValueError for a bad transaction.
    """
    balances: Dict[str, int] = {}
    for transaction in transactions:
        _apply(balances, transaction)
    return balances


def settle(transactions: Sequence[Mapping[str, Any]]) -> List[Transaction]:
    """Return a list of paybacks that brings every balance to zero.

    Runs in time linear in the number of names in the input.
    """
    return _pair_off(net_balances(transactions))


def settle_minimum(transactions: Sequence[Mapping[str, Any]]) -> List[Transaction]:
    """Return a list of paybacks with the smallest possible length.

    A group of k people whose balances sum to zero settles itself with k - 1
    paybacks, so splitting the people into more zero-sum groups saves paybacks.
    Raise ValueError when more than MAX_UNSETTLED_PEOPLE people are unsettled.
    """
    remaining = {
        person: value for person, value in net_balances(transactions).items() if value
    }
    if len(remaining) > MAX_UNSETTLED_PEOPLE:
        raise ValueError(
            f"{len(remaining)} unsettled people, limit is {MAX_UNSETTLED_PEOPLE}"
        )
    paybacks: List[Transaction] = []
    while remaining:
        group = _smallest_zero_sum_group(remaining)
        paybacks.extend(_pair_off(group))
        for person in group:
            del remaining[person]
    return paybacks


class ExpenseGroup:
    """A group that records bills over time and can be settled at any point."""

    def __init__(self) -> None:
        """Start a group with no people and no bills."""
        self._balances: Dict[str, int] = {}

    def record(self, payer: str, amount: int, payees: Sequence[str]) -> None:
        """Add one bill, or one payback that was really paid.

        Raise ValueError for bad input.
        """
        _apply(self._balances, {"payer": payer, "amount": amount, "payees": payees})

    def balances(self) -> Dict[str, int]:
        """Return a copy of {person: balance} for everyone named so far."""
        return dict(self._balances)

    def settle(self) -> List[Transaction]:
        """Return paybacks that would settle the group, without recording them."""
        return _pair_off(self._balances)


def _apply(balances: Dict[str, int], transaction: Mapping[str, Any]) -> None:
    """Check one transaction and add it to balances."""
    if not isinstance(transaction, Mapping):
        raise ValueError(f"expected a dictionary, got {transaction!r}")
    for key in _REQUIRED_KEYS:
        if key not in transaction:
            raise ValueError(f"missing key {key!r} in {transaction!r}")
    payer, amount, payees = (transaction[key] for key in _REQUIRED_KEYS)
    _check_name(payer)
    if type(amount) is not int or amount <= 0:
        raise ValueError(f"amount must be a positive integer: {amount!r}")
    if not isinstance(payees, (list, tuple)) or not payees:
        raise ValueError(f"payees must be a non-empty list: {payees!r}")

    balances[payer] = balances.get(payer, 0) + amount
    seen: Set[str] = set()
    for payee, share in zip(payees, _split(amount, len(payees))):
        _check_name(payee)
        if payee in seen:
            raise ValueError(f"payees must not repeat: {payees!r}")
        seen.add(payee)
        balances[payee] = balances.get(payee, 0) - share


def _check_name(name: Any) -> None:
    """Raise ValueError unless name is a non-empty string."""
    if not isinstance(name, str) or not name:
        raise ValueError(f"a name must be a non-empty string: {name!r}")


def _split(amount: int, count: int) -> List[int]:
    """Split amount into count integer shares that add up to amount."""
    share, remainder = divmod(amount, count)
    shares = [share] * count
    shares[0] += remainder
    return shares


def _pair_off(balances: Mapping[str, int]) -> List[Transaction]:
    """Settle balances that sum to zero by walking debtors and creditors."""
    debtors = [(person, -value) for person, value in balances.items() if value < 0]
    creditors = [(person, value) for person, value in balances.items() if value > 0]
    paybacks: List[Transaction] = []
    while debtors and creditors:
        debtor, debt = debtors.pop()
        creditor, credit = creditors.pop()
        amount = min(debt, credit)
        paybacks.append({"payer": debtor, "amount": amount, "payees": [creditor]})
        if debt > amount:
            debtors.append((debtor, debt - amount))
        if credit > amount:
            creditors.append((creditor, credit - amount))
    return paybacks


def _smallest_zero_sum_group(balances: Mapping[str, int]) -> Dict[str, int]:
    """Return the smallest non-empty group whose balances sum to zero."""
    for size in range(2, len(balances) + 1):
        for people in combinations(balances, size):
            if sum(balances[person] for person in people) == 0:
                return {person: balances[person] for person in people}
    raise ValueError("balances do not sum to zero")
