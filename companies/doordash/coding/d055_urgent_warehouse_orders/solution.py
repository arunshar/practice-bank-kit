"""Choose which warehouse orders to pack first, from courier arrival times."""
from __future__ import annotations

import heapq
import sys
import threading
import time
from concurrent.futures import FIRST_COMPLETED, Executor, Future, wait
from dataclasses import dataclass
from typing import Any, Callable, Iterable, Optional, Sequence

FAILED_ETA = -1
MAX_ETA = 1_000_000
MAX_ORDERS = 100_000
_ASCII_DIGITS = frozenset("0123456789")

ListOrders = Callable[[str], Sequence[str]]
FetchEta = Callable[[str], Optional[int]]


@dataclass(frozen=True)
class PackPlan:
    """The answer of the service form.

    order_ids: the orders to pack, the first one to pack at the front.
    unknown_ids: the orders that got no usable ETA, in the order they were listed.
    """

    order_ids: list[str]
    unknown_ids: list[str]


def _check_limit(limit: int) -> None:
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer")


def _check_order_id(order_id: str, seen: set[str]) -> None:
    """Reject an ID that is empty, holds white space or was already listed."""
    if not isinstance(order_id, str) or order_id.split() != [order_id]:
        raise ValueError(f"bad order id: {order_id!r}")
    if order_id in seen:
        raise ValueError(f"order id listed twice: {order_id!r}")
    seen.add(order_id)


def _is_eta(value: Any) -> bool:
    # type() rather than isinstance(), so that True is not read as one minute.
    return type(value) is int and 0 <= value <= MAX_ETA


def pack_first(orders: Iterable[tuple[str, int]], limit: int = 2) -> list[str]:
    """Return at most `limit` order IDs, smallest ETA first, equal ETAs by order ID.

    An ETA of -1 marks a failed lookup, and that order is left out.
    Raises ValueError for a bad limit, a bad or repeated ID, or an ETA outside -1..10^6.
    """
    _check_limit(limit)
    seen: set[str] = set()

    def usable():
        for order_id, eta in orders:
            _check_order_id(order_id, seen)
            if type(eta) is int and eta == FAILED_ETA:
                continue
            if not _is_eta(eta):
                raise ValueError(f"bad eta for {order_id!r}: {eta!r}")
            yield eta, order_id  # tuple order is exactly the ranking rule

    # Keeps only `limit` candidates while reading the input once.
    return [order_id for _, order_id in heapq.nsmallest(limit, usable())]


def _parse_number(token: str) -> int:
    """Read a whole number written with ASCII digits only."""
    if not token or not _ASCII_DIGITS.issuperset(token):
        raise ValueError(f"not a whole number: {token!r}")
    return int(token)


def solve(text: str) -> str:
    """Return the output line, without a newline, for the whole standard input.

    Raises ValueError when the input does not follow the format.
    """
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if len(lines) < 2 or not lines[0].strip():
        raise ValueError("expected a warehouse id and an order count")
    count = _parse_number(lines[1].strip())
    if not 1 <= count <= MAX_ORDERS:
        raise ValueError("the order count is out of range")
    if len(lines) != count + 2:
        raise ValueError("the number of order lines does not match the count")

    orders: list[tuple[str, int]] = []
    for line in lines[2:]:
        fields = line.split()
        if len(fields) != 2:
            raise ValueError(f"expected 'order_id eta', got {line!r}")
        order_id, token = fields
        eta = FAILED_ETA if token == "-1" else _parse_number(token)
        orders.append((order_id, eta))
    return " ".join(pack_first(orders))


def main() -> None:
    """Read standard input and print the output line."""
    print(solve(sys.stdin.read()))


def _listed_ids(warehouse_id: str, list_orders: ListOrders) -> list[str]:
    order_ids = list(list_orders(warehouse_id))
    seen: set[str] = set()
    for order_id in order_ids:
        _check_order_id(order_id, seen)
    return order_ids


def _plan(order_ids: list[str], etas: dict[str, int], limit: int) -> PackPlan:
    """Rank the orders that answered and report the rest."""
    return PackPlan(
        order_ids=pack_first(etas.items(), limit),
        unknown_ids=[order_id for order_id in order_ids if order_id not in etas],
    )


def pack_first_serial(warehouse_id: str, list_orders: ListOrders, fetch_eta: FetchEta,
                      limit: int = 2) -> PackPlan:
    """Return the plan for one warehouse, asking for one ETA after another.

    A lookup that raises, or returns anything but a whole number in 0..10^6, is unknown.
    An error from list_orders reaches the caller.
    """
    _check_limit(limit)
    order_ids = _listed_ids(warehouse_id, list_orders)
    etas: dict[str, int] = {}
    for order_id in order_ids:
        try:
            eta = fetch_eta(order_id)
        except Exception:  # one failed lookup must not fail the request
            continue
        if _is_eta(eta):
            etas[order_id] = eta
    return _plan(order_ids, etas, limit)


def pack_first_within_deadline(
    warehouse_id: str,
    list_orders: ListOrders,
    fetch_eta: FetchEta,
    pool: Executor,
    deadline_s: float,
    max_in_flight: int,
    limit: int = 2,
) -> PackPlan:
    """Return the plan for one warehouse with lookups running side by side in `pool`.

    At most `max_in_flight` lookups of this request are in the pool at once.
    The function returns after about `deadline_s` seconds of lookups at the latest,
    and an order with no answer by then is unknown. The pool stays open.
    Failed lookups and errors from list_orders behave as in pack_first_serial.
    """
    _check_limit(limit)
    if type(max_in_flight) is not int or max_in_flight < 1:
        raise ValueError("max_in_flight must be a positive integer")
    if not deadline_s > 0:  # also rejects NaN
        raise ValueError("deadline_s must be positive")

    order_ids = _listed_ids(warehouse_id, list_orders)
    waiting = iter(order_ids)
    running: dict[Future, str] = {}
    etas: dict[str, int] = {}
    end = time.monotonic() + deadline_s

    def top_up() -> None:
        while len(running) < max_in_flight and time.monotonic() < end:
            order_id = next(waiting, None)
            if order_id is None:
                return
            running[pool.submit(fetch_eta, order_id)] = order_id

    try:
        top_up()
        while running:
            remaining = end - time.monotonic()
            if remaining <= 0:
                break
            # A lock wait overflows for huge or infinite timeouts, so cap the value.
            done, _ = wait(running, timeout=min(remaining, threading.TIMEOUT_MAX),
                           return_when=FIRST_COMPLETED)
            for future in done:
                order_id = running.pop(future)
                try:
                    eta = future.result()
                except Exception:
                    continue
                if _is_eta(eta):
                    etas[order_id] = eta
            top_up()
    finally:
        # Drops lookups that have not started. A running thread cannot be stopped,
        # so fetch_eta needs its own network timeout.
        for future in running:
            future.cancel()
    return _plan(order_ids, etas, limit)


if __name__ == "__main__":
    main()
