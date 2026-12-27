"""k038: a short ML method (Part A) and analytical SQL through sqlite3 (Part B)."""
from __future__ import annotations

import math
import sqlite3
from typing import Sequence

Vector = Sequence[float]


def _check_vector(vector: Vector, size: int, name: str) -> None:
    if len(vector) != size:
        raise ValueError(f"{name} has length {len(vector)}, expected {size}")
    if not all(math.isfinite(v) for v in vector):
        raise ValueError(f"{name} holds a value that is not finite")


def _check_matrix(rows: Sequence[Vector], width: int, name: str) -> None:
    if not rows:
        raise ValueError(f"{name} is empty")
    for row in rows:
        _check_vector(row, width, name)


def _check_n(n: int) -> int:
    """Validate n and return it capped to a value that sqlite3 can bind."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("n must be a positive integer")
    # SQLite integers are 64-bit. No table has this many rows, so the cap changes no result.
    return min(n, 2**62)


def _sigmoid(z: float) -> float:
    # Each branch only calls exp on a non-positive number, so it cannot overflow.
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


# ---------------------------------------------------------------- Part A


def logistic_step(
    weights: Vector,
    bias: float,
    features: Sequence[Vector],
    labels: Sequence[int],
    learning_rate: float,
) -> tuple[list[float], float, float]:
    """Return (new_weights, new_bias, mean loss before the update) after one full-batch step."""
    d, m = len(weights), len(features)
    if d == 0:
        raise ValueError("weights is empty")
    _check_vector(weights, d, "weights")
    _check_matrix(features, d, "features")
    if len(labels) != m or any(y not in (0, 1) for y in labels):
        raise ValueError("labels must hold one 0 or 1 for each row")
    if not math.isfinite(bias) or not (math.isfinite(learning_rate) and learning_rate > 0):
        raise ValueError("bias must be finite and learning_rate must be positive and finite")

    grad_w = [0.0] * d
    grad_b = 0.0
    loss = 0.0
    for row, y in zip(features, labels):
        z = bias + sum(w * x for w, x in zip(weights, row))
        error = _sigmoid(z) - y
        for j, x in enumerate(row):
            grad_w[j] += error * x
        grad_b += error
        # Equal to -[y log p + (1 - y) log(1 - p)], written so that it never takes log(0).
        # Branching on y also avoids inf * 0, which is nan, when the logit overflows.
        loss += max(-z if y else z, 0.0) + math.log1p(math.exp(-abs(z)))

    new_weights = [w - learning_rate * g / m for w, g in zip(weights, grad_w)]
    return new_weights, bias - learning_rate * grad_b / m, loss / m


def kmeans_iteration(
    points: Sequence[Vector], centroids: Sequence[Vector]
) -> tuple[list[int], list[list[float]]]:
    """Return (labels, new_centroids); ties take the lower index, and empty clusters do not move."""
    if not points or not centroids or len(points[0]) == 0:
        raise ValueError("points and centroids must be non-empty")
    d = len(points[0])
    _check_matrix(points, d, "points")
    _check_matrix(centroids, d, "centroids")

    labels: list[int] = []
    sums = [[0.0] * d for _ in centroids]
    counts = [0] * len(centroids)
    for point in points:
        # min keeps the first of equal keys, which is the lower index.
        best = min(range(len(centroids)), key=lambda c: math.dist(point, centroids[c]))
        labels.append(best)
        counts[best] += 1
        for j, x in enumerate(point):
            sums[best][j] += x

    new_centroids = [
        [s / count for s in total] if count else [float(v) for v in old]
        for total, count, old in zip(sums, counts, centroids)
    ]
    return labels, new_centroids


def cosine_similarity(a: Vector, b: Vector) -> float:
    """Return the cosine of the angle between a and b, or 0.0 if either has zero length."""
    if len(a) == 0:
        raise ValueError("vectors are empty")
    _check_vector(a, len(a), "a")
    _check_vector(b, len(a), "b")
    big_a, big_b = max(map(abs, a)), max(map(abs, b))
    if big_a == 0 or big_b == 0:
        return 0.0
    # Divide by the largest entry first, so that the length cannot overflow or lose tiny values.
    a = [x / big_a for x in a]
    b = [y / big_b for y in b]
    norm_a, norm_b = math.hypot(*a), math.hypot(*b)
    dot = sum((x / norm_a) * (y / norm_b) for x, y in zip(a, b))
    return max(-1.0, min(1.0, dot))


# ---------------------------------------------------------------- Part B

_BASE_SQL = """
WITH ranked AS (
    SELECT event_id, user_id, event_time, amount_cents,
           ROW_NUMBER() OVER (
               PARTITION BY user_id ORDER BY event_time DESC, event_id DESC
           ) AS rn
    FROM events
    WHERE event_type = 'trade' AND status = 'completed'
)
SELECT cur.user_id,
       cur.event_id,
       cur.amount_cents,
       prev.event_id,
       cur.amount_cents - prev.amount_cents,
       CAST(strftime('%s', cur.event_time) AS INTEGER)
         - CAST(strftime('%s', prev.event_time) AS INTEGER)
