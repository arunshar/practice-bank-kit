"""Trade reconciliation: list the buys and sells that have no counterpart."""
from __future__ import annotations

import re
import sys
from collections import deque
from typing import Hashable, Iterable, NamedTuple, Sequence

BUY = "BUY"
SELL = "SELL"


class Trade(NamedTuple):
    """One record. The timestamp is in microseconds and the price is a decimal string."""

    trade_id: str
    timestamp: int
    symbol: str
    side: str
    quantity: int
    price: str


# ---------------------------------------------------------------- validation

# [0-9] matches the ten ASCII digits only. \d and str.isdigit accept more.
_PRICE = re.compile(r"([0-9]+)(?:\.([0-9]+))?")
_INTEGER = re.compile(r"[0-9]+")


def _check_token(name: str, value: str) -> None:
    """Raise ValueError unless value is a non-empty string without whitespace."""
    if not isinstance(value, str) or value.split() != [value]:
        raise ValueError(f"{name} must be a non-empty string without spaces, not {value!r}")


def _check_tolerance(tolerance: int) -> None:
    """type(x) is int also refuses True, False and floats."""
    if type(tolerance) is not int or tolerance < 0:
        raise ValueError(f"tolerance must be a non-negative integer, not {tolerance!r}")


def _check_trade(trade: Trade) -> None:
    """Check every field except the price, which normalize_price checks."""
    _check_token("trade_id", trade.trade_id)
    _check_token("symbol", trade.symbol)
    if trade.side not in (BUY, SELL):
        raise ValueError(f"side must be {BUY!r} or {SELL!r}, not {trade.side!r}")
    if type(trade.timestamp) is not int or trade.timestamp < 0:
        raise ValueError(f"timestamp must be a non-negative integer, not {trade.timestamp!r}")
    if type(trade.quantity) is not int or trade.quantity < 1:
        raise ValueError(f"quantity must be a positive integer, not {trade.quantity!r}")


# ------------------------------------------------------------------ matching

def _group_rows(trades: Sequence[Trade], tolerance: int,
                with_quantity: bool) -> Iterable[tuple[list[int], list[int]]]:
    """Validate everything, then give (buy rows, sell rows) per key, each oldest first."""
    _check_tolerance(tolerance)
    seen: set[str] = set()
    groups: dict[Hashable, tuple[list[int], list[int]]] = {}
    for row, trade in enumerate(trades):
        _check_trade(trade)
        if trade.trade_id in seen:
            raise ValueError(f"duplicate trade_id {trade.trade_id!r}")
        seen.add(trade.trade_id)
        price = normalize_price(trade.price)
        key = (trade.symbol, price, trade.quantity) if with_quantity else (trade.symbol, price)
        buys, sells = groups.setdefault(key, ([], []))
        (buys if trade.side == BUY else sells).append(row)
    for buys, sells in groups.values():
        # Rows were appended in input order and sort is stable, so equal timestamps
        # stay in input order.
        buys.sort(key=lambda row: trades[row].timestamp)
        sells.sort(key=lambda row: trades[row].timestamp)
    return groups.values()


def unmatched_trade_ids(trades: Sequence[Trade], tolerance: int) -> list[str]:
    """Return the ids of the trades that stay unmatched, in input order.

    A buy and a sell can match when symbol, quantity and price are equal and their timestamps
    differ by at most tolerance. A trade joins at most one match. Raise ValueError for a bad
    field, a duplicate id or a bad tolerance.
    """
    matched = [False] * len(trades)
    for buys, sells in _group_rows(trades, tolerance, with_quantity=True):
        i = j = 0
        while i < len(buys) and j < len(sells):
            gap = trades[sells[j]].timestamp - trades[buys[i]].timestamp
            if gap > tolerance:      # this buy is too old for every sell that is left
                i += 1
            elif gap < -tolerance:   # this sell is too old for every buy that is left
                j += 1
            else:
                matched[buys[i]] = matched[sells[j]] = True
                i += 1
                j += 1
    return [trade.trade_id for trade, done in zip(trades, matched) if not done]


def unfilled_quantities(trades: Sequence[Trade], tolerance: int) -> list[tuple[str, int]]:
    """Return (trade_id, open quantity) for each trade that is not fully matched, in input order.

    This is the partial fill version. Quantities may differ, and one trade may be matched
    against several trades of the other side. Raise ValueError as in unmatched_trade_ids.
    """
    left = [trade.quantity for trade in trades]
    for buys, sells in _group_rows(trades, tolerance, with_quantity=False):
        i = j = 0
        while i < len(buys) and j < len(sells):
            buy, sell = buys[i], sells[j]
            gap = trades[sell].timestamp - trades[buy].timestamp
            if gap > tolerance:
                i += 1
            elif gap < -tolerance:
                j += 1
            else:
                filled = min(left[buy], left[sell])
                left[buy] -= filled
                left[sell] -= filled
                if left[buy] == 0:
                    i += 1
                if left[sell] == 0:
                    j += 1
    return [(trade.trade_id, open_) for trade, open_ in zip(trades, left) if open_ > 0]


# ----------------------------------------------------------------- streaming

