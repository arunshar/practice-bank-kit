"""Settle shared bills in a group (bank entry i002)."""

from typing import Any, Dict, List, Mapping, Sequence, Tuple

# A bill or a payback: {"payer": str, "amount": int, "payees": [str, ...]}.
Transaction = Dict[str, Any]

# Largest number of people with a nonzero balance that settle_minimum accepts.
MAX_UNSETTLED_PEOPLE = 16


def net_balances(transactions: Sequence[Mapping[str, Any]]) -> Dict[str, int]:
    """Return {person: balance} for everyone named in the transactions.

    A positive balance means that the group owes the person money. When an
    amount does not divide evenly, the first (amount % number of payees)
    payees each pay one unit more. Raise ValueError for a bad transaction.
    """
    balances: Dict[str, int] = {}
    for transaction in transactions:
        _apply(balances, transaction)
    return balances


def settle(transactions: Sequence[Mapping[str, Any]]) -> List[Transaction]:
    """Return any list of paybacks that brings every balance to zero.

    Each payback is {"payer": str, "amount": int, "payees": [str]} with a
    positive amount and one payee other than the payer. Return [] when nobody
    owes anything. Raise ValueError for a bad transaction.
    """
    return _match(net_balances(transactions))


def settle_minimum(transactions: Sequence[Mapping[str, Any]]) -> List[Transaction]:
    """Return a list of paybacks with the smallest possible length.

    The paybacks have the same shape as in settle, and any shortest list is
    correct. Raise ValueError for a bad transaction, or when more than
    MAX_UNSETTLED_PEOPLE people have a nonzero balance.
    """
    balances = {p: v for p, v in net_balances(transactions).items() if v != 0}
    if len(balances) > MAX_UNSETTLED_PEOPLE:
        raise ValueError(
            f"{len(balances)} unsettled people, limit is {MAX_UNSETTLED_PEOPLE}"
        )
    people = list(balances)
    values = [balances[person] for person in people]
    sums, best = _group_table(values)

    paybacks: List[Transaction] = []
    group: Dict[str, int] = {}
    mask = len(best) - 1
    while mask:
        closes_group = 1 if sums[mask] == 0 else 0
        # Undo one step of the table: find a person whose removal explains
        # the stored value of this subset.
        for i, person in enumerate(people):
            bit = 1 << i
            if mask & bit and best[mask ^ bit] + closes_group == best[mask]:
                group[person] = values[i]
                mask ^= bit
                break
        # The people removed since the last zero-sum subset form one group.
        if sums[mask] == 0:
            paybacks.extend(_match(group))
            group = {}
    return paybacks


class ExpenseGroup:
    """A group that records bills over time and can be settled at any point."""

    def __init__(self) -> None:
        """Start a group with no people and no bills."""
        self._balances: Dict[str, int] = {}

    def record(self, payer: str, amount: int, payees: Sequence[str]) -> None:
        """Add one bill, or one payback that was really paid.

        Use the same rules as net_balances. Raise ValueError for bad input
        and leave the group unchanged in that case.
        """
        _apply(self._balances, {"payer": payer, "amount": amount, "payees": payees})

    def balances(self) -> Dict[str, int]:
        """Return {person: balance} for everyone named so far.

        Changing the returned dictionary does not change the group.
        """
        return dict(self._balances)

    def settle(self) -> List[Transaction]:
        """Return paybacks that would settle the group now.

        The paybacks have the same shape as in the function settle. This call
        does not record them, so the balances stay the same.
        """
        return _match(self._balances)


def _apply(balances: Dict[str, int], transaction: Mapping[str, Any]) -> None:
    """Validate one transaction completely, then add it to balances."""
    payer, amount, payees = _parse(transaction)
    balances[payer] = balances.get(payer, 0) + amount
    share, extra = divmod(amount, len(payees))
    for position, payee in enumerate(payees):
        owed = share + (1 if position < extra else 0)
        balances[payee] = balances.get(payee, 0) - owed


def _parse(transaction: Mapping[str, Any]) -> Tuple[str, int, Sequence[str]]:
    """Return (payer, amount, payees), or raise ValueError."""
    if not isinstance(transaction, Mapping):
        raise ValueError(f"expected a dictionary, got {transaction!r}")
    for key in ("payer", "amount", "payees"):
        if key not in transaction:
            raise ValueError(f"missing key {key!r} in {transaction!r}")
    payer, amount, payees = (transaction[k] for k in ("payer", "amount", "payees"))
    # bool is a subclass of int, so compare the exact type.
    if type(amount) is not int or amount <= 0:
        raise ValueError(f"amount must be a positive integer: {amount!r}")
    # A bare string would otherwise be read as a list of one-letter names.
    if not isinstance(payees, (list, tuple)) or not payees:
        raise ValueError(f"payees must be a non-empty list: {payees!r}")
    for name in (payer, *payees):
        if not isinstance(name, str) or not name:
            raise ValueError(f"a name must be a non-empty string: {name!r}")
    if len(set(payees)) != len(payees):
        raise ValueError(f"payees must not repeat: {payees!r}")
    return payer, amount, payees


def _match(balances: Mapping[str, int]) -> List[Transaction]:
    """Settle balances that sum to zero by walking debtors and creditors."""
    debtors = [[person, -value] for person, value in balances.items() if value < 0]
    creditors = [[person, value] for person, value in balances.items() if value > 0]
    paybacks: List[Transaction] = []
    d = c = 0
    while d < len(debtors) and c < len(creditors):
        amount = min(debtors[d][1], creditors[c][1])
        paybacks.append(
            {"payer": debtors[d][0], "amount": amount, "payees": [creditors[c][0]]}
        )
        debtors[d][1] -= amount
        creditors[c][1] -= amount
        # At least one side reaches zero, and the last payback clears both.
        if debtors[d][1] == 0:
            d += 1
        if creditors[c][1] == 0:
            c += 1
    return paybacks


def _group_table(values: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Return (sums, best), both indexed by a bitmask of people.

    sums[mask] is the total balance of the subset. best[mask] is the largest
    number of non-empty zero-sum prefixes over all orders of the subset. For a
    zero-sum subset, this is the largest number of zero-sum groups in a split.
    """
    size = 1 << len(values)
    sums = [0] * size
    best = [0] * size
    for mask in range(1, size):
        low = mask & -mask
        sums[mask] = sums[mask ^ low] + values[low.bit_length() - 1]
        most = 0
        rest = mask
        while rest:  # Try each member as the last person in the order.
            bit = rest & -rest
            rest ^= bit
            if best[mask ^ bit] > most:
                most = best[mask ^ bit]
        best[mask] = most + (1 if sums[mask] == 0 else 0)
    return sums, best
