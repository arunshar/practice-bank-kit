"""s087: random forest classifier from scratch, standard library only."""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from fractions import Fraction
from typing import Any, Iterator, Sequence

Number = int | float
Row = Sequence[Number]


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def random_forest_predict(data: dict[str, Any]) -> list[int]:
    """Return one predicted label, 0 or 1, for each row of data["X_test"].

    data holds X, y, X_test, n_estimators, max_depth and seed. Bad input raises
    ValueError.
    """
    rows, labels = _clean_training(data, "binary")
    queries = _clean_rows(data, "X_test", width=len(rows[0]))
    trees = [tree for tree, _ in _train(data, rows, labels, "classes")]
    return [_majority([_predict_one(tree, row) for tree in trees]) for row in queries]


def random_forest_predict_multiclass(data: dict[str, Any]) -> list[int]:
    """Return one predicted label for each row of data["X_test"].

    The input is the same as for random_forest_predict, but a label may be any
    integer. The smallest label wins every tie.
    """
    rows, labels = _clean_training(data, "integer")
    queries = _clean_rows(data, "X_test", width=len(rows[0]))
    trees = [tree for tree, _ in _train(data, rows, labels, "classes")]
    return [_majority([_predict_one(tree, row) for tree in trees]) for row in queries]


def random_forest_regress(data: dict[str, Any]) -> list[float]:
    """Return one predicted number, as a float, for each row of data["X_test"].

    The input is the same as for random_forest_predict, but y holds finite
    numbers and each node looks at max(1, d // 3) features.
    """
    rows, targets = _clean_training(data, "number")
    queries = _clean_rows(data, "X_test", width=len(rows[0]))
    trees = [tree for tree, _ in _train(data, rows, targets, "numbers")]
    return [float(_mean([_predict_one(tree, row) for tree in trees])) for row in queries]


def out_of_bag_error(data: dict[str, Any]) -> float | None:
    """Return the share of wrong answers on the training rows, from 0.0 to 1.0.

    Only trees that never drew a row may vote on that row. A row that every
    tree drew is skipped. Return None when every row is skipped. The labels are
    0 or 1, and X_test is not needed.
    """
    rows, labels = _clean_training(data, "binary")
    votes: list[list[int]] = [[] for _ in rows]
    for tree, drawn in _train(data, rows, labels, "classes"):
        seen = set(drawn)
        for i, row in enumerate(rows):
            if i not in seen:
                votes[i].append(_predict_one(tree, row))
    judged = [(answers, label) for answers, label in zip(votes, labels) if answers]
    if not judged:
        return None
    return sum(_majority(answers) != label for answers, label in judged) / len(judged)