FROM ranked AS cur
LEFT JOIN ranked AS prev
       ON prev.user_id = cur.user_id AND prev.rn = cur.rn + 1
WHERE cur.rn = ?
ORDER BY cur.user_id
"""

_SECOND_SQL = """
WITH marked AS (
    SELECT event_id, user_id, event_time, amount_cents,
           ROW_NUMBER() OVER (
               PARTITION BY user_id ORDER BY event_time DESC, event_id DESC
           ) AS rn,
           LAG(event_id)     OVER w AS prev_id,
           LAG(amount_cents) OVER w AS prev_amount,
           LAG(event_time)   OVER w AS prev_time
    FROM events
    WHERE event_type = 'trade' AND status = 'completed'
    WINDOW w AS (PARTITION BY user_id ORDER BY event_time, event_id)
)
SELECT user_id,
       event_id,
       amount_cents,
       prev_id,
       amount_cents - prev_amount,
       CAST(strftime('%s', event_time) AS INTEGER)
         - CAST(strftime('%s', prev_time) AS INTEGER)
FROM marked
WHERE rn = ?
ORDER BY user_id
"""

# LAG reads every event here. The filter on qualifying rows comes after it, on purpose.
_ANY_PREVIOUS_SQL = """
WITH every_event AS (
    SELECT event_id, user_id, event_time, event_type, status,
           LAG(event_id)   OVER w AS prev_id,
           LAG(event_type) OVER w AS prev_type,
           LAG(event_time) OVER w AS prev_time
    FROM events
    WINDOW w AS (PARTITION BY user_id ORDER BY event_time, event_id)
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY user_id ORDER BY event_time DESC, event_id DESC
           ) AS rn
    FROM every_event
    WHERE event_type = 'trade' AND status = 'completed'
)
SELECT user_id,
       event_id,
       prev_id,
       prev_type,
       CAST(strftime('%s', event_time) AS INTEGER)
         - CAST(strftime('%s', prev_time) AS INTEGER)
FROM ranked
WHERE rn = ?
ORDER BY user_id
"""

_RUNNING_SQL = """
SELECT user_id,
       event_id,
       SUM(amount_cents) OVER (
           PARTITION BY user_id ORDER BY event_time, event_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       )
FROM events
WHERE event_type = 'trade' AND status = 'completed'
ORDER BY user_id, event_time, event_id
"""


def nth_recent_trade_change(conn: sqlite3.Connection, n: int) -> list[tuple]:
    """Return (user_id, event_id, amount_cents, prev_event_id, amount_delta_cents, seconds_since_prev) rows."""
    n = _check_n(n)
    return conn.execute(_BASE_SQL, (n,)).fetchall()


def nth_recent_trade_change_second_form(conn: sqlite3.Connection, n: int) -> list[tuple]:
    """Return the same rows as nth_recent_trade_change, from a differently built query."""
    n = _check_n(n)
    return conn.execute(_SECOND_SQL, (n,)).fetchall()


def nth_recent_trade_gap_to_any_event(conn: sqlite3.Connection, n: int) -> list[tuple]:
    """Return (user_id, event_id, prev_event_id, prev_event_type, seconds_since_prev) rows."""
    n = _check_n(n)
    return conn.execute(_ANY_PREVIOUS_SQL, (n,)).fetchall()


def running_trade_totals(conn: sqlite3.Connection) -> list[tuple]:
    """Return (user_id, event_id, total_cents) rows, one for each completed trade."""
    return conn.execute(_RUNNING_SQL).fetchall()
