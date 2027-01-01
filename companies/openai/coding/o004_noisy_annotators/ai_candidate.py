"""Clean noisy annotations, retrain a classifier, and measure the improvement.

An annotation matrix is a list with one {annotator: label} dictionary per example, where every
label is the integer 0 or 1. The module scores annotators against their peers, removes the
unreliable ones, trains a logistic regression, and reports F1 and AUROC on a trusted test set.
It also contains soft targets, example selection and agreement statistics.
"""
from __future__ import annotations

import math
import random
from collections.abc import Hashable, Iterable, Mapping, Sequence

Annotator = Hashable
Votes = Mapping[Annotator, int]
Matrix = Sequence[Votes]
Row = Sequence[float]
Model = tuple[list[float], float]


# ---------------------------------------------------------------- validation


def _check_label(label: object) -> int:
    """Return the label if it is the integer 0 or 1, and raise ValueError otherwise."""
    if type(label) is not int or label not in (0, 1):
        raise ValueError(f"labels must be the integer 0 or 1, got {label!r}")
    return label


def _check_unit(value: float, name: str) -> None:
    """Raise ValueError unless the value lies in [0, 1]. NaN is rejected as well."""
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1, got {value!r}")


def _check_same_length(first: Sequence, second: Sequence, names: str) -> None:
    if len(first) != len(second):
        raise ValueError(f"{names} must have the same length")


# ---------------------------------------------------------------- annotators


def group_annotations(records: Iterable[tuple[Hashable, Annotator, int]]) -> dict[Hashable, dict[Annotator, int]]:
    """Turn (example, annotator, label) records into {example: {annotator: label}}."""
    grouped: dict[Hashable, dict[Annotator, int]] = {}
    for example, annotator, label in records:
        votes = grouped.setdefault(example, {})
        if annotator in votes:
            raise ValueError(f"duplicate label from {annotator!r} for example {example!r}")
        votes[annotator] = _check_label(label)
    return grouped


def majority_vote(votes: Votes) -> int | None:
    """Return the label with strictly more votes, or None for a tie or an empty example."""
    balance = sum(1 if _check_label(label) == 1 else -1 for label in votes.values())
    if balance == 0:
        return None
    return int(balance > 0)


def annotator_scores(matrix: Matrix, min_support: int = 1) -> dict[Annotator, float | None]:
    """Score each annotator by class-balanced agreement with the majority of the others.

    The match rates for reference 0 and reference 1 are averaged with equal weight, so a
    constant answer does not profit from class imbalance. Runs in time linear in the number
    of labels. Annotators with fewer than min_support usable examples get None.
    """
    if min_support < 1:
        raise ValueError("min_support must be at least 1")
    matches: dict[Annotator, list[int]] = {}
    totals: dict[Annotator, list[int]] = {}
    for votes in matrix:
        balance = sum(1 if _check_label(label) == 1 else -1 for label in votes.values())
        for annotator, label in votes.items():
            hit = matches.setdefault(annotator, [0, 0])
            seen = totals.setdefault(annotator, [0, 0])
            others = balance - (1 if label == 1 else -1)
            if others == 0:
                continue
            reference = int(others > 0)
            seen[reference] += 1
            hit[reference] += int(label == reference)

    scores: dict[Annotator, float | None] = {}
    for annotator, (n0, n1) in totals.items():
        m0, m1 = matches[annotator]
        if n0 + n1 < min_support:
            scores[annotator] = None
        elif n0 and n1:
            # A single division keeps the mean of the two rates exact.
            scores[annotator] = (m0 * n1 + m1 * n0) / (2 * n0 * n1)
        else:
            scores[annotator] = (m0 + m1) / (n0 + n1)
    return scores


def find_bad_annotators(matrix: Matrix, min_score: float = 0.6, min_support: int = 1,
                        min_keep: int = 2) -> list[Annotator]:
    """Return the annotators to remove, worst first.

    Annotators whose score is strictly below min_score are removed in increasing order of
    score, and at least min_keep annotators always remain. Annotators without a score are
    never removed. Equal scores are resolved by first appearance in the matrix.
    """
    _check_unit(min_score, "min_score")
    if min_keep < 2:
        raise ValueError("min_keep must be at least 2")
    scores = annotator_scores(matrix, min_support)
    below = [name for name, score in scores.items() if score is not None and score < min_score]
    below.sort(key=lambda name: scores[name])
    removable = max(0, len(scores) - min_keep)
    return below[:removable]


def filter_bad_annotators(matrix: Matrix, bad: Iterable[Annotator]) -> list[dict[Annotator, int]]:
    """Return a new matrix of the same length without the labels of the bad annotators."""
    removed = set(bad)
    return [{name: label for name, label in votes.items() if name not in removed} for votes in matrix]


