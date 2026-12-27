"""Bagged decision trees in plain Python: resampling, voting, and a small tree."""

from __future__ import annotations

import math
import random
from collections import Counter
from typing import Any, Callable, Optional, Protocol, Sequence, Union

Label = Union[int, str]
Row = Sequence[float]


class Tree(Protocol):
    """The interface that the provided tree code is assumed to have."""

    def fit(self, rows: Sequence[Any], labels: Sequence[Label]) -> Any: ...

    def predict(self, rows: Sequence[Any]) -> Sequence[Label]: ...


# ---------------------------------------------------------------- validation


def _check_labels(labels: Sequence[Label]) -> None:
    """Accept only all-int or all-str labels. bool is a subclass of int, so use type()."""
    kinds = {type(label) for label in labels}
    if kinds and kinds != {int} and kinds != {str}:
        raise ValueError("labels must be all integers or all strings")


def _check_training_data(rows: Sequence[Any], labels: Sequence[Label]) -> None:
    if len(rows) == 0:
        raise ValueError("at least one training row is required")
    if len(rows) != len(labels):
        raise ValueError("rows and labels must have the same length")
    _check_labels(labels)


def _check_positive_int(name: str, value: Any) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


# ---------------------------------------------------------- the two core parts


def bootstrap_positions(row_count: int, rng: random.Random) -> list[int]:
    """Return row_count positions, each drawn uniformly from 0 to row_count - 1.

    The draws are independent, so a position may repeat. All randomness comes
    from rng. Raise ValueError when row_count is not a positive integer.
    """
    _check_positive_int("row_count", row_count)
    return rng.choices(range(row_count), k=row_count)


def bootstrap_sample(
    rows: Sequence[Any], labels: Sequence[Label], rng: random.Random
) -> tuple[list[Any], list[Label]]:
    """Return one resample (sample_rows, sample_labels) of the training data.

    The resample has as many rows as the input, and each row keeps its own
    label. The inputs do not change. Raise ValueError on empty input, on
    lengths that differ, or on invalid labels.
    """
    _check_training_data(rows, labels)
    # One list of positions serves both lists, so the pairs stay together.
    positions = bootstrap_positions(len(rows), rng)
    return [rows[i] for i in positions], [labels[i] for i in positions]


def aggregate_votes(votes: Sequence[Label]) -> Label:
    """Return the most common label, or the smallest of the labels that tie.

    Raise ValueError when votes is empty or holds invalid labels.
    """
    if len(votes) == 0:
        raise ValueError("at least one vote is required")
    _check_labels(votes)
    counts = Counter(votes)
    top = max(counts.values())
    return min(label for label, count in counts.items() if count == top)


def _check_prediction_table(tree_predictions: Sequence[Sequence[Any]]) -> None:
    if len(tree_predictions) == 0:
        raise ValueError("at least one tree is required")
    # zip() would silently cut every tree down to the shortest one.
    if len({len(predictions) for predictions in tree_predictions}) != 1:
        raise ValueError("every tree must predict the same number of rows")


def aggregate_predictions(
    tree_predictions: Sequence[Sequence[Label]],
) -> list[Label]:
    """Return one winning label per row.

    tree_predictions[t][i] is the label that tree t gives to row i. Each row
    follows the rule of aggregate_votes. Raise ValueError when there are no
    trees or when the trees predict different numbers of rows.
    """
    _check_prediction_table(tree_predictions)
    return [aggregate_votes(votes) for votes in zip(*tree_predictions)]


def aggregate_means(tree_predictions: Sequence[Sequence[float]]) -> list[float]:
    """Return the mean prediction per row, for trees that predict numbers.

    The input layout and the shape errors match aggregate_predictions.
    """
    _check_prediction_table(tree_predictions)
    tree_count = len(tree_predictions)
    return [math.fsum(values) / tree_count for values in zip(*tree_predictions)]


# --------------------------------------------------------------- the ensemble


