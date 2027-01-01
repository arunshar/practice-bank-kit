"""j036: Brokerage portfolio valuation.

All money and all share counts are whole numbers.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Mapping, NamedTuple, Sequence


class Valuation(NamedTuple):
    """The whole account value, the cash, and the value of each open position."""

    total_value: int
    cash_balance: int
    holdings: dict[str, int]


class CheckedValuation(NamedTuple):
    """A valuation plus the increasing 0-based positions of refused trades."""

    total_value: int
    cash_balance: int
    holdings: dict[str, int]
    rejected: list[int]


class Gain(NamedTuple):
    """Profit on shares already sold, and on shares still held."""

    realized: int
    unrealized: int


class _Trade(NamedTuple):
    symbol: str
    is_buy: bool
    price: int
    quantity: int
    day: int


def _check_int(value: object, name: str, minimum: int) -> int:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}: {value!r}")
    return value


def _check_symbol(symbol: object) -> str:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(f"symbol must be a non-blank string: {symbol!r}")
    return symbol


def _field(record: object, key: str, where: str) -> Any:
    if not isinstance(record, Mapping):
        raise ValueError(f"{where} must be a dictionary: {record!r}")
    if key not in record:
        raise ValueError(f"{where} has no {key!r}")
    return record[key]


def _read_account(account: Mapping[str, Any]) -> tuple[int, list[_Trade]]:
    """Check the account once, and return the starting cash and typed trades."""
    cash = _check_int(_field(account, "initial_balance", "account"), "initial_balance", 0)
    rows = _field(account, "transactions", "account")
    if not isinstance(rows, (list, tuple)):
        raise ValueError("transactions must be a list")
    trades: list[_Trade] = []
    previous_day = 0
    for position, row in enumerate(rows):
        where = f"transaction {position}"
        kind = _field(row, "type", where)
        if not isinstance(kind, str) or kind not in ("buy", "sell"):
            raise ValueError(f"{where} has an unknown type: {kind!r}")
        trade = _Trade(
            _check_symbol(_field(row, "symbol", where)),
            kind == "buy",
            _check_int(_field(row, "price", where), "price", 1),
            _check_int(_field(row, "quantity", where), "quantity", 1),
            _check_int(_field(row, "day", where), "day", 0),
        )
        if trade.day < previous_day:
            raise ValueError(f"the day goes backwards at {where}")
        previous_day = trade.day
        trades.append(trade)
    return cash, trades


def _replay(cash: int, trades: Sequence[_Trade]) -> tuple[int, dict[str, int], list[int]]:
    """Return cash, open share counts, and the positions that did not fit."""
    shares: dict[str, int] = {}
    rejected: list[int] = []
    for position, trade in enumerate(trades):
        held = shares.get(trade.symbol, 0)
        amount = trade.price * trade.quantity
        if trade.is_buy:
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


def _replay_strict(cash: int, trades: Sequence[_Trade]) -> tuple[int, dict[str, int]]:
    cash, shares, rejected = _replay(cash, trades)
    if rejected:
        raise ValueError(f"transaction {rejected[0]} exceeds the cash or the shares")
    return cash, shares


def _price_holdings(
    shares: Mapping[str, int], current_price: Mapping[str, int]
) -> dict[str, int]:
    if not isinstance(current_price, Mapping):
        raise ValueError("current_price must be a dictionary")
    for symbol, price in current_price.items():
        _check_symbol(symbol)
        _check_int(price, "current price", 0)
    for symbol in shares:
        if symbol not in current_price:
            raise ValueError(f"no current price for the held symbol {symbol!r}")
    return {symbol: count * current_price[symbol] for symbol, count in shares.items()}


def value_portfolio(
    account: Mapping[str, Any], current_price: Mapping[str, int]
) -> Valuation:
    """Return the total value, the cash balance, and the value of each held stock.

    Raise ValueError for a malformed input, for a buy that costs more than the
    cash at that moment, for a sell of more shares than are held at that
    moment, and for a held stock that has no current price.
    """
    cash, shares = _replay_strict(*_read_account(account))
    holdings = _price_holdings(shares, current_price)
    return Valuation(cash + sum(holdings.values()), cash, holdings)


def value_with_rejections(
    account: Mapping[str, Any], current_price: Mapping[str, int]
) -> CheckedValuation:
    """Variant 1: Return the valuation when a trade that does not fit is refused.

    A refused trade changes nothing, and the next one is then handled. Raise
    ValueError for a malformed input or a held stock with no current price.
    """
    cash, shares, rejected = _replay(*_read_account(account))
    holdings = _price_holdings(shares, current_price)
    return CheckedValuation(cash + sum(holdings.values()), cash, holdings, rejected)


def total_on_days(
    account: Mapping[str, Any],
    price_history: Mapping[str, Sequence[tuple[int, int]]],
    days: Sequence[int],
) -> list[int]:
    """Variant 2: Return the total account value at the end of each requested day.

    price_history maps a symbol to (day, price) pairs with increasing days. A
    price holds until the next pair. The answers follow the order of days.
    Raise ValueError for a malformed input, for a trade that does not fit, and
    for a requested day on which a held symbol has no price yet.
    """
    cash, trades = _read_account(account)
    _replay_strict(cash, trades)  # Checks that every trade fits.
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

    market_value = 0  # Sum of shares * latest price over the priced symbols.
    shares: dict[str, int] = {}
    latest: dict[str, int] = {}
    unpriced: set[str] = set()  # Symbols that are held but have no price yet.
    next_trade = next_price = 0
    answers = [0] * len(days)

    for index in sorted(range(len(days)), key=lambda i: days[i]):
        day = days[index]
        while next_trade < len(trades) and trades[next_trade].day <= day:
            trade = trades[next_trade]
            next_trade += 1
            change = trade.quantity if trade.is_buy else -trade.quantity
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
            raise ValueError(f"no price by day {day} for {min(unpriced)!r}")
        answers[index] = cash + market_value
    return answers


def position_gains(
    account: Mapping[str, Any], current_price: Mapping[str, int]
) -> dict[str, Gain]:
    """Variant 3: Return the gain of every traded symbol when the oldest shares sell first.

    A symbol with no shares left has an unrealized gain of 0. Raise ValueError
    in the same cases as value_portfolio.
    """
    cash, trades = _read_account(account)
    _, shares = _replay_strict(cash, trades)
    _price_holdings(shares, current_price)  # Checks the prices.
    lots: dict[str, deque[list[int]]] = {}  # Each lot is [shares left, buy price].
    realized: dict[str, int] = {}
    for trade in trades:
        queue = lots.setdefault(trade.symbol, deque())
        realized.setdefault(trade.symbol, 0)
        if trade.is_buy:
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
            sum(count * (current_price[symbol] - paid) for count, paid in queue),
        )
        for symbol, queue in lots.items()
    }