# ---------------------------------------------------------------- metrics


def confusion_counts(labels: Sequence[int], scores: Sequence[float],
                     threshold: float = 0.5) -> tuple[int, int, int, int]:
    """Return (tp, fp, fn, tn), where a score of at least the threshold predicts 1."""
    _check_same_length(labels, scores, "labels and scores")
    counts = {(1, True): 0, (0, True): 0, (1, False): 0, (0, False): 0}
    for label, score in zip(labels, scores):
        if math.isnan(score):
            raise ValueError("scores must not be NaN")
        counts[_check_label(label), score >= threshold] += 1
    return counts[1, True], counts[0, True], counts[1, False], counts[0, False]


def f1_score(labels: Sequence[int], scores: Sequence[float], threshold: float = 0.5) -> float:
    """Return 2 tp / (2 tp + fp + fn), or 0.0 when the denominator is zero."""
    tp, fp, fn, _ = confusion_counts(labels, scores, threshold)
    denominator = 2 * tp + fp + fn
    return 2 * tp / denominator if denominator else 0.0


def auroc(labels: Sequence[int], scores: Sequence[float]) -> float | None:
    """Return the area under the ROC curve, or None when a class is missing.

    Uses the Mann-Whitney rank-sum identity, which takes O(n log n) time.
    """
    _check_same_length(labels, scores, "labels and scores")
    if any(math.isnan(score) for score in scores):
        raise ValueError("scores must not be NaN")
    positives = sum(_check_label(label) for label in labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        return None
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    rank_sum = sum(rank for rank, i in enumerate(order, start=1) if labels[i] == 1)
    wins = rank_sum - positives * (positives + 1) / 2
    return wins / (positives * negatives)


# ---------------------------------------------------------------- classifier


def _sigmoid(z: float) -> float:
    """Numerically stable logistic function."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def _predict_one(weights: Sequence[float], bias: float, row: Row) -> float:
    return _sigmoid(sum(w * x for w, x in zip(weights, row)) + bias)


def train_classifier(rows: Sequence[Row], targets: Sequence[float], lr: float = 0.5,
                     steps: int = 200, l2: float = 0.0) -> Model:
    """Fit a logistic regression with full-batch gradient descent and return (weights, bias).

    Targets may be hard labels or probabilities. The L2 penalty applies to the weights only.
    """
    if not rows:
        raise ValueError("at least one training row is required")
    _check_same_length(rows, targets, "rows and targets")
    width = len(rows[0])
    for row in rows:
        if len(row) != width:
            raise ValueError("all rows must have the same number of features")
        if not all(math.isfinite(x) for x in row):
            raise ValueError("all features must be finite")
    for target in targets:
        _check_unit(target, "a target")
    if not lr > 0 or steps < 0 or not l2 >= 0:
        raise ValueError("lr must be positive, and steps and l2 must not be negative")

    n = len(rows)
    weights, bias = [0.0] * width, 0.0
    for _ in range(steps):
        gradient, bias_gradient = [0.0] * width, 0.0
        for row, target in zip(rows, targets):
            error = _predict_one(weights, bias, row) - target
            bias_gradient += error
            for j, x in enumerate(row):
                gradient[j] += error * x
        weights = [w - lr * (g / n + l2 * w) for w, g in zip(weights, gradient)]
        bias -= lr * bias_gradient / n
    return weights, bias


def predict_scores(model: Model, rows: Sequence[Row]) -> list[float]:
    """Return the predicted probability of label 1 for each row."""
    weights, bias = model
    if any(len(row) != len(weights) for row in rows):
        raise ValueError("every row must match the number of weights")
    return [_predict_one(weights, bias, row) for row in rows]


def resample_balanced(rows: Sequence[Row], targets: Sequence[float],
                      seed: int = 0) -> tuple[list[Row], list[float]]:
    """Oversample the smaller class until both classes have the same size.

    The original examples come first in their own order, followed by the random repeats.
    """
    _check_same_length(rows, targets, "rows and targets")
    ones = [i for i, target in enumerate(targets) if target >= 0.5]
    zeros = [i for i, target in enumerate(targets) if target < 0.5]
    minority, majority = (ones, zeros) if len(ones) < len(zeros) else (zeros, ones)
    extra: list[int] = []
    if minority:
        extra = random.Random(seed).choices(minority, k=len(majority) - len(minority))
    return ([*rows, *(rows[i] for i in extra)], [*targets, *(targets[i] for i in extra)])


# ---------------------------------------------------------------- pipeline


def compare_pipelines(rows: Sequence[Row], matrix: Matrix, test_rows: Sequence[Row],
                      test_labels: Sequence[int], min_score: float = 0.6, min_support: int = 1,
                      resample: bool = False, seed: int = 0, **train_options: float) -> dict[str, object]:
    """Compare training on all labels, on filtered labels, and on soft weighted targets.

    Every classifier uses the same training options and the same test set. Examples without a
    target are left out of training, and rows_used is counted before any resampling.
    """
    _check_same_length(rows, matrix, "rows and matrix")

    def evaluate(used: Matrix, targets: Sequence[float | None]) -> dict[str, float | int | None]:
        pairs = [(row, target) for row, target in zip(rows, targets) if target is not None]
        train_rows = [row for row, _ in pairs]
        train_targets = [target for _, target in pairs]
        if resample:
            train_rows, train_targets = resample_balanced(train_rows, train_targets, seed)
        model = train_classifier(train_rows, train_targets, **train_options)
        scores = predict_scores(model, test_rows)
        return {
            "f1": f1_score(test_labels, scores),
            "auroc": auroc(test_labels, scores),
            "labels_kept": sum(len(votes) for votes in used),
            "rows_used": len(pairs),
        }

    bad = find_bad_annotators(matrix, min_score, min_support)
    cleaned = filter_bad_annotators(matrix, bad)
    soft_targets = weighted_targets(matrix, annotator_scores(matrix))
    return {
        "bad": bad,
        "baseline": evaluate(matrix, [majority_vote(votes) for votes in matrix]),
        "filtered": evaluate(cleaned, [majority_vote(votes) for votes in cleaned]),
        "weighted": evaluate(matrix, soft_targets),
    }


# ---------------------------------------------------------------- data budget


def select_examples(confidences: Sequence[float | None], min_confidence: float,
                    max_drop_fraction: float = 1.0) -> list[int]:
    """Return the sorted indices to keep after dropping the least confident examples.

    Candidates have no confidence or a confidence strictly below min_confidence. At most
    max_drop_fraction of all examples are dropped, and missing confidences go first.
    """
    _check_unit(min_confidence, "min_confidence")
    _check_unit(max_drop_fraction, "max_drop_fraction")
    for confidence in confidences:
        if confidence is not None:
            _check_unit(confidence, "a confidence")
    candidates = [i for i, c in enumerate(confidences) if c is None or c < min_confidence]
    candidates.sort(key=lambda i: -1.0 if confidences[i] is None else confidences[i])
    # The small constant protects the floor from products such as 0.29 * 100.
    budget = math.floor(max_drop_fraction * len(confidences) + 1e-9)
    dropped = set(candidates[:budget])
    return [i for i in range(len(confidences)) if i not in dropped]


def label_confidences(rows: Sequence[Row], labels: Sequence[int], folds: int = 5,
                      **train_options: float) -> list[float]:
    """Return the out-of-fold probability of each example's own label.

    Example i belongs to fold i % folds, and its model is trained on all the other folds.
    """
    _check_same_length(rows, labels, "rows and labels")
    if not 2 <= folds <= len(rows):
        raise ValueError("folds must be between 2 and the number of rows")
    for label in labels:
        _check_label(label)
    confidences = [0.0] * len(rows)
    for fold in range(folds):
        train = [i for i in range(len(rows)) if i % folds != fold]
        held_out = [i for i in range(len(rows)) if i % folds == fold]
        model = train_classifier([rows[i] for i in train], [labels[i] for i in train], **train_options)
        for i, p in zip(held_out, predict_scores(model, [rows[i] for i in held_out])):
            confidences[i] = p if labels[i] == 1 else 1.0 - p
    return confidences


def weighted_targets(matrix: Matrix, scores: Mapping[Annotator, float | None],
                     clip: float = 0.01) -> list[float | None]:
    """Return the posterior probability that each true label is 1.

    Combines independent annotators with log-odds weights under equal class odds. Scores are
    clipped to [clip, 1 - clip], and an annotator without a score carries no weight.
    """
    if not 0.0 < clip < 0.5:
        raise ValueError("clip must be strictly between 0 and 0.5")
    log_odds: dict[Annotator, float] = {}
    for name, score in scores.items():
        if score is None:
            continue
        _check_unit(score, "a score")
        p = min(max(score, clip), 1.0 - clip)
        log_odds[name] = math.log(p / (1.0 - p))
    targets: list[float | None] = []
    for votes in matrix:
        evidence = 0.0
        for name, label in votes.items():
            weight = log_odds.get(name, 0.0)
            evidence += weight if _check_label(label) == 1 else -weight
        targets.append(_sigmoid(evidence) if votes else None)
    return targets


# ---------------------------------------------------------------- agreement


def pairwise_agreement(matrix: Matrix) -> dict[tuple[Annotator, Annotator], float]:
    """Return the share of equal labels for every ordered pair with a shared example."""
    same: dict[tuple[Annotator, Annotator], int] = {}
    shared: dict[tuple[Annotator, Annotator], int] = {}
    for votes in matrix:
        for a, label_a in votes.items():
            _check_label(label_a)
            for b, label_b in votes.items():
                if a == b:
                    continue
                shared[a, b] = shared.get((a, b), 0) + 1
                same[a, b] = same.get((a, b), 0) + int(label_a == label_b)
    return {pair: same[pair] / count for pair, count in shared.items()}


def cohen_kappa(matrix: Matrix, a: Annotator, b: Annotator) -> float | None:
    """Return Cohen's kappa over the shared examples, or None when it is undefined."""
    pairs = [(_check_label(votes[a]), _check_label(votes[b])) for votes in matrix if a in votes and b in votes]
    n = len(pairs)
    if n == 0:
        return None
    ones_a = sum(x for x, _ in pairs)
    ones_b = sum(y for _, y in pairs)
    # Both agreement values are scaled by n * n, which keeps the arithmetic in integers.
    observed = n * sum(x == y for x, y in pairs)
    expected = ones_a * ones_b + (n - ones_a) * (n - ones_b)
    if expected == n * n:
        return None
    return (observed - expected) / (n * n - expected)


# ---------------------------------------------------------------- Variant 3, cost of tensor operations


def _check_sizes(*sizes: int) -> None:
    for size in sizes:
        if isinstance(size, bool) or not isinstance(size, int) or size < 1:
            raise ValueError(f"every size must be a positive integer, got {size!r}")


def matmul_cost(a_shape: Sequence[int], b_shape: Sequence[int]) -> tuple[tuple[int, ...], int]:
    """Return (shape of A @ B, number of multiplications) for the schoolbook method.

    Both shapes have at least two sizes. The last two are the matrix, and the sizes before them
    are batch sizes that broadcast: they are lined up from the right, and a size of 1 or a
    missing size stretches to match the other. Raise ValueError when the shapes do not fit.
    """
    _check_sizes(*a_shape, *b_shape)
    if len(a_shape) < 2 or len(b_shape) < 2:
        raise ValueError("both shapes need at least two sizes")
    *batch_a, n, inner = a_shape
    *batch_b, inner_b, p = b_shape
    if inner != inner_b:
        raise ValueError("the inner sizes do not match")
    length = max(len(batch_a), len(batch_b))
    batch = []
    for x, y in zip([1] * (length - len(batch_a)) + batch_a, [1] * (length - len(batch_b)) + batch_b):
        if x != y and 1 not in (x, y):
            raise ValueError("the batch sizes do not broadcast")
        batch.append(max(x, y))
    return (*batch, n, p), math.prod(batch) * n * inner * p


def attention_cost(batch: int, tokens: int, width: int, heads: int) -> tuple[int, int]:
    """Return (multiplications, number of attention scores) for one self-attention layer.

    The layer has query, key, value and output projections of size width x width without bias.
    Each head has width / heads channels. Count only the matrix products. Raise ValueError when
    heads does not divide width.
    """
    _check_sizes(batch, tokens, width, heads)
    if width % heads:
        raise ValueError("heads must divide width")
    projections = 4 * batch * tokens * width * width
    scores_and_mix = 2 * batch * tokens * tokens * width
    return projections + scores_and_mix, batch * heads * tokens * tokens


def conv2d_cost(batch: int, in_channels: int, out_channels: int, height: int, width: int,
                kernel: int, stride: int = 1, padding: int = 0,
                groups: int = 1) -> tuple[tuple[int, int, int, int], int]:
    """Return (output shape, multiplications) for a 2D convolution with a square kernel.

    The output shape is (batch, out_channels, output height, output width). Raise ValueError when
    the kernel does not fit in the padded input or when groups does not divide both channel counts.
    """
    _check_sizes(batch, in_channels, out_channels, height, width, kernel, stride, groups)
    if isinstance(padding, bool) or not isinstance(padding, int) or padding < 0:
        raise ValueError("padding must be a non-negative integer")
    if in_channels % groups or out_channels % groups:
        raise ValueError("groups must divide both channel counts")
    if kernel > min(height, width) + 2 * padding:
        raise ValueError("the kernel does not fit in the padded input")
    out_height = (height + 2 * padding - kernel) // stride + 1
    out_width = (width + 2 * padding - kernel) // stride + 1
    shape = (batch, out_channels, out_height, out_width)
    return shape, math.prod(shape) * (in_channels // groups) * kernel * kernel
