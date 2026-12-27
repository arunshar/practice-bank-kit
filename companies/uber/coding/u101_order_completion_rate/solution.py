"""u101: completion rate for a slice of orders."""

from typing import Any, Hashable, Iterable, Mapping

COMPLETED = "completed"
# Statuses after which an order does not change again.
TERMINAL_STATUSES = frozenset({COMPLETED, "cancelled", "failed"})
# Statuses of orders that are still open.
OPEN_STATUSES = frozenset({"pending", "in_progress"})

_REQUIRED = ("city", "order_type", "status")


def _require(row: Mapping[str, Any], fields: Iterable[str]) -> None:
    """Raise ValueError if the row lacks one of the fields."""
    for field in fields:
        if field not in row:
            raise ValueError(f"row is missing the field {field!r}: {row!r}")


def _slice_statuses(rows: Iterable[Mapping[str, Any]], city: str, order_type: str):
    """Yield the status of each row in the slice, checking every row."""
    for row in rows:
        _require(row, _REQUIRED)
        if row["city"] == city and row["order_type"] == order_type:
            yield row["status"]


def completion_rate(rows: Iterable[Mapping[str, Any]], city: str, order_type: str) -> float:
    """Return completed orders divided by all orders for this city and order type.

    Return 0.0 when no order matches. Raise ValueError for a row without
    city, order_type or status.
    """
    completed = total = 0
    for status in _slice_statuses(rows, city, order_type):
        total += 1
        completed += status == COMPLETED
    return completed / total if total else 0.0


def completion_rate_dict(
    data: Mapping[Hashable, Mapping[str, Any]], city: str, order_type: str
) -> float:
    """Return the same rate when the orders are the values of a dictionary."""
    return completion_rate(data.values(), city, order_type)


def completion_rate_pandas(df: Any, city: str, order_type: str) -> float:
    """Return the same rate when the orders are the rows of a pandas DataFrame.

    Raise ValueError when a required column is absent.
    """
    missing = [name for name in _REQUIRED if name not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    mask = (df["city"] == city) & (df["order_type"] == order_type)
    statuses = df.loc[mask, "status"]
    if statuses.empty:
        return 0.0
    # sum() skips a missing value and len() counts it, so a null stays in the denominator
    # for every dtype. mean() would drop it for the nullable "string" dtype.
    return int(statuses.eq(COMPLETED).sum()) / len(statuses)


def completion_rate_terminal(
    rows: Iterable[Mapping[str, Any]], city: str, order_type: str
) -> float:
    """Return completed orders divided by finished orders for this city and order type.

    Open orders are left out. Return 0.0 when no finished order matches. Raise
    ValueError for a status in the slice that is neither terminal nor open.
    """
    completed = finished = 0
    for status in _slice_statuses(rows, city, order_type):
        if status in TERMINAL_STATUSES:
            finished += 1
            completed += status == COMPLETED
        elif status not in OPEN_STATUSES:
            raise ValueError(f"unknown status: {status!r}")
    return completed / finished if finished else 0.0


def completion_breakdown(
    rows: Iterable[Mapping[str, Any]], field: str
) -> dict[Hashable, tuple[int, int, float]]:
    """Return {value of field: (completed, total, rate)} over all the rows.

    Raise ValueError for a row without the field or without a status.
    """
    counts: dict[Hashable, list[int]] = {}
    for row in rows:
        _require(row, (field, "status"))
        pair = counts.setdefault(row[field], [0, 0])
        pair[0] += row["status"] == COMPLETED
        pair[1] += 1
    return {key: (done, total, done / total) for key, (done, total) in counts.items()}
