"""Largest buy trades and largest sell trades from a trade file.

Parsing, validation, ranking and selection are kept in separate pieces, and
every money amount is an exact Decimal.
"""

from __future__ import annotations

import decimal
import heapq
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Generic, Iterable, List, NamedTuple, Tuple, TypeVar

BUY = "BUY"
SELL = "SELL"

BY_NOTIONAL = "notional"
BY_QUANTITY = "quantity"
BY_PRICE = "price"

_ASCII_DIGITS = frozenset("0123456789")

# The default Decimal context rounds every result to 28 significant digits.
# This context has far more room, and it raises decimal.Inexact if a result
# would still need rounding, so no amount is ever rounded without an error.
_EXACT = decimal.Context(
    prec=1000,
    traps=[decimal.Inexact, decimal.InvalidOperation, decimal.Overflow],
)


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


# ---------------------------------------------------------------- the record


@dataclass(frozen=True)
class Trade:
    """One executed trade. Raises ValueError when a field is invalid."""

    trade_id: str
    timestamp: int  # microseconds
    symbol: str
    side: str  # BUY or SELL
    quantity: int
    price: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.trade_id, str) or not self.trade_id:
            raise ValueError("trade_id must be a non-empty string")
        if not _is_int(self.timestamp) or self.timestamp < 0:
            raise ValueError("timestamp must be a non-negative integer")
        if not isinstance(self.symbol, str) or not self.symbol:
            raise ValueError("symbol must be a non-empty string")
        if not isinstance(self.side, str) or self.side not in (BUY, SELL):
            raise ValueError("side must be BUY or SELL")
        if not _is_int(self.quantity) or self.quantity <= 0:
            raise ValueError("quantity must be a positive integer")
        # A float is refused here, because its rounding error is already there.
        if not isinstance(self.price, Decimal) or not self.price.is_finite():
            raise ValueError("price must be a finite Decimal")
        if self.price.is_signed():
            raise ValueError("price must not be negative")

    @property
    def notional(self) -> Decimal:
        """Return the exact value of price times quantity."""
        return _EXACT.multiply(self.price, Decimal(self.quantity))


class TopTrades(NamedTuple):
    """The selected trades of each side, best first."""

    buys: List[Trade]
    sells: List[Trade]


# ------------------------------------------------------------------- parsing


def _parse_natural(text: str, field: str) -> int:
    # int() would also accept "+5", "1_000" and non-ASCII digits.
    if not text or not _ASCII_DIGITS.issuperset(text):
        raise ValueError(f"{field} must contain only the digits 0 to 9")
    return int(text)


def _parse_price(text: str) -> Decimal:
    # Decimal() would also accept "NaN", "1e5", "-1" and non-ASCII digits.
    whole, dot, fraction = text.partition(".")
    if not whole or not _ASCII_DIGITS.issuperset(whole):
        raise ValueError("price must be a plain decimal number")
    if dot and (not fraction or not _ASCII_DIGITS.issuperset(fraction)):
        raise ValueError("price must have digits after the point")
    return Decimal(text)  # building from a string is exact


def parse_trade(line: str) -> Trade:
    """Return the Trade described by one line of six fields."""
    fields = line.split()
    if len(fields) != 6:
        raise ValueError(f"expected 6 fields, got {len(fields)}")
    trade_id, timestamp, symbol, side, quantity, price = fields
    return Trade(
        trade_id=trade_id,
        timestamp=_parse_natural(timestamp, "timestamp"),
        symbol=symbol,
        side=side,
        quantity=_parse_natural(quantity, "quantity"),
        price=_parse_price(price),
    )


def _parse_numbered(lines: Iterable[str]) -> Iterable[Tuple[int, Trade]]:
    """Yield (line number, trade), and name the line in every error."""
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            trade = parse_trade(line)
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
        yield number, trade


def parse_trades(lines: Iterable[str]) -> List[Trade]:
    """Return the trades in input order, skipping blank lines."""
    trades: List[Trade] = []
    seen = set()
    for number, trade in _parse_numbered(lines):
        if trade.trade_id in seen:
            raise ValueError(f"line {number}: duplicate id {trade.trade_id}")
        seen.add(trade.trade_id)
        trades.append(trade)
    return trades


# ------------------------------------------------------------------- ranking

# A rank key is a tuple in which the SMALLER tuple is the better item.
RankKey = Tuple[Decimal, int, str]


def _rank_key(amount: Decimal, timestamp: int, item_id: str) -> RankKey:
    # copy_negate only flips the sign. The unary minus would round the amount
    # to the 28 digits of the default context.
    return (amount.copy_negate(), timestamp, item_id)


def _check_rank_by(rank_by: object) -> None:
    if rank_by not in (BY_NOTIONAL, BY_QUANTITY, BY_PRICE):
        raise ValueError("rank_by must be notional, quantity or price")


def _trade_key(trade: Trade, rank_by: str) -> RankKey:
    if rank_by == BY_NOTIONAL:
        amount = trade.notional
    elif rank_by == BY_QUANTITY:
        amount = Decimal(trade.quantity)
    else:
        amount = trade.price
    return _rank_key(amount, trade.timestamp, trade.trade_id)