def run_json(text: str) -> str:
    """Return the JSON array of predicted labels for one JSON object given as text."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError("the input is not valid JSON") from error
    except RecursionError as error:  # thousands of nested brackets
        raise ValueError("the input is nested too deeply") from error
    return json.dumps(random_forest_predict(data), separators=(",", ":"))


# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

class _Node:
    """A leaf when feature is None. Otherwise a test row[feature] <= threshold."""

    __slots__ = ("value", "feature", "threshold", "left", "right")

    def __init__(self, value: Any) -> None:
        self.value = value  # the answer if this node stays a leaf
        self.feature: int | None = None
        self.threshold: Number = 0
        self.left: _Node | None = None
        self.right: _Node | None = None


def _train(
    data: dict[str, Any], rows: list[list[Number]], targets: list[Any], task: str
) -> Iterator[tuple[_Node, list[int]]]:
    """Yield each trained tree with the row numbers that it drew."""
    n, d = len(rows), len(rows[0])
    n_estimators = _integer(data, "n_estimators", low=1)
    max_depth = _integer(data, "max_depth", low=0)
    # One generator serves the whole forest, so the order of calls matters.
    rng = random.Random(_integer(data, "seed"))
    k = max(1, math.isqrt(d)) if task == "classes" else max(1, d // 3)
    for _ in range(n_estimators):
        drawn = [rng.randrange(n) for _ in range(n)]
        yield _build_tree(rows, targets, drawn, max_depth, k, rng, task), drawn


def _build_tree(
    rows: list[list[Number]],
    targets: list[Any],
    drawn: list[int],
    max_depth: int,
    k: int,
    rng: random.Random,
    task: str,
) -> _Node:
    """Grow one tree in preorder: a node, its left subtree, its right subtree.

    An explicit stack replaces recursion. The right child is pushed first, so
    the whole left subtree is finished before the right child is popped. The
    generator therefore sees the calls in the same order as a recursive build.
    """
    summarize = _majority if task == "classes" else _mean
    root = _Node(summarize([targets[i] for i in drawn]))
    stack = [(root, drawn, 0)]
    while stack:
        node, members, depth = stack.pop()
        first = targets[members[0]]
        if depth >= max_depth or all(targets[i] == first for i in members):
            continue  # a terminal node must not touch the generator
        features = sorted(rng.sample(range(len(rows[0])), k))
        split = _best_split(rows, targets, members, features, task)
        if split is None:
            continue  # every sampled feature is constant in this node
        feature, threshold = split
        go_left = [i for i in members if rows[i][feature] <= threshold]
        go_right = [i for i in members if rows[i][feature] > threshold]
        node.feature, node.threshold = feature, threshold
        node.left = _Node(summarize([targets[i] for i in go_left]))
        node.right = _Node(summarize([targets[i] for i in go_right]))
        stack.append((node.right, go_right, depth + 1))
        stack.append((node.left, go_left, depth + 1))
    return root


def _best_split(
    rows: list[list[Number]],
    targets: list[Any],
    members: list[int],
    features: list[int],
    task: str,
) -> tuple[int, Number] | None:
    """Return the best (feature, threshold), or None when nothing can be split.

    Low impurity is the same as a high S_left / n_left + S_right / n_right.
    For classes, S is the sum of squared label counts. For numbers, S is the
    squared sum of the targets. The code sorts the rows once per feature and
    then moves them from the right side to the left side one at a time.

    Scores are compared by cross multiplication, so ties are exact. The strict
    comparison keeps the lowest feature and then the lowest threshold.
    """
    size = len(members)
    sweep = _class_scores if task == "classes" else _number_scores
    best: tuple[int, Number] | None = None
    best_top: Any = 0
    best_bottom = 1
    for feature in features:
        order = sorted(members, key=lambda i: rows[i][feature])
        scores = sweep([targets[i] for i in order])
        for n_left, top in enumerate(scores, start=1):
            low, high = rows[order[n_left - 1]][feature], rows[order[n_left]][feature]
            if low == high:
                continue  # equal values cannot be separated
            bottom = n_left * (size - n_left)
            if best is None or top * best_bottom > best_top * bottom:
                best = (feature, _midpoint(low, high))
                best_top, best_bottom = top, bottom
    return best


def _class_scores(labels: list[int]) -> Iterator[int]:
    """Yield S_left * n_right + S_right * n_left after each row moves left."""
    left: Counter[int] = Counter()
    right = Counter(labels)
    s_left, s_right = 0, sum(count * count for count in right.values())
    for n_left, label in enumerate(labels[:-1], start=1):
        s_left += 2 * left[label] + 1  # (c + 1)^2 - c^2
        s_right -= 2 * right[label] - 1  # c^2 - (c - 1)^2
        left[label] += 1
        right[label] -= 1
        yield s_left * (len(labels) - n_left) + s_right * n_left


def _number_scores(values: list[Fraction]) -> Iterator[Fraction]:
    """Yield the same quantity for numbers, where S is a squared sum."""
    total = sum(values)
    left = Fraction(0)
    for n_left, value in enumerate(values[:-1], start=1):
        left += value
        yield left**2 * (len(values) - n_left) + (total - left) ** 2 * n_left


def _midpoint(low: Number, high: Number) -> Number:
    """Return a threshold t with low <= t < high."""
    middle = low / 2 + high / 2
    # Between two neighboring floats the midpoint can round up onto high.
    return middle if low <= middle < high else low


# ---------------------------------------------------------------------------
# Prediction
# ---------------------------------------------------------------------------

def _predict_one(tree: _Node, row: Row) -> Any:
    node = tree
    while node.feature is not None:
        node = node.left if row[node.feature] <= node.threshold else node.right
    return node.value


def _majority(labels: Sequence[int]) -> int:
    """Return the most common label. The smallest label wins a tie."""
    counts = Counter(labels)
    most = max(counts.values())
    return min(label for label, count in counts.items() if count == most)


def _mean(values: Sequence[Fraction]) -> Fraction:
    return sum(values, Fraction(0)) / len(values)


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------

def _field(data: dict[str, Any], name: str) -> Any:
    if not isinstance(data, dict) or name not in data:
        raise ValueError(f"the input must be an object with the field {name}")
    return data[name]


def _integer(data: dict[str, Any], name: str, low: int | None = None) -> int:
    value = _field(data, name)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if low is not None and value < low:
        raise ValueError(f"{name} must be at least {low}")
    return value


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an integer too large for a float
        return False


def _clean_rows(data: dict[str, Any], name: str, width: int | None = None) -> list[list[Number]]:
    """Copy the rows after checking them. All rows need the same width."""
    raw = _field(data, name)
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"{name} must be a list of rows")
    cleaned = []
    for row in raw:
        if not isinstance(row, (list, tuple)):
            raise ValueError(f"every row of {name} must be a list")
        width = len(row) if width is None else width
        if len(row) != width or width == 0:
            raise ValueError("every row needs the same number of features, at least 1")
        if not all(_is_finite_number(value) for value in row):
            raise ValueError("every feature must be a finite number")
        cleaned.append(list(row))
    return cleaned


def _clean_training(data: dict[str, Any], kind: str) -> tuple[list[list[Number]], list[Any]]:
    rows = _clean_rows(data, "X")
    targets = _field(data, "y")
    if not isinstance(targets, (list, tuple)) or not rows or len(rows) != len(targets):
        raise ValueError("X and y must have the same length, at least 1")
    if kind == "number":
        if not all(_is_finite_number(value) for value in targets):
            raise ValueError("every target must be a finite number")
        return rows, [Fraction(value) for value in targets]
    if any(isinstance(label, bool) or not isinstance(label, int) for label in targets):
        raise ValueError("every label must be an integer")
    if kind == "binary" and any(label not in (0, 1) for label in targets):
        raise ValueError("every label must be 0 or 1")
    return rows, list(targets)


if __name__ == "__main__":
    import sys

    print(run_json(sys.stdin.read()))
