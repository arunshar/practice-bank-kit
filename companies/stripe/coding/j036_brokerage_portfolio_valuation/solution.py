"""j036: Brokerage portfolio valuation.

All money is in whole cents and all share counts are whole numbers.
"""

from __future__ import annotations

from collections import deque
from typing import Mapping, NamedTuple, Sequence


class Transaction(NamedTuple):
    """One trade. side is "buy" or "sell", and price is cents per share."""

    side: str
    symbol: str
    price: int
    quantity: int
    day: int


class Valuation(NamedTuple):
    """total and cash in cents, and the value in cents of each open position."""

    total: int
    cash: int
    holdings: dict[str, int]


class CheckedValuation(NamedTuple):
    """A valuation plus the increasing 0-based positions of refused trades."""

    total: int
    cash: int
    holdings: dict[str, int]
    rejected: list[int]


class Gain(NamedTuple):
    """Profit in cents on shares already sold, and on shares still held."""

    realized: int
    unrealized: int


def _check_int(value: object, name: str, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}: {value!r}")


def _check_symbol(symbol: object) -> None:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(f"symbol must be a non-blank string: {symbol!r}")


def _check_transactions(transactions: Sequence[Transaction]) -> None:
    """Check the shape of every row and the order of the days."""
    previous_day = 0
    for position, trade in enumerate(transactions):
        if trade.side not in ("buy", "sell"):
            raise ValueError(f"unknown side at position {position}: {trade.side!r}")
        _check_symbol(trade.symbol)
        _check_int(trade.price, "price", 1)
        _check_int(trade.quantity, "quantity", 1)
        _check_int(trade.day, "day", 0)
        if trade.day < previous_day:
            raise ValueError(f"day goes backwards at position {position}")
        previous_day = trade.day


def _replay(
    initial_cash: int, transactions: Sequence[Transaction]
) -> tuple[int, dict[str, int], list[int]]:
    """Return cash, open share counts, and the positions that did not fit."""
    _check_int(initial_cash, "initial_cash", 0)
    _check_transactions(transactions)
    cash = initial_cash
    shares: dict[str, int] = {}
    rejected: list[int] = []
    for position, trade in enumerate(transactions):
        held = shares.get(trade.symbol, 0)
        amount = trade.price * trade.quantity
        if trade.side == "buy":
            if amount > cash:
                rejected.append(position)
                continue
            cash -= amount
            shares[trade.symbol] = held + trade.quantity
        else:
            if trade.quantity > held:
                rejected.append(position)
                continue
            cash += amount
            if held == trade.quantity:
                del shares[trade.symbol]  # A closed position leaves the report.
            else:
                shares[trade.symbol] = held - trade.quantity
    return cash, shares, rejected


def _replay_strict(
    initial_cash: int, transactions: Sequence[Transaction]
) -> tuple[int, dict[str, int]]:
    cash, shares, rejected = _replay(initial_cash, transactions)
    if rejected:
        raise ValueError(f"trade at position {rejected[0]} exceeds the cash or shares")
    return cash, shares


def _price_holdings(
    shares: Mapping[str, int], current_prices: Mapping[str, int]
) -> dict[str, int]:
    for symbol, price in current_prices.items():
        _check_symbol(symbol)
        _check_int(price, "current price", 0)
    missing = sorted(symbol for symbol in shares if symbol not in current_prices)
    if missing:
        raise ValueError(f"no current price for held symbols: {missing}")
    return {symbol: count * current_prices[symbol] for symbol, count in shares.items()}


def value_portfolio(
    initial_cash: int,
    transactions: Sequence[Transaction],
    current_prices: Mapping[str, int],
) -> Valuation:
    """Return the total value, the cash, and the value of each open position.

    Raise ValueError for a malformed input, for a buy that costs more than the
    cash at that moment, for a sell of more shares than are held at that
    moment, and for an open position that has no current price.
    """
    cash, shares = _replay_strict(initial_cash, transactions)
    holdings = _price_holdings(shares, current_prices)
    return Valuation(cash + sum(holdings.values()), cash, holdings)


