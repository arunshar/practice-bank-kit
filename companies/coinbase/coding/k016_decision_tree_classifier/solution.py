"""k016: a decision tree classifier from scratch, standard library only."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from numbers import Real
from typing import Any, Collection, Iterable, Sequence

Row = Sequence[Any]

# Two gains that differ by at most this much count as a tie, because entropy is
# computed in floating point.
GAIN_TOLERANCE = 1e-12


@dataclass(frozen=True)
class Split:
    """One test on one feature, with the gain it had on the training rows.

    A numeric test sends a row left when row[feature] <= value.
    A categorical test sends a row left when row[feature] == value.
    """

    feature: int
    value: Any
    gain: float
    categorical: bool = False


@dataclass(eq=False, repr=False)
class Node:
    """One tree node. A leaf has split, left and right set to None.

    counts holds the training labels that reached the node, and label is the
    answer that the node gives when it is a leaf.
    """

    counts: dict[Any, int] = field(default_factory=dict)
    label: Any = None
    split: Split | None = None
    left: "Node | None" = None
    right: "Node | None" = None


# ---------------------------------------------------------------------------
# Input checks
# ---------------------------------------------------------------------------

def _check_criterion(criterion: str) -> None:
    if criterion not in ("entropy", "gini"):
        raise ValueError("criterion must be 'entropy' or 'gini'")


def _check_int(value: Any, name: str, least: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be an integer of at least {least}")


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, Real):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an int that is too large for a float
        return False


def _clean_labels(labels: Iterable[Any]) -> list[Any]:
    """Labels can be negative, zero or strings, but they must sort together."""
    cleaned = list(labels)
    try:
        sorted(set(cleaned))
    except TypeError as error:
        raise ValueError("labels must be hashable and comparable") from error
    if any(label != label for label in cleaned):  # only NaN differs from itself
        raise ValueError("a label cannot be NaN")
    return cleaned


def _clean_categorical(columns: Collection[int], width: int) -> frozenset[int]:
    """A negative column number would silently count from the end, so refuse it."""
    columns = list(columns)  # a one-shot iterator must survive the loop
    for column in columns:
        _check_int(column, "a categorical column number", 0)
        if column >= width:
            raise ValueError("a categorical column number is out of range")
    return frozenset(columns)


def _clean_rows(
    rows: Iterable[Row], width: int | None, categorical: Collection[int]
) -> list[list[Any]]:
    """Copy the rows. Numeric features become floats, categories stay as given."""
    cleaned: list[list[Any]] = []
    for row in rows:
        values = list(row)
        if width is None:
            width = len(values)
        if len(values) != width or width == 0:
            raise ValueError("every row needs the same number of features, at least 1")
        for column, value in enumerate(values):
            if column in categorical:
                if value is None or value != value:
                    raise ValueError("a category cannot be None or NaN")
            elif not _is_finite_number(value):
                raise ValueError("every numeric feature must be a finite number")
            else:
                values[column] = float(value)
        cleaned.append(values)
    return cleaned


def _clean_training(
    rows: Iterable[Row], labels: Iterable[Any], categorical: Collection[int]
) -> tuple[list[list[Any]], list[Any], frozenset[int]]:
    raw = [list(row) for row in rows]
    goals = _clean_labels(labels)
    if not raw or len(raw) != len(goals):
        raise ValueError("rows and labels must have the same length, at least 1")
    columns = _clean_categorical(categorical, len(raw[0]))
    return _clean_rows(raw, None, columns), goals, columns


# ---------------------------------------------------------------------------
# Purity and gain
# ---------------------------------------------------------------------------

def _cost(counts: Iterable[int], total: int, criterion: str) -> float:
    """Return total * impurity for one group, from its label counts.

    fsum gives the same result for every order of the counts, so mirrored
    splits get equal costs.
    """
    if total == 0:
        return 0.0
    if criterion == "gini":
        return total - sum(count * count for count in counts) / total
    return total * math.log2(total) - math.fsum(
        count * math.log2(count) for count in counts if count > 0
    )


def impurity(labels: Sequence[Any], criterion: str = "entropy") -> float:
    """Return the entropy in bits, or the Gini impurity. A pure group gives 0.0."""
    _check_criterion(criterion)
    goals = _clean_labels(labels)
    if not goals:
        raise ValueError("impurity needs at least one label")
    return max(0.0, _cost(Counter(goals).values(), len(goals), criterion) / len(goals))


def information_gain(groups: Sequence[Sequence[Any]], criterion: str = "entropy") -> float:
    """Return the impurity of all labels minus the weighted impurity of the groups."""
    _check_criterion(criterion)
    everything = _clean_labels(label for group in groups for label in group)
    if not everything:
        raise ValueError("information gain needs at least one label")
    before = _cost(Counter(everything).values(), len(everything), criterion)
    after = math.fsum(_cost(Counter(g).values(), len(g), criterion) for g in groups)
    return max(0.0, (before - after) / len(everything))


# ---------------------------------------------------------------------------
# The best split of one node
# ---------------------------------------------------------------------------

def _sorted_orders(data: list[list[Any]]) -> list[list[int]]:
    """For every feature, return the row numbers sorted by that feature."""
    try:
        return [
            sorted(range(len(data)), key=lambda i: data[i][column])
            for column in range(len(data[0]))
        ]
    except TypeError as error:
        raise ValueError("the categories of one feature must be comparable") from error


def _midpoint(low: float, high: float) -> float:
    middle = low / 2 + high / 2  # low + high could overflow
    return middle if low <= middle < high else low


def _best_split(
    data: list[list[Any]],
    goals: list[Any],
    orders: list[list[int]],
    categorical: Collection[int],
    criterion: str,
    min_samples_leaf: int,
) -> Split | None:
    """Scan each feature once in sorted order and keep the first best split.

    orders[f] lists the rows of this node, sorted by feature f. Rows with equal
    values form a block. A numeric test puts all blocks so far on the left, and
    a categorical test puts only the current block on the left.
    """
    total = len(orders[0])
    everything = Counter(goals[i] for i in orders[0])
    before = _cost(everything.values(), total, criterion)
    best: Split | None = None
    for feature, order in enumerate(orders):
        is_category = feature in categorical
        left: Counter = Counter()
        n_left = 0
        for position, i in enumerate(order):
            left[goals[i]] += 1
            n_left += 1
            is_last = position + 1 == total
            value = data[i][feature]
            if not is_last and data[order[position + 1]][feature] == value:
                continue  # equal values cannot be separated
            n_right = total - n_left
            if min(n_left, n_right) >= min_samples_leaf:
                after = _cost(left.values(), n_left, criterion) + _cost(
                    (everything[k] - left[k] for k in everything), n_right, criterion
                )
                gain = max(0.0, (before - after) / total)
                if best is None or gain > best.gain + GAIN_TOLERANCE:
                    if not is_category:
                        value = _midpoint(value, data[order[position + 1]][feature])
                    best = Split(feature, value, gain, is_category)
            if is_category:
                left = Counter()
                n_left = 0
    return best


def best_split(
    rows: Sequence[Row],
    labels: Sequence[Any],
    criterion: str = "entropy",
    min_samples_leaf: int = 1,
    categorical: Collection[int] = (),
) -> Split | None:
    """Return the split with the largest gain, or None when no split is allowed.

    Ties go to the lowest feature number, then to the lowest value.
    """
    _check_criterion(criterion)
    _check_int(min_samples_leaf, "min_samples_leaf", 1)
    data, goals, columns = _clean_training(rows, labels, categorical)
    return _best_split(
        data, goals, _sorted_orders(data), columns, criterion, min_samples_leaf
    )


# ---------------------------------------------------------------------------
# The tree
# ---------------------------------------------------------------------------

def _goes_left(split: Split, row: Row) -> bool:
    if split.categorical:
        return row[split.feature] == split.value
    return row[split.feature] <= split.value


def _make_leaf(labels: Iterable[Any]) -> Node:
    counts = Counter(labels)
    most = max(counts.values())
    return Node(dict(counts), min(k for k, count in counts.items() if count == most))


class DecisionTreeClassifier:
    """A binary decision tree for classification. The trained tree is in `root`."""

    def __init__(
        self,
        criterion: str = "entropy",
        max_depth: int | None = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        min_gain: float = 0.0,
        categorical: Collection[int] = (),
    ) -> None:
        _check_criterion(criterion)
        if max_depth is not None:
            _check_int(max_depth, "max_depth", 0)
        _check_int(min_samples_split, "min_samples_split", 2)
        _check_int(min_samples_leaf, "min_samples_leaf", 1)
        if not _is_finite_number(min_gain) or min_gain < 0:
            raise ValueError("min_gain must be a finite number of at least 0")
        self.criterion = criterion
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.min_gain = min_gain
        self.categorical = tuple(categorical)
        self.root: Node | None = None
        self.classes: list[Any] = []
        self._width = 0

    def fit(self, rows: Sequence[Row], labels: Sequence[Any]) -> "DecisionTreeClassifier":
        """Train on the rows and return self. A second call starts again."""
        data, goals, columns = _clean_training(rows, labels, self.categorical)
        orders = _sorted_orders(data)
        self._width = len(data[0])
        self.classes = sorted(set(goals))
        self.root = _make_leaf(goals)
        # An explicit stack replaces recursion, so a deep tree is safe.
        stack = [(self.root, orders, 0)]
        while stack:
            node, orders, depth = stack.pop()
            if len(node.counts) == 1 or len(orders[0]) < self.min_samples_split:
                continue
            if self.max_depth is not None and depth >= self.max_depth:
                continue
            split = _best_split(
                data, goals, orders, columns, self.criterion, self.min_samples_leaf
            )
            if split is None or split.gain + GAIN_TOLERANCE < self.min_gain:
                continue
            # Filtering keeps each list sorted, so no node has to sort again.
            left_orders = [[i for i in o if _goes_left(split, data[i])] for o in orders]
            right_orders = [[i for i in o if not _goes_left(split, data[i])] for o in orders]
            node.split = split
            node.left = _make_leaf(goals[i] for i in left_orders[0])
            node.right = _make_leaf(goals[i] for i in right_orders[0])
            stack.append((node.right, right_orders, depth + 1))
            stack.append((node.left, left_orders, depth + 1))
        return self

    def predict(self, rows: Iterable[Row]) -> list[Any]:
        """Return one label per row."""
        return [self._leaf(row).label for row in self._queries(rows)]

    def predict_proba(self, rows: Iterable[Row]) -> list[dict[Any, float]]:
        """Return one dictionary per row, from every training label to its share."""
        result = []
        for row in self._queries(rows):
            counts = self._leaf(row).counts
            total = sum(counts.values())
            result.append({k: counts.get(k, 0) / total for k in self.classes})
        return result

    def depth(self) -> int:
        """Return the largest number of tests on a path from the root to a leaf."""
        return max(depth for _, depth in self._nodes())

    def leaf_count(self) -> int:
        """Return the number of leaves."""
        return sum(node.split is None for node, _ in self._nodes())

    def feature_importances(self) -> list[float]:
        """Return each feature's share of the total gain, weighted by node size.

        The shares sum to 1. They are all 0.0 when the tree has no gain.
        """
        gains = [0.0] * self._width
        for node, _ in self._nodes():
            if node.split is not None:
                gains[node.split.feature] += node.split.gain * sum(node.counts.values())
        total = math.fsum(gains)
        return [gain / total if total > 0 else 0.0 for gain in gains]

    def prune(self, rows: Sequence[Row], labels: Sequence[Any]) -> "DecisionTreeClassifier":
        """Turn inner nodes into leaves with held-out rows, and return self.

        A node becomes a leaf when its own label makes no more errors on the
        held-out rows that reach it than its pruned subtree makes.
        """
        self._root()
        data = self._queries(rows)
        goals = _clean_labels(labels)
        if not data or len(data) != len(goals):
            raise ValueError("rows and labels must have the same length, at least 1")
        # Parents enter `visited` before their children. The reversed list is
        # therefore a bottom-up order.
        visited: list[tuple[Node, list[int]]] = []
        stack = [(self._root(), list(range(len(data))))]
        while stack:
            node, members = stack.pop()
            visited.append((node, members))
            if node.split is not None:
                split = node.split
                stack.append((node.left, [i for i in members if _goes_left(split, data[i])]))
                stack.append((node.right, [i for i in members if not _goes_left(split, data[i])]))
        errors: dict[int, int] = {}
        for node, members in reversed(visited):
            as_leaf = sum(goals[i] != node.label for i in members)
            if node.split is None:
                errors[id(node)] = as_leaf
                continue
            as_subtree = errors[id(node.left)] + errors[id(node.right)]
            errors[id(node)] = min(as_leaf, as_subtree)
            if as_leaf <= as_subtree:
                node.split = node.left = node.right = None
        return self

    def _root(self) -> Node:
        if self.root is None:
            raise RuntimeError("call fit first")
        return self.root

    def _queries(self, rows: Iterable[Row]) -> list[list[Any]]:
        self._root()
        return _clean_rows(rows, self._width, self.categorical)

    def _leaf(self, row: Row) -> Node:
        node = self._root()
        while node.split is not None:
            node = node.left if _goes_left(node.split, row) else node.right
        return node

    def _nodes(self) -> Iterable[tuple[Node, int]]:
        stack = [(self._root(), 0)]
        while stack:
            node, depth = stack.pop()
            yield node, depth
            if node.split is not None:
                stack.append((node.right, depth + 1))
                stack.append((node.left, depth + 1))