class _Waiting:
    """A trade that has arrived, plus a flag that says whether it is still open."""

    __slots__ = ("trade", "key", "open")

    def __init__(self, trade: Trade, key: Hashable) -> None:
        self.trade = trade
        self.key = key
        self.open = True


class StreamingReconciler:
    """Reconcile trades that arrive one at a time, in timestamp order."""

    def __init__(self, tolerance: int) -> None:
        _check_tolerance(tolerance)
        self._tolerance = tolerance
        self._clock = 0
        self._finished = False
        self._window: deque[_Waiting] = deque()             # recent arrivals, oldest first
        self._open: dict[Hashable, deque[_Waiting]] = {}    # open trades per key
        self._open_ids: set[str] = set()

    def add(self, trade: Trade) -> list[str]:
        """Return the ids that this arrival proves unmatched, oldest first.

        An id is reported once, by the first call whose timestamp is more than tolerance later
        than its own. Raise ValueError and change nothing if a field is bad, the timestamp goes
        backward, the id belongs to a trade that is still open, or finish was already called.
        """
        if self._finished:
            raise ValueError("the stream is finished")
        _check_trade(trade)
        key = (trade.symbol, normalize_price(trade.price), trade.quantity)
        if trade.timestamp < self._clock:
            raise ValueError(f"timestamp {trade.timestamp} is before {self._clock}")
        if trade.trade_id in self._open_ids:
            raise ValueError(f"trade_id {trade.trade_id!r} is still open")

        self._clock = trade.timestamp
        breaks = self._expire()
        waiting = self._open.get(key)
        # After expiry, all open trades of one key are on one side. Otherwise they
        # would have matched each other.
        if waiting and waiting[0].trade.side != trade.side:
            self._close(waiting[0])
        else:
            entry = _Waiting(trade, key)
            self._window.append(entry)
            self._open.setdefault(key, deque()).append(entry)
            self._open_ids.add(trade.trade_id)
        return breaks

    def finish(self) -> list[str]:
        """Return the ids that are still open, oldest first, and end the stream."""
        rest = [entry.trade.trade_id for entry in self._window if entry.open]
        self._window.clear()
        self._open.clear()
        self._open_ids.clear()
        self._finished = True
        return rest

    def _expire(self) -> list[str]:
        """Drop window entries that are too old, and return the ids of the open ones."""
        expired = []
        while self._window and self._clock - self._window[0].trade.timestamp > self._tolerance:
            entry = self._window.popleft()
            if entry.open:
                self._close(entry)
                expired.append(entry.trade.trade_id)
        return expired

    def _close(self, entry: _Waiting) -> None:
        """Remove an open trade, which is the oldest one of its key."""
        entry.open = False
        self._open_ids.discard(entry.trade.trade_id)
        queue = self._open[entry.key]
        queue.popleft()
        if not queue:
            del self._open[entry.key]   # keep no memory for idle keys


# --------------------------------------------------------------- text format

def _parse_integer(name: str, token: str) -> int:
    if _INTEGER.fullmatch(token) is None:   # int() alone would accept "1_000" and "+5"
        raise ValueError(f"{name} must use the digits 0 to 9 only, not {token!r}")
    return int(token)


def parse_trades(text: str) -> tuple[list[Trade], int]:
    """Return (trades, tolerance) read from the text format of the problem.

    Blank lines are ignored. Raise ValueError if the header is bad, a row does not have six
    fields, a number is malformed, or the number of rows differs from n.
    """
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or len(rows[0]) != 2:
        raise ValueError("the first line must be 'n tolerance'")
    count = _parse_integer("n", rows[0][0])
    tolerance = _parse_integer("tolerance", rows[0][1])
    if len(rows) - 1 != count:
        raise ValueError(f"expected {count} trades, found {len(rows) - 1}")
    trades = []
    for fields in rows[1:]:
        if len(fields) != 6:
            raise ValueError(f"a trade needs six fields, found {len(fields)}")
        trade_id, timestamp, symbol, side, quantity, price = fields
        trades.append(Trade(trade_id, _parse_integer("timestamp", timestamp), symbol, side,
                            _parse_integer("quantity", quantity), price))
    return trades, tolerance


def normalize_price(price: str) -> str:
    """Return the shortest spelling of the same amount.

    The result has no needless zeros and no needless point: "0400.00" gives "400" and
    "0.50" gives "0.5". Raise ValueError for a sign, an exponent, a comma, a missing digit
    on either side of the point, or anything else that is not a plain decimal.
    """
    match = _PRICE.fullmatch(price) if isinstance(price, str) else None
    if match is None:
        raise ValueError(f"price must be a plain non-negative decimal string, not {price!r}")
    whole = match.group(1).lstrip("0") or "0"
    fraction = (match.group(2) or "").rstrip("0")
    return f"{whole}.{fraction}" if fraction else whole


def reconcile_text(text: str) -> str:
    """Return the output line for one input text, without a newline at the end."""
    trades, tolerance = parse_trades(text)
    return " ".join(unmatched_trade_ids(trades, tolerance))


if __name__ == "__main__":
    print(reconcile_text(sys.stdin.read()))
