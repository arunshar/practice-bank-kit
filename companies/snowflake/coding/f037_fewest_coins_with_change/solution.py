"""Fewest coins exchanged when change is allowed (f037)."""

from __future__ import annotations

from collections import deque
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

# The six coin values, from the smallest to the largest.
COIN_VALUES = (1, 5, 10, 50, 100, 200)


def _require_int(number: object, minimum: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(number, bool) or not isinstance(number, int) or number < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}: {number!r}")


def min_coins_exchanged(n: int) -> int:
    """Return the fewest coins that change hands when the net payment is n.

    Coins handed over and coins handed back both count. Raise ValueError when
    n is not an integer of at least 0.
    """
    _require_int(n, 0, "n")
    # Work from the smallest coin up. `units` counts how many of the current coin
    # fit in n. The smaller coins must leave either `units` or `units + 1` of the
    # current coin to settle, and we keep the fewest smaller coins for each case.
    units = n
    exact = 0  # `units` are left. No smaller coin exists yet, so this costs 0.
    extra = 1  # `units + 1` are left, by overpaying one 1 and getting it back.
    for value, larger in zip(COIN_VALUES, COIN_VALUES[1:]):
        ratio = larger // value
        units, digit = divmod(units, ratio)
        # Either pay the leftover coins, or round up to the next larger coin and
        # take change. An `extra` unit makes the leftover one coin bigger.
        exact, extra = (
            min(exact + digit, extra + digit + 1),
            min(exact + ratio - digit, extra + ratio - digit - 1),
        )
    # No larger coin exists, so the rest is paid in the largest coin.
    return min(exact + units, extra + units + 1)


def exchange_plan(n: int) -> Tuple[Dict[int, int], Dict[int, int]]:
    """Return (paid, returned), an exchange with the fewest coins for n.

    Each part maps a coin value to its count, lists only the coins that are
    used, and goes from the largest value to the smallest. When several
    exchanges tie, return the one that hands over the least money. Raise
    ValueError when n is not an integer of at least 0.
    """
    _require_int(n, 0, "n")
    # units left -> (coins so far, money paid so far, signed count per coin).
    # A negative count means coins that come back. At most two keys exist.
    State = Tuple[int, int, Tuple[int, ...]]
    states: Dict[int, State] = {n: (0, 0, ())}
    for value, larger in zip(COIN_VALUES, COIN_VALUES[1:]):
        ratio = larger // value
        following: Dict[int, State] = {}
        for units, (coins, paid, counts) in states.items():
            quotient, digit = divmod(units, ratio)
            moves = [(quotient, digit)]
            if digit:
                moves.append((quotient + 1, digit - ratio))
            for left, count in moves:
                candidate = (
                    coins + abs(count),
                    paid + max(count, 0) * value,
                    counts + (count,),
                )
                if left not in following or candidate < following[left]:
                    following[left] = candidate
        states = following

    largest = COIN_VALUES[-1]
    _, _, best = min(
        (coins + units, paid + units * largest, counts + (units,))
        for units, (coins, paid, counts) in states.items()
    )
    signed = list(zip(COIN_VALUES, best))[::-1]
    return (
        {value: count for value, count in signed if count > 0},
        {value: -count for value, count in signed if count < 0},
    )


def min_coins_exchanged_any(n: int, coins: Iterable[int]) -> Optional[int]:
    """Return the fewest coins that change hands for n, or None.

    Both sides hold any number of each value in coins. None means that no
    exchange settles n exactly. Raise ValueError when n is not an integer of
    at least 0 or when a coin is not an integer of at least 1.
    """
    _require_int(n, 0, "n")
    choices = list(coins)
    for value in choices:
        _require_int(value, 1, "coin")
    if n == 0:
        return 0
    if not choices:
        return None
    choices = sorted(set(choices))

    # Any exchange can be ordered so that its running total stays in this window.
    low = min(0, n + 1 - choices[-1])
    high = n + choices[-1]
    distance: List[int] = [-1] * (high - low + 1)
    distance[-low] = 0
    queue = deque([0])
    while queue:
        total = queue.popleft()
        steps = distance[total - low] + 1
        for value in choices:
            for reached in (total + value, total - value):
                if low <= reached <= high and distance[reached - low] < 0:
                    if reached == n:
                        return steps
                    distance[reached - low] = steps
                    queue.append(reached)
    return None


def min_coins_exchanged_wallet(n: int, wallet: Mapping[int, int]) -> Optional[int]:
    """Return the fewest coins that change hands for n, or None.

    wallet maps a value from COIN_VALUES to the number of coins that the payer
    holds. The other side has any number of each coin. None means that the
    payer cannot cover n. Raise ValueError when n or a count is not an integer
    of at least 0, or when a wallet key is not one of COIN_VALUES.
    """
    _require_int(n, 0, "n")
    for value, count in wallet.items():
        _require_int(value, 1, "coin")
        if value not in COIN_VALUES:
            raise ValueError(f"unknown coin: {value!r}")
        _require_int(count, 0, "count")

    best: Optional[int] = None
    # Change of one largest coin or more never helps (see solution.md).
    for change in range(COIN_VALUES[-1]):
        left, coins = n + change, 0
        for value in reversed(COIN_VALUES):
            used = min(left // value, wallet.get(value, 0))
            left -= used * value
            coins += used
        if left:
            continue  # The wallet cannot hand over exactly n + change.
        rest = change
        for value in reversed(COIN_VALUES):
            used, rest = divmod(rest, value)
            coins += used
        if best is None or coins < best:
            best = coins
    return best
