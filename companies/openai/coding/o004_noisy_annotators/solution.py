"""Find noisy annotators, drop their labels, retrain, and compare the classifier with a baseline.

Data model: a matrix is a list with one dictionary per example, {annotator: label}. A missing
label is a missing key. Every label is the integer 0 or 1. Position i of the matrix describes
position i of the feature rows, and no function here changes that alignment.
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

EPS = 1e-9  # absorbs float error such as 0.29 * 100 == 28.999999999999996

# ---------------------------------------------------------------- input checks


def _check_label(label: object) -> int:
    if isinstance(label, bool) or not isinstance(label, int) or label not in (0, 1):
        raise ValueError(f"a label must be the integer 0 or 1, got {label!r}")
    return label


def _check_unit(value: float, name: str) -> None:
    if not 0.0 <= value <= 1.0:  # written so that NaN fails too
        raise ValueError(f"{name} must lie in [0, 1], got {value!r}")


def _check_rows(rows: Sequence[Row]) -> int:
    """Return the shared width of the rows."""
    if not rows:
        raise ValueError("at least one row is needed")
    width = len(rows[0])
    for row in rows:
        if len(row) != width:
            raise ValueError("every row must have the same number of features")
        if not all(math.isfinite(value) for value in row):
            raise ValueError("every feature must be finite")
    return width


# ---------------------------------------------------------------- votes


def group_annotations(records: Iterable[tuple[Hashable, Annotator, int]]) -> dict[Hashable, dict[Annotator, int]]:
    """Return {example: {annotator: label}} from (example, annotator, label) records.

    Examples keep the order in which they first appear. A second label from the same annotator
    for the same example raises ValueError, and so does a label other than 0 or 1.
    """
    grouped: dict[Hashable, dict[Annotator, int]] = {}
    for example, annotator, label in records:
        votes = grouped.setdefault(example, {})
        if annotator in votes:
            raise ValueError(f"annotator {annotator!r} labeled example {example!r} twice")
        votes[annotator] = _check_label(label)
    return grouped


def majority_vote(votes: Votes) -> int | None:
    """Return the label with strictly more votes, or None for a tie or for no votes."""
    ones = sum(_check_label(label) for label in votes.values())
    zeros = len(votes) - ones
    if ones == zeros:
        return None
    return 1 if ones > zeros else 0


def annotator_scores(matrix: Matrix, min_support: int = 1) -> dict[Annotator, float | None]:
    """Return {annotator: score}, in the order in which the annotators first appear.

    The reference for an annotator on an example is the majority_vote of the other annotators
    of that example. An example counts for the annotator only when that reference is not None.
    Take the fraction of matching labels among the counted examples with reference 0, do the
    same for reference 1, and return the mean of the fractions that exist. The score is None
    when fewer than min_support examples count.
    """
    if min_support < 1:
        raise ValueError("min_support must be at least 1")
    # tally[annotator][reference] = [matching labels, counted examples]
    tally: dict[Annotator, list[list[int]]] = {}
    for votes in matrix:
        ones = sum(_check_label(label) for label in votes.values())
        zeros = len(votes) - ones
        for annotator, label in votes.items():
            counts = tally.setdefault(annotator, [[0, 0], [0, 0]])
            # Take this annotator's own vote out of the totals instead of recounting.
            lead = (ones - label) - (zeros - (1 - label))
            if lead == 0:
                continue
            reference = 1 if lead > 0 else 0
            counts[reference][0] += label == reference
            counts[reference][1] += 1

    scores: dict[Annotator, float | None] = {}
    for annotator, counts in tally.items():
        support = counts[0][1] + counts[1][1]
        if support < min_support:
            scores[annotator] = None
            continue
        (match_0, total_0), (match_1, total_1) = counts
        if total_0 and total_1:
            # One division of integers rounds once, so equal means are equal floats. A mean of
            # two rounded shares can land just below the cut or break a tie.
            scores[annotator] = (match_0 * total_1 + match_1 * total_0) / (2 * total_0 * total_1)
        else:
            scores[annotator] = (match_0 + match_1) / support
    return scores


def find_bad_annotators(matrix: Matrix, min_score: float = 0.6, min_support: int = 1,
                        min_keep: int = 2) -> list[Annotator]:
    """Return the annotators to remove, in the order of their removal.

    Score everybody, remove the annotator with the lowest score if that score is strictly below
    min_score, and score the rest again without the removed labels. Stop when no score is below
    min_score or when only min_keep annotators are left. A score of None never removes anybody.
    On equal scores the annotator who appears first in the matrix goes first.
    """
    _check_unit(min_score, "min_score")
    if min_keep < 2:
        raise ValueError("min_keep must be at least 2")
    bad: list[Annotator] = []
    remaining = matrix
    while True:
        scores = annotator_scores(remaining, min_support)
        known = {name: score for name, score in scores.items() if score is not None}
        if len(scores) <= min_keep or not known:
            return bad
        worst = min(known, key=known.__getitem__)  # min keeps the first name on a tie
        if known[worst] >= min_score:
            return bad
        bad.append(worst)
        remaining = filter_bad_annotators(remaining, [worst])


def filter_bad_annotators(matrix: Matrix, bad: Iterable[Annotator]) -> list[dict[Annotator, int]]:
    """Return a new matrix of the same length without the labels of the annotators in bad.

    An example that loses all of its labels stays as an empty dictionary.
    """
    dropped = set(bad)
    return [{name: label for name, label in votes.items() if name not in dropped} for votes in matrix]


# ---------------------------------------------------------------- metrics


def confusion_counts(labels: Sequence[int], scores: Sequence[float],
                     threshold: float = 0.5) -> tuple[int, int, int, int]:
    """Return (tp, fp, fn, tn). The prediction is 1 when the score is at least the threshold."""
    if len(labels) != len(scores):
        raise ValueError("labels and scores must have the same length")
    tp = fp = fn = tn = 0
    for label, score in zip(labels, scores):
        if math.isnan(score):
            raise ValueError("a score must not be NaN")
        predicted = score >= threshold
        if _check_label(label) == 1:
            tp, fn = tp + predicted, fn + (not predicted)
        else:
            fp, tn = fp + predicted, tn + (not predicted)
    return tp, fp, fn, tn


def f1_score(labels: Sequence[int], scores: Sequence[float], threshold: float = 0.5) -> float:
    """Return the F1 score, or 0.0 when its denominator is 0.

    The value is 2 tp / (2 tp + fp + fn).
    """
    tp, fp, fn, _ = confusion_counts(labels, scores, threshold)
    denominator = 2 * tp + fp + fn
    return 2 * tp / denominator if denominator else 0.0


def auroc(labels: Sequence[int], scores: Sequence[float]) -> float | None:
    """Return the share of (positive, negative) pairs in which the positive has the higher score.

    A pair with equal scores counts one half. Return None when either class is absent.
    """
    if len(labels) != len(scores):
        raise ValueError("labels and scores must have the same length")
    if any(math.isnan(score) for score in scores):
        raise ValueError("a score must not be NaN")
    positives = sum(_check_label(label) for label in labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        return None
    order = sorted(range(len(scores)), key=scores.__getitem__)
    half_wins = 0  # twice the number of won pairs, so the arithmetic stays in integers
    negatives_below = 0
    start = 0
    while start < len(order):
        end = start
        tied = [0, 0]  # labels 0 and 1 inside this block of equal scores
        while end < len(order) and scores[order[end]] == scores[order[start]]:
            tied[labels[order[end]]] += 1
            end += 1
        half_wins += tied[1] * (2 * negatives_below + tied[0])
        negatives_below += tied[0]
        start = end
    return half_wins / (2 * positives * negatives)


# ---------------------------------------------------------------- classifier


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    small = math.exp(z)  # z < 0, so this cannot overflow
    return small / (1.0 + small)


def train_classifier(rows: Sequence[Row], targets: Sequence[float], lr: float = 0.5,
                     steps: int = 200, l2: float = 0.0) -> Model:
    """Return (weights, bias) after the given number of full-data gradient steps from zero.

    The model gives a row x the probability 1 / (1 + exp(-(w . x + b))). The loss is the mean
    cross-entropy against the targets, which may be any numbers in [0, 1], plus l2 / 2 times
    the sum of the squared weights. The bias has no penalty.
    """
    width = _check_rows(rows)
    if len(rows) != len(targets):
        raise ValueError("rows and targets must have the same length")
    for target in targets:
        _check_unit(target, "a target")
    if not lr > 0 or steps < 0 or not l2 >= 0:
        raise ValueError("lr must be positive, and steps and l2 must not be negative")
    n = len(rows)
    weights, bias = [0.0] * width, 0.0
    for _ in range(steps):
        grad, grad_bias = [0.0] * width, 0.0
        for row, target in zip(rows, targets):
            error = _sigmoid(sum(w * x for w, x in zip(weights, row)) + bias) - target
            grad_bias += error
            for j, x in enumerate(row):
                grad[j] += error * x
        weights = [w - lr * (g / n + l2 * w) for w, g in zip(weights, grad)]
        bias -= lr * grad_bias / n
    return weights, bias


def predict_scores(model: Model, rows: Sequence[Row]) -> list[float]:
    """Return the modeled probability of label 1 for each row."""
    weights, bias = model
    if any(len(row) != len(weights) for row in rows):
        raise ValueError("a row does not match the number of weights")
    return [_sigmoid(sum(w * x for w, x in zip(weights, row)) + bias) for row in rows]


def resample_balanced(rows: Sequence[Row], targets: Sequence[float],
                      seed: int = 0) -> tuple[list[Row], list[float]]:
    """Return (rows, targets) in which both classes have the same number of examples.

    A target of at least 0.5 belongs to class 1. All original examples come first in their own
    order. Random repeats of the smaller class follow. If a class is empty, return plain copies.
    """
    if len(rows) != len(targets):
        raise ValueError("rows and targets must have the same length")
    ones = [i for i, target in enumerate(targets) if target >= 0.5]
    zeros = [i for i, target in enumerate(targets) if target < 0.5]
    small, large = sorted((ones, zeros), key=len)
    picks = list(range(len(rows)))
    if small:
        picks += random.Random(seed).choices(small, k=len(large) - len(small))
    return [rows[i] for i in picks], [targets[i] for i in picks]


# ---------------------------------------------------------------- the whole pipeline


def compare_pipelines(rows: Sequence[Row], matrix: Matrix, test_rows: Sequence[Row],
                      test_labels: Sequence[int], min_score: float = 0.6, min_support: int = 1,
                      resample: bool = False, seed: int = 0, **train_options: float) -> dict[str, object]:
    """Train three classifiers and return their results on the same trusted test set.

    "baseline" uses the majority_vote of all labels. "filtered" uses the majority_vote after
    the labels of find_bad_annotators are gone. "weighted" uses weighted_targets with the
    annotator_scores of the full matrix. A row whose target is None is left out of training.
    With resample, each training set goes through resample_balanced first.

    The result has the key "bad" with the removed annotators, and one key for each classifier.
    Each classifier has a dictionary with "f1", "auroc", "labels_kept" and "rows_used", where
    rows_used is counted before any resampling.
    """
    if len(rows) != len(matrix):
        raise ValueError("rows and matrix must have the same length")
    bad = find_bad_annotators(matrix, min_score, min_support)
    cleaned = filter_bad_annotators(matrix, bad)
    arms = {
        "baseline": (matrix, [majority_vote(votes) for votes in matrix]),
        "filtered": (cleaned, [majority_vote(votes) for votes in cleaned]),
        "weighted": (matrix, weighted_targets(matrix, annotator_scores(matrix, min_support))),
    }
    report: dict[str, object] = {"bad": bad}
    for name, (labels_used, targets) in arms.items():
        kept = [i for i, target in enumerate(targets) if target is not None]
        train_rows: Sequence[Row] = [rows[i] for i in kept]
        train_targets: Sequence[float] = [targets[i] for i in kept]  # type: ignore[misc]
        if resample:
            train_rows, train_targets = resample_balanced(train_rows, train_targets, seed)
        scores = predict_scores(train_classifier(train_rows, train_targets, **train_options), test_rows)
        report[name] = {
            "f1": f1_score(test_labels, scores),
            "auroc": auroc(test_labels, scores),
            "labels_kept": sum(len(votes) for votes in labels_used),
            "rows_used": len(kept),
        }
    return report


# ---------------------------------------------------------------- keeping more data


def select_examples(confidences: Sequence[float | None], min_confidence: float,
                    max_drop_fraction: float = 1.0) -> list[int]:
    """Return the increasing indices of the examples to keep.

    An example is a candidate to drop when its confidence is None or strictly below
    min_confidence. Drop at most max_drop_fraction of all examples, rounded down. When there are
    too many candidates, None goes first and then the lowest confidence, and the smaller index
    goes first on a tie.
    """
    _check_unit(min_confidence, "min_confidence")
    _check_unit(max_drop_fraction, "max_drop_fraction")
    for value in confidences:
        if value is not None:
            _check_unit(value, "a confidence")
    n = len(confidences)
    ranked = sorted((-1.0 if value is None else value, i) for i, value in enumerate(confidences)
                    if value is None or value < min_confidence)
    budget = math.floor(max_drop_fraction * n + EPS)
    dropped = {i for _, i in ranked[:budget]}
    return [i for i in range(n) if i not in dropped]


def label_confidences(rows: Sequence[Row], labels: Sequence[int], folds: int = 5,
                      **train_options: float) -> list[float]:
    """Return, for each example, the probability that a held-out model gives to its own label.

    Example i belongs to fold i % folds. Its model is train_classifier fitted, with
    train_options, on the examples of all the other folds.
    """
    if len(rows) != len(labels):
        raise ValueError("rows and labels must have the same length")
    if not 2 <= folds <= len(rows):
        raise ValueError("folds must lie between 2 and the number of rows")
    for label in labels:
        _check_label(label)
    result = [0.0] * len(rows)
    for fold in range(folds):
        inside = [i for i in range(len(rows)) if i % folds != fold]
        model = train_classifier([rows[i] for i in inside], [labels[i] for i in inside], **train_options)
        held_out = range(fold, len(rows), folds)
        for i, p in zip(held_out, predict_scores(model, [rows[i] for i in held_out])):
            result[i] = p if labels[i] == 1 else 1.0 - p
    return result


def weighted_targets(matrix: Matrix, scores: Mapping[Annotator, float | None],
                     clip: float = 0.01) -> list[float | None]:
    """Return, for each example, the probability that its true label is 1.

    Assume that both labels are equally likely beforehand, that annotators err independently,
    and that an annotator with score p gives the true label with probability p, whatever that
    label is. Move each p into [clip, 1 - clip] first. A score of None or a missing score means
    p = 0.5. An example without labels gives None.
    """
    if not 0.0 < clip < 0.5:
        raise ValueError("clip must lie strictly between 0 and 0.5")
    weight: dict[Annotator, float] = {}
    for name, score in scores.items():
        if score is not None:
            _check_unit(score, "a score")
            p = min(max(score, clip), 1.0 - clip)
            weight[name] = math.log(p / (1.0 - p))
    targets: list[float | None] = []
    for votes in matrix:
        total = 0.0
        for name, label in votes.items():
            vote = weight.get(name, 0.0)
            total += vote if _check_label(label) == 1 else -vote
        targets.append(_sigmoid(total) if votes else None)
    return targets


# ---------------------------------------------------------------- agreement statistics


def pairwise_agreement(matrix: Matrix) -> dict[tuple[Annotator, Annotator], float]:
    """Return {(a, b): fraction} over the examples that both a and b labeled, for a different from b.

    Both orders of a pair are present. A pair with no shared example is absent.
    """
    tally: dict[tuple[Annotator, Annotator], list[int]] = {}
    for votes in matrix:
        for a, label_a in votes.items():
            _check_label(label_a)
            for b, label_b in votes.items():
                if a != b:
                    counts = tally.setdefault((a, b), [0, 0])
                    counts[0] += label_a == label_b
                    counts[1] += 1
    return {pair: same / total for pair, (same, total) in tally.items()}


def cohen_kappa(matrix: Matrix, a: Annotator, b: Annotator) -> float | None:
    """Return Cohen's kappa over the examples that both a and b labeled.

    The value is (p_o - p_e) / (1 - p_e). p_o is the observed share of equal labels. p_e is the share expected if a and b labeled
    independently with their own observed label rates. Return None when there is no shared
    example or when p_e is 1.
    """
    pairs = [(_check_label(votes[a]), _check_label(votes[b])) for votes in matrix if a in votes and b in votes]
    n = len(pairs)
    if n == 0:
        return None
    ones_a = sum(label for label, _ in pairs)
    ones_b = sum(label for _, label in pairs)
    # Integers keep the "p_e is 1" test exact. Both values are scaled by n * n.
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