# ----------------------------------------------------------------- selection

Item = TypeVar("Item")


class _Entry(Generic[Item]):
    """Heap entry with reversed order, so that heap[0] is the WORST kept item."""

    __slots__ = ("key", "item")

    def __init__(self, key: RankKey, item: Item) -> None:
        self.key = key
        self.item = item

    def __lt__(self, other: "_Entry[Item]") -> bool:
        return self.key > other.key


class _BoundedTop(Generic[Item]):
    """Keeps the k best items seen so far. It knows nothing about trades."""

    def __init__(self, k: int) -> None:
        if not _is_int(k) or k < 0:
            raise ValueError("k must be a non-negative integer")
        self._k = k
        self._heap: List[_Entry[Item]] = []

    def offer(self, key: RankKey, item: Item) -> None:
        if len(self._heap) < self._k:
            heapq.heappush(self._heap, _Entry(key, item))
        elif self._heap and key < self._heap[0].key:
            # The new item beats the worst kept one, so it takes its place.
            heapq.heapreplace(self._heap, _Entry(key, item))

    def best_first(self) -> List[Item]:
        return [e.item for e in sorted(self._heap, key=lambda e: e.key)]


def top_trades(
    trades: Iterable[Trade], k: int = 10, rank_by: str = BY_NOTIONAL
) -> TopTrades:
    """Return the k best buy trades and the k best sell trades, best first."""
    tracker = TopTradeTracker(k, rank_by)
    for trade in trades:
        tracker.add(trade)
    return tracker.top()


class TopTradeTracker:
    """Variant 1: trades arrive one at a time and the answer can be read at any moment."""

    def __init__(self, k: int = 10, rank_by: str = BY_NOTIONAL) -> None:
        _check_rank_by(rank_by)
        self._rank_by = rank_by
        self._tops: Dict[str, _BoundedTop[Trade]] = {
            BUY: _BoundedTop(k),
            SELL: _BoundedTop(k),
        }

    def add(self, trade: Trade) -> None:
        """Record one more trade."""
        self._tops[trade.side].offer(_trade_key(trade, self._rank_by), trade)

    def top(self) -> TopTrades:
        """Return the best trades of each side among those added so far."""
        return TopTrades(
            self._tops[BUY].best_first(), self._tops[SELL].best_first()
        )


# ------------------------------------------------------ variant 3: many files


def combine_top_trades(
    parts: Iterable[TopTrades], k: int = 10, rank_by: str = BY_NOTIONAL
) -> TopTrades:
    """Variant 3: Return the overall result from the results of separate files."""
    tracker = TopTradeTracker(k, rank_by)
    seen = set()
    for part in parts:
        for trade in part.buys + part.sells:
            if trade.trade_id in seen:
                raise ValueError(f"id {trade.trade_id} is in two parts")
            seen.add(trade.trade_id)
            tracker.add(trade)
    return tracker.top()


# --------------------------------------------------- variant 4: partial fills


@dataclass(frozen=True)
class OrderTotal:
    """All fills of one order added together."""

    order_id: str
    symbol: str
    side: str
    first_timestamp: int
    quantity: int
    notional: Decimal


class TopOrders(NamedTuple):
    """The selected orders of each side, best first."""

    buys: List[OrderTotal]
    sells: List[OrderTotal]


def parse_fills(lines: Iterable[str]) -> List[Trade]:
    """Return the fills in input order, where an id may appear many times."""
    return [trade for _, trade in _parse_numbered(lines)]


def top_orders(fills: Iterable[Trade], k: int = 10) -> TopOrders:
    """Variant 4: Return the k largest orders per side by total notional, best first."""
    tops: Dict[str, _BoundedTop[OrderTotal]] = {
        BUY: _BoundedTop(k),
        SELL: _BoundedTop(k),
    }
    # A total is final only after the last fill, so every order is kept here.
    totals: Dict[str, OrderTotal] = {}
    for fill in fills:
        old = totals.get(fill.trade_id)
        if old is None:
            totals[fill.trade_id] = OrderTotal(
                fill.trade_id, fill.symbol, fill.side,
                fill.timestamp, fill.quantity, fill.notional,
            )
            continue
        if (old.symbol, old.side) != (fill.symbol, fill.side):
            raise ValueError(f"fills of {fill.trade_id} disagree")
        totals[fill.trade_id] = OrderTotal(
            old.order_id, old.symbol, old.side,
            min(old.first_timestamp, fill.timestamp),
            old.quantity + fill.quantity,
            _EXACT.add(old.notional, fill.notional),
        )
    for order in totals.values():
        key = _rank_key(order.notional, order.first_timestamp, order.order_id)
        tops[order.side].offer(key, order)
    return TopOrders(tops[BUY].best_first(), tops[SELL].best_first())


if __name__ == "__main__":
    import sys

    result = top_trades(parse_trades(sys.stdin))
    for name, chosen in (("BUY", result.buys), ("SELL", result.sells)):
        for rank, t in enumerate(chosen, start=1):
            print(name, rank, t.trade_id, t.symbol, t.quantity, t.price, t.notional)