def value_with_rejections(
    initial_cash: int,
    transactions: Sequence[Transaction],
    current_prices: Mapping[str, int],
) -> CheckedValuation:
    """Return the valuation when a trade that does not fit is refused.

    A refused trade changes nothing, and the next one is then handled. Raise
    ValueError for a malformed input or an open position with no current price.
    """
    cash, shares, rejected = _replay(initial_cash, transactions)
    holdings = _price_holdings(shares, current_prices)
    return CheckedValuation(cash + sum(holdings.values()), cash, holdings, rejected)


def total_on_days(
    initial_cash: int,
    transactions: Sequence[Transaction],
    price_history: Mapping[str, Sequence[tuple[int, int]]],
    days: Sequence[int],
) -> list[int]:
    """Return the total account value at the end of each requested day.

    price_history maps a symbol to (day, price) pairs with increasing days. A
    price holds until the next pair. The answers follow the order of days.
    Raise ValueError for a malformed input, for a trade that does not fit, and
    for a requested day on which a held symbol has no price yet.
    """
    _replay_strict(initial_cash, transactions)  # Validates the whole list.
    price_events: list[tuple[int, str, int]] = []
    for symbol, points in price_history.items():
        _check_symbol(symbol)
        last_day = -1
        for day, price in points:
            _check_int(day, "price day", 0)
            _check_int(price, "price", 0)
            if day <= last_day:
                raise ValueError(f"price days must increase for {symbol!r}")
            last_day = day
            price_events.append((day, symbol, price))
    price_events.sort()
    for day in days:
        _check_int(day, "requested day", 0)

    cash = initial_cash
    market_value = 0  # Sum of shares * latest price over the priced symbols.
    shares: dict[str, int] = {}
    latest: dict[str, int] = {}
    unpriced: set[str] = set()  # Symbols that are held but have no price yet.
    next_trade = next_price = 0
    answers = [0] * len(days)

    for index in sorted(range(len(days)), key=lambda i: days[i]):
        day = days[index]
        while next_trade < len(transactions) and transactions[next_trade].day <= day:
            trade = transactions[next_trade]
            next_trade += 1
            change = trade.quantity if trade.side == "buy" else -trade.quantity
            cash -= change * trade.price
            shares[trade.symbol] = shares.get(trade.symbol, 0) + change
            if trade.symbol in latest:
                market_value += change * latest[trade.symbol]
            elif shares[trade.symbol]:
                unpriced.add(trade.symbol)
            else:
                unpriced.discard(trade.symbol)
        while next_price < len(price_events) and price_events[next_price][0] <= day:
            _, symbol, price = price_events[next_price]
            next_price += 1
            market_value += shares.get(symbol, 0) * (price - latest.get(symbol, 0))
            latest[symbol] = price
            unpriced.discard(symbol)
        if unpriced:
            raise ValueError(f"no price by day {day} for {sorted(unpriced)}")
        answers[index] = cash + market_value
    return answers


def position_gains(
    initial_cash: int,
    transactions: Sequence[Transaction],
    current_prices: Mapping[str, int],
) -> dict[str, Gain]:
    """Return the gain of every traded symbol when the oldest shares sell first.

    A symbol with no shares left has an unrealized gain of 0. Raise ValueError
    in the same cases as value_portfolio.
    """
    _, shares = _replay_strict(initial_cash, transactions)
    _price_holdings(shares, current_prices)  # Checks the prices.
    lots: dict[str, deque[list[int]]] = {}  # Each lot is [shares left, buy price].
    realized: dict[str, int] = {}
    for trade in transactions:
        queue = lots.setdefault(trade.symbol, deque())
        realized.setdefault(trade.symbol, 0)
        if trade.side == "buy":
            queue.append([trade.quantity, trade.price])
            continue
        remaining = trade.quantity
        while remaining:
            lot = queue[0]
            used = min(remaining, lot[0])
            realized[trade.symbol] += used * (trade.price - lot[1])
            lot[0] -= used
            remaining -= used
            if lot[0] == 0:
                queue.popleft()
    return {
        symbol: Gain(
            realized[symbol],
            sum(count * (current_prices[symbol] - paid) for count, paid in queue),
        )
        for symbol, queue in lots.items()
    }