class BaggedTrees:
    """A classifier that trains many trees on resampled data and lets them vote."""

    def __init__(
        self, make_tree: Callable[[int], Tree], tree_count: int, seed: int = 0
    ) -> None:
        """Store the settings.

        make_tree(t) returns a new, untrained tree for t = 0 to tree_count - 1.
        Raise ValueError when tree_count is not a positive integer.
        """
        _check_positive_int("tree_count", tree_count)
        self._make_tree = make_tree
        self._tree_count = tree_count
        self._seed = seed
        self._trees: list[Tree] = []
        self._in_bag: list[set[int]] = []
        self._rows: list[Any] = []
        self._labels: list[Label] = []

    def fit(self, rows: Sequence[Any], labels: Sequence[Label]) -> "BaggedTrees":
        """Train every tree on its own resample of the data and return self.

        A second call replaces the first model. The same seed and data give the
        same resamples, and the global random state does not change. Raise
        ValueError on the input errors that bootstrap_sample lists.
        """
        _check_training_data(rows, labels)
        rng = random.Random(self._seed)  # A private generator, renewed per fit.
        trees: list[Tree] = []
        in_bag: list[set[int]] = []
        for number in range(self._tree_count):
            positions = bootstrap_positions(len(rows), rng)
            tree = self._make_tree(number)
            tree.fit([rows[i] for i in positions], [labels[i] for i in positions])
            trees.append(tree)
            in_bag.append(set(positions))
        # Store the model only after every tree trained without an error.
        self._trees, self._in_bag = trees, in_bag
        self._rows, self._labels = list(rows), list(labels)
        return self

    def predict(self, rows: Sequence[Any]) -> list[Label]:
        """Return the winning label for each row, or [] when rows is empty.

        Raise RuntimeError before fit, and ValueError when a tree returns the
        wrong number of predictions.
        """
        self._require_fit()
        if len(rows) == 0:
            return []
        table = [self._ask(tree, rows) for tree in self._trees]
        return aggregate_predictions(table)

    def out_of_bag_predictions(self) -> list[Optional[Label]]:
        """Return one label per training row, voted only by trees that never saw it.

        The entry is None when every tree trained on that row. Raise
        RuntimeError before fit.
        """
        self._require_fit()
        votes: list[list[Label]] = [[] for _ in self._rows]
        for tree, seen in zip(self._trees, self._in_bag):
            unseen = [i for i in range(len(self._rows)) if i not in seen]
            if not unseen:
                continue
            answers = self._ask(tree, [self._rows[i] for i in unseen])
            for i, label in zip(unseen, answers):
                votes[i].append(label)
        return [aggregate_votes(row_votes) if row_votes else None for row_votes in votes]

    def out_of_bag_accuracy(self) -> Optional[float]:
        """Return the share of correct labels among the non-None out-of-bag answers.

        Return None when every answer is None. Raise RuntimeError before fit.
        """
        pairs = [
            (guess, truth)
            for guess, truth in zip(self.out_of_bag_predictions(), self._labels)
            if guess is not None
        ]
        if not pairs:
            return None
        return sum(guess == truth for guess, truth in pairs) / len(pairs)

    def _require_fit(self) -> None:
        if not self._trees:
            raise RuntimeError("call fit first")

    @staticmethod
    def _ask(tree: Tree, rows: Sequence[Any]) -> list[Label]:
        answers = list(tree.predict(rows))
        if len(answers) != len(rows):
            raise ValueError("a tree returned the wrong number of predictions")
        return answers


# ------------------------------------------ the tree, for the harder sitting


def gini_impurity(labels: Sequence[Label]) -> float:
    """Return the Gini impurity of the labels. Raise ValueError if empty."""
    if len(labels) == 0:
        raise ValueError("at least one label is required")
    _check_labels(labels)
    total = len(labels)
    return 1.0 - sum(count * count for count in Counter(labels).values()) / (total * total)


def _entropy(labels: Sequence[Label]) -> float:
    total = len(labels)
    return math.fsum(
        count / total * math.log2(total / count) for count in Counter(labels).values()
    )


def information_gain(
    parent: Sequence[Label], left: Sequence[Label], right: Sequence[Label]
) -> float:
    """Return the information gain of one split, in bits.

    It is the entropy of parent minus the weighted entropy of the sides.
    Each side weighs its share of the rows, and an empty side adds 0. Raise
    ValueError when parent is empty or when left and right together do not hold
    exactly the labels of parent.
    """
    if len(parent) == 0:
        raise ValueError("parent must not be empty")
    _check_labels(parent)
    if Counter(left) + Counter(right) != Counter(parent):
        raise ValueError("left and right must split parent")
    children = sum(len(side) * _entropy(side) for side in (left, right) if len(side))
    return _entropy(parent) - children / len(parent)


