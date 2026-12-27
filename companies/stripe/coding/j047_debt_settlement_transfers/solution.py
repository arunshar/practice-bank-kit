"""Settle a list of payments among friends (bank entry j047)."""

from typing import Dict, List, Sequence, Tuple

Transfer = Tuple[int, int, int]

# Largest number of people with a nonzero balance that min_transfers and
# settlement_plan accept.
MAX_UNSETTLED_PEOPLE = 16


def min_transfers(transactions: Sequence[Sequence[int]]) -> int:
    """Return the smallest number of new transfers that settles everyone.

    Raise ValueError for a bad entry (see _net_balances) or when more than
    MAX_UNSETTLED_PEOPLE people have a nonzero balance.
    """
    values = list(_net_balances(transactions).values())
    _check_size(len(values))
    _, best = _group_table(values)
    return len(values) - best[-1]


def settlement_plan(transactions: Sequence[Sequence[int]]) -> List[Transfer]:
    """Return a shortest list of (payer, payee, amount) that settles everyone.

    Every amount is positive. Any shortest list is a correct answer. Raise
    ValueError in the same cases as min_transfers.
    """
    balances = _net_balances(transactions)
    people = list(balances)
    values = [balances[person] for person in people]
    _check_size(len(values))
    sums, best = _group_table(values)

    plan: List[Transfer] = []
    group: Dict[int, int] = {}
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
            plan.extend(_settle_in_order(group))
            group = {}
    return plan


def min_transfers_small_memory(transactions: Sequence[Sequence[int]]) -> int:
    """Return the same number as min_transfers.

    Raise ValueError in the same cases as min_transfers.
    """
    values = list(_net_balances(transactions).values())
    _check_size(len(values))
    # One group always works, so len(values) - 1 transfers are enough.
    best = max(len(values) - 1, 0)

    def search(start: int, used: int) -> None:
        nonlocal best
        while start < len(values) and values[start] == 0:
            start += 1
        if start == len(values):
            best = min(best, used)
            return
        # One transfer clears at most two people.
        unsettled = sum(1 for i in range(start, len(values)) if values[i] != 0)
        if used + (unsettled + 1) // 2 >= best:
            return
        debt = values[start]
        # An exact opposite is part of some best answer, so try nothing else.
        exact_exists = any(values[i] == -debt for i in range(start + 1, len(values)))
        for i in range(start + 1, len(values)):
            partner_value = values[i]
            if partner_value * debt >= 0:
                continue
            if exact_exists and partner_value != -debt:
                continue
            # An equal balance was already tried, and it leads to the same rest.
            if any(values[j] == partner_value for j in range(start + 1, i)):
                continue
            values[i] += debt
            search(start + 1, used + 1)
            values[i] = partner_value  # Undo before the next branch.

    search(0, 0)
    return best


def quick_settlement(transactions: Sequence[Sequence[int]]) -> List[Transfer]:
    """Return a valid list of (payer, payee, amount) for a group of any size.

    The list settles everyone and every amount is positive. It may be longer
    than the shortest list, but it holds fewer transfers than there are people
    with a nonzero balance. It is empty when nobody owes anything. Raise
    ValueError for a bad entry (see _net_balances).
    """
    return _settle_in_order(_net_balances(transactions))


def _net_balances(transactions: Sequence[Sequence[int]]) -> Dict[int, int]:
    """Return {person: balance} for every person whose balance is not zero.

    Each transaction is [giver, receiver, amount]. A positive balance means
    that the person is owed money, and a negative one means that they owe it.
    Raise ValueError when an entry is not a list or tuple of three integers,
    when a label is negative, or when an amount is not positive.
    """
    balances: Dict[int, int] = {}
    for entry in transactions:
        if not isinstance(entry, (list, tuple)) or len(entry) != 3:
            raise ValueError(f"expected [giver, receiver, amount], got {entry!r}")
        # bool is a subclass of int, so compare the exact type.
        if any(type(value) is not int for value in entry):
            raise ValueError(f"labels and amounts must be integers: {entry!r}")
        giver, receiver, amount = entry
        if giver < 0 or receiver < 0:
            raise ValueError(f"labels must be non-negative: {entry!r}")
        if amount <= 0:
            raise ValueError(f"amounts must be positive: {entry!r}")
        balances[giver] = balances.get(giver, 0) + amount
        balances[receiver] = balances.get(receiver, 0) - amount
    return {person: value for person, value in balances.items() if value != 0}


def _check_size(count: int) -> None:
    if count > MAX_UNSETTLED_PEOPLE:
        raise ValueError(
            f"{count} unsettled people, but the limit is {MAX_UNSETTLED_PEOPLE}"
        )


def _group_table(values: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Return (sums, best), both indexed by a bitmask of people.

    sums[mask] is the total balance of the subset. best[mask] is the largest
    number of zero-sum prefixes over all orders of the subset. For a zero-sum
    subset, this is the largest number of zero-sum groups it splits into.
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


def _settle_in_order(balances: Dict[int, int]) -> List[Transfer]:
    """Settle nonzero balances that sum to zero in at most len - 1 transfers."""
    debtors = [[person, -value] for person, value in balances.items() if value < 0]
    creditors = [[person, value] for person, value in balances.items() if value > 0]
    plan: List[Transfer] = []
    d = c = 0
    while d < len(debtors) and c < len(creditors):
        amount = min(debtors[d][1], creditors[c][1])
        plan.append((debtors[d][0], creditors[c][0], amount))
        debtors[d][1] -= amount
        creditors[c][1] -= amount
        # At least one side reaches zero, and the last transfer clears both.
        if debtors[d][1] == 0:
            d += 1
        if creditors[c][1] == 0:
            c += 1
    return plan