class _Node:
    """A leaf holds a label. An inner node holds a feature, a threshold and children."""

    __slots__ = ("label", "feature", "threshold", "left", "right")

    def __init__(self, label: Label) -> None:
        self.label = label
        self.feature = -1
        self.threshold = 0.0
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None


class DecisionTree:
    """A binary classification tree on numeric features."""

    def __init__(
        self,
        max_depth: Optional[int] = None,
        max_features: Optional[int] = None,
        seed: int = 0,
    ) -> None:
        """Store the settings.

        max_depth is the most tests on any path, and None means no limit. A
        max_depth of 0 gives a single leaf. max_features is how many randomly
        chosen features compete at each split, and None means all of them.
        Raise ValueError on a negative max_depth or a max_features below 1.
        """
        if max_depth is not None and (type(max_depth) is not int or max_depth < 0):
            raise ValueError("max_depth must be None or a non-negative integer")
        if max_features is not None:
            _check_positive_int("max_features", max_features)
        self._max_depth = max_depth
        self._max_features = max_features
        self._seed = seed
        self._root: Optional[_Node] = None
        self._width = 0
        self._depth = 0

    def fit(self, rows: Sequence[Row], labels: Sequence[Label]) -> "DecisionTree":
        """Grow the tree under the split rules of the question and return self.

        Raise ValueError on empty input, lengths that differ, invalid labels,
        rows without features or of unequal width, values that are not finite
        numbers, or a max_features above the number of features.
        """
        _check_training_data(rows, labels)
        width = len(rows[0])
        if width == 0:
            raise ValueError("rows need at least one feature")
        self._check_rows(rows, width)
        if self._max_features is not None and self._max_features > width:
            raise ValueError("max_features exceeds the number of features")

        rng = random.Random(self._seed)
        root = _Node(aggregate_votes(labels))
        deepest = 0
        # An explicit stack avoids the recursion limit on very deep trees.
        stack = [(root, list(range(len(rows))), 0)]
        while stack:
            node, members, depth = stack.pop()
            deepest = max(deepest, depth)
            if self._max_depth is not None and depth >= self._max_depth:
                continue
            if len({labels[i] for i in members}) == 1:
                continue
            split = self._choose_split(rows, labels, members, width, rng)
            if split is None:  # All candidate rows are identical.
                continue
            node.feature, node.threshold = split
            left = [i for i in members if rows[i][node.feature] <= node.threshold]
            right = [i for i in members if rows[i][node.feature] > node.threshold]
            node.left = _Node(aggregate_votes([labels[i] for i in left]))
            node.right = _Node(aggregate_votes([labels[i] for i in right]))
            stack.append((node.left, left, depth + 1))
            stack.append((node.right, right, depth + 1))
        self._root, self._width, self._depth = root, width, deepest
        return self

    def predict(self, rows: Sequence[Row]) -> list[Label]:
        """Return one label per row.

        Raise RuntimeError before fit, and ValueError on a row of the wrong
        width or with a value that is not a finite number.
        """
        if self._root is None:
            raise RuntimeError("call fit first")
        self._check_rows(rows, self._width)
        answers: list[Label] = []
        for row in rows:
            node = self._root
            while node.left is not None and node.right is not None:
                node = node.left if row[node.feature] <= node.threshold else node.right
            answers.append(node.label)
        return answers

    def depth(self) -> int:
        """Return the most tests on any path. Raise RuntimeError before fit."""
        if self._root is None:
            raise RuntimeError("call fit first")
        return self._depth

    @staticmethod
    def _check_rows(rows: Sequence[Row], width: int) -> None:
        for row in rows:
            if len(row) != width:
                raise ValueError("every row needs the same number of features")
            for value in row:
                if type(value) is not int and not (
                    isinstance(value, float) and math.isfinite(value)
                ):
                    raise ValueError("features must be finite numbers")

    def _choose_split(
        self,
        rows: Sequence[Row],
        labels: Sequence[Label],
        members: list[int],
        width: int,
        rng: random.Random,
    ) -> Optional[tuple[int, float]]:
        """Pick (feature, threshold) with the lowest weighted Gini impurity."""
        if self._max_features is None:
            return self._best_split(rows, labels, members, range(width))
        order = rng.sample(range(width), width)
        chosen = sorted(order[: self._max_features])
        split = self._best_split(rows, labels, members, chosen)
        # If every chosen feature is constant here, try the others one by one.
        for feature in order[self._max_features :]:
            if split is not None:
                break
            split = self._best_split(rows, labels, members, [feature])
        return split

    @staticmethod
    def _best_split(
        rows: Sequence[Row],
        labels: Sequence[Label],
        members: list[int],
        features: Sequence[int],
    ) -> Optional[tuple[int, float]]:
        """Scan each feature once in sorted order.

        Lowest weighted Gini means the highest score
            S = (sum of squared left counts) / n_left
              + (sum of squared right counts) / n_right.
        The score is kept as an integer fraction, so ties are exact.
        """
        size = len(members)
        totals = Counter(labels[i] for i in members)
        total_squares = sum(count * count for count in totals.values())
        best: Optional[tuple[int, float]] = None
        best_top, best_bottom = -1, 1
        for feature in features:
            order = sorted(members, key=lambda i: rows[i][feature])
            left: Counter[Label] = Counter()
            right = totals.copy()
            left_squares, right_squares = 0, total_squares
            for n_left in range(1, size):
                previous = order[n_left - 1]
                label = labels[previous]
                # (c + 1)^2 - c^2 = 2c + 1, and c^2 - (c - 1)^2 = 2c - 1.
                left_squares += 2 * left[label] + 1
                right_squares -= 2 * right[label] - 1
                left[label] += 1
                right[label] -= 1
                threshold = rows[previous][feature]
                if threshold == rows[order[n_left]][feature]:
                    continue  # A cut cannot separate equal values.
                n_right = size - n_left
                top = left_squares * n_right + right_squares * n_left
                bottom = n_left * n_right
                # A strict comparison keeps the first of several equal splits.
                if top * best_bottom > best_top * bottom:
                    best, best_top, best_bottom = (feature, threshold), top, bottom
        return best


def random_forest(
    tree_count: int,
    max_features: int,
    max_depth: Optional[int] = None,
    seed: int = 0,
) -> BaggedTrees:
    """Return an untrained random forest.

    It is a BaggedTrees whose trees limit the features per split.
    Each tree uses max_features and max_depth as DecisionTree defines them, and
    each tree makes its own random choices. The same seed gives the same model.
    """

    def make_tree(number: int) -> DecisionTree:
        # Hashing a text label keeps this stream apart from the resampling stream.
        tree_seed = random.Random(f"tree-{seed}-{number}").getrandbits(64)
        return DecisionTree(max_depth, max_features, seed=tree_seed)

    # Build one tree now, so that bad settings fail here and not in fit.
    make_tree(0)
    return BaggedTrees(make_tree, tree_count, seed)


def _demo() -> None:
    """Compare one full tree, bagging and a random forest on noisy labels."""
    rng = random.Random(7)

    def make_data(count: int, noise: float) -> tuple[list[list[float]], list[int]]:
        rows = [[rng.gauss(0, 1) for _ in range(5)] for _ in range(count)]
        labels = [int(row[0] + row[1] > 0) ^ int(rng.random() < noise) for row in rows]
        return rows, labels

    def accuracy(guesses: Sequence[Label], truth: Sequence[Label]) -> float:
        return sum(a == b for a, b in zip(guesses, truth)) / len(truth)

    train_rows, train_labels = make_data(300, 0.15)
    test_rows, test_labels = make_data(2000, 0.0)
    models = {
        "one tree": DecisionTree(),
        "bagging, 50 trees": BaggedTrees(lambda number: DecisionTree(), 50),
        "random forest, 50 trees": random_forest(50, 2),
    }
    for name, model in models.items():
        model.fit(train_rows, train_labels)
        train = accuracy(model.predict(train_rows), train_labels)
        test = accuracy(model.predict(test_rows), test_labels)
        print(f"{name}: train {train:.3f}, clean test {test:.3f}")


if __name__ == "__main__":
    _demo()
