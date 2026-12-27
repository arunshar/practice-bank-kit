"""k019: a small, honest classifier on messy tabular data, in plain Python."""

from __future__ import annotations

import math
import random
import re
from datetime import date
from statistics import fmean, median, quantiles
from typing import Iterable, Mapping, Sequence

Row = Mapping[str, object]
CleanRow = dict[str, "str | int | None"]

# Cell texts that count as missing, after trimming and lowercasing.
MISSING_WORDS = frozenset({"", "na", "n/a", "nan", "none", "null", "unknown", "?", "-"})

_YES = frozenset({"1", "1.0", "yes", "y", "true", "t"})
_NO = frozenset({"0", "0.0", "no", "n", "false", "f"})
# [0-9] is deliberate, because \d also accepts digits of other scripts.
_NUMBER = re.compile(r"([+-]?)(\$?)((?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]*)?|\.[0-9]+)"
                     r"(e[+-]?[0-9]+)?(%?)")

_NUMERIC_SHARE = 0.9     # a column is numeric when this share of its present cells are numbers
_MIN_CATEGORY_ROWS = 5   # rarer categories share one "other" feature
_CANDIDATE_SIZES = (1, 2, 3, 5, 8, 13, 21)
_FOLDS = 5
_LARGEST = 1e100         # feature cells beyond this size count as missing, so squares stay finite
_ROUNDING = 1e-12        # slack for score differences that are equal on paper
_PENALTY = 1.0


# ---------------------------------------------------------------- cells and rows

def _tidy(cell: object) -> str | None:
    """Trim, collapse inner spaces and lowercase one cell. Missing words become None."""
    if cell is None:
        return None
    text = " ".join(str(cell).split()).lower()
    return None if text in MISSING_WORDS else text


def parse_number(cell: object) -> float | None:
    """Return the number written in one raw cell, or None when the cell is missing."""
    text = _tidy(cell)
    if text is None:
        return None
    match = _NUMBER.fullmatch(text)
    if match is None or (match[2] and match[5]):
        raise ValueError(f"not a number: {cell!r}")
    sign, _, digits, exponent, percent = match.groups()
    value = float(sign + digits.replace(",", "") + (exponent or ""))
    if not math.isfinite(value):
        raise ValueError(f"number out of range: {cell!r}")
    return value / 100 if percent else value


def parse_label(cell: object) -> int | None:
    """Return 0 or 1 for one raw label cell, or None when the cell is missing."""
    text = _tidy(cell)
    if text is None:
        return None
    if text in _YES:
        return 1
    if text in _NO:
        return 0
    raise ValueError(f"not a binary label: {cell!r}")


def _columns(rows: Iterable[Row]) -> list[str]:
    """All column names, in the order in which they first appear."""
    return list(dict.fromkeys(name for row in rows for name in row))


def clean_rows(rows: Sequence[Row], label: str) -> list[CleanRow]:
    """Return tidy copies of the rows that have a label, with exact repeats removed."""
    columns = _columns(rows)
    if rows and label not in columns:
        raise ValueError(f"no label column {label!r}")
    seen: set[tuple] = set()
    kept = []
    for row in rows:
        target = parse_label(row.get(label))
        if target is None:
            continue
        clean: CleanRow = {name: _tidy(row.get(name)) for name in columns}
        clean[label] = target
        key = tuple(clean.values())  # every clean row lists the same columns in the same order
        if key not in seen:
            seen.add(key)
            kept.append(clean)
    return kept


# ---------------------------------------------------------------- splitting

def _check_labels(labels: Sequence[int]) -> None:
    """Accept only 0 and 1, and demand at least one of each."""
    if any(value not in (0, 1) for value in labels):
        raise ValueError("labels must be 0 or 1")
    if len(set(labels)) != 2:
        raise ValueError("both classes are needed")


def _check_fraction(test_fraction: float) -> None:
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must lie strictly between 0 and 1")


def split_rows(rows: Sequence[CleanRow], label: str, test_fraction: float = 0.25,
               seed: int = 0) -> tuple[list[CleanRow], list[CleanRow]]:
    """Return (train, test) with nearly the same share of positives in both."""
    _check_fraction(test_fraction)
    _check_labels([row.get(label) for row in rows])
    rng = random.Random(seed)
    test_ids: set[int] = set()
    for value in (0, 1):
        ids = [i for i, row in enumerate(rows) if row[label] == value]
        if len(ids) < 2:
            raise ValueError("each class needs at least two rows")
        rng.shuffle(ids)
        size = math.floor(len(ids) * test_fraction + 0.5)
        test_ids.update(ids[:min(max(size, 1), len(ids) - 1)])
    return ([row for i, row in enumerate(rows) if i not in test_ids],
            [row for i, row in enumerate(rows) if i in test_ids])


def time_split(rows: Sequence[Row], time_column: str,
               test_fraction: float = 0.25) -> tuple[list[Row], list[Row]]:
    """Variant 2: Return (train, test) where every training day is before every test day."""
    _check_fraction(test_fraction)
    days = [date.fromisoformat(str(row.get(time_column))) for row in rows]
    size = max(1, math.floor(len(rows) * test_fraction + 0.5))
    if size >= len(rows):
        raise ValueError("too few rows to split")
    first_test_day = sorted(days)[-size]
    train = [row for row, day in zip(rows, days) if day < first_test_day]
    if not train:
        raise ValueError("no earlier day is left for training")
    return train, [row for row, day in zip(rows, days) if day >= first_test_day]


# ---------------------------------------------------------------- columns and features

def _number_or_none(cell: object) -> float | None:
    """Like parse_number, but text that is no usable number counts as missing."""
    try:
        value = parse_number(cell)
    except ValueError:
        return None
    return None if value is None or abs(value) > _LARGEST else value


def _is_numeric(cells: Sequence[object]) -> bool:
    present = [cell for cell in cells if cell is not None]
    hits = sum(_number_or_none(cell) is not None for cell in present)
    return bool(present) and hits >= _NUMERIC_SHARE * len(present)


def screen_columns(rows: Sequence[CleanRow], label: str, max_missing: float = 0.6) -> dict[str, str]:
    """Return the unusable columns, each with the reason "constant", "mostly missing" or "identifier"."""
    reasons: dict[str, str] = {}
    for name in _columns(rows):
        if name == label:
            continue
        cells = [row.get(name) for row in rows]
        present = [cell for cell in cells if cell is not None]
        if len(set(cells)) == 1:
            reasons[name] = "constant"
        # Dividing keeps a share of exactly 29% equal to 0.29. Multiplying the limit would not.
        elif (len(cells) - len(present)) / len(cells) > max_missing:
            reasons[name] = "mostly missing"
        elif not _is_numeric(cells) and len(set(present)) > 0.5 * len(present):
            reasons[name] = "identifier"
    return reasons


class FeatureBuilder:
    """Turns clean rows into numbers, with every setting learned in fit and reused in transform."""

    def __init__(self, columns: Sequence[str]):
        self.columns = list(columns)
        self.feature_names: list[str] = []
        self.sources: list[str] = []  # the column behind each feature
        self._numeric: dict[str, tuple[float, float, float, float, float]] = {}
        self._categories: dict[str, list[str]] = {}
        self._keep: list[int] = []

    def fit(self, rows: Sequence[CleanRow]) -> FeatureBuilder:
        """Return self. All settings are learned from these rows only."""
        if not rows:
            raise ValueError("no rows to learn from")
        self._numeric, self._categories = {}, {}
        names: list[str] = []
        sources: list[str] = []
        for column in self.columns:
            cells = [row.get(column) for row in rows]
            if _is_numeric(cells):
                self._numeric[column] = self._numeric_settings(cells)
                new = [column, f"{column}:missing"]
            else:
                counts: dict[str, int] = {}
                for cell in cells:
                    if cell is not None:
                        counts[str(cell)] = counts.get(str(cell), 0) + 1
                common = sorted(c for c, n in counts.items() if n >= _MIN_CATEGORY_ROWS)
                self._categories[column] = common
                new = [f"{column}={c}" for c in common] + [f"{column}:other", f"{column}:missing"]
            names += new
            sources += [column] * len(new)
        # A feature with one value on the training rows cannot help, so it is left out.
        wide = [self._encode(row) for row in rows]
        self._keep = [j for j in range(len(names)) if len({line[j] for line in wide}) > 1]
        self.feature_names = [names[j] for j in self._keep]
        self.sources = [sources[j] for j in self._keep]
        return self

    def transform(self, rows: Sequence[Row]) -> list[list[float]]:
        """Return one list of feature values per row, in the order of feature_names."""
        lines = [self._encode(row) for row in rows]
        return [[line[j] for j in self._keep] for line in lines]

    @staticmethod
    def _numeric_settings(cells: Sequence[object]) -> tuple[float, float, float, float, float]:
        """Fill value, lower fence, upper fence, mean and scale of one numeric column."""
        numbers = [_number_or_none(cell) for cell in cells]
        present = [x for x in numbers if x is not None]
        middle = median(present)
        low, high = min(present), max(present)
        if len(present) > 1:
            q1, _, q3 = quantiles(present, n=4, method="inclusive")
            if q3 > q1:  # with no spread in the middle half, the fences would erase the column
                low, high = max(low, q1 - 3 * (q3 - q1)), min(high, q3 + 3 * (q3 - q1))
        values = [min(max(middle if x is None else x, low), high) for x in numbers]
        mean = fmean(values)
        scale = math.sqrt(fmean((x - mean) ** 2 for x in values))
        return middle, low, high, mean, scale or 1.0

    def _encode(self, row: Row) -> list[float]:
        line: list[float] = []
        for column in self.columns:
            cell = _tidy(row.get(column))
            if column in self._numeric:
                fill, low, high, mean, scale = self._numeric[column]
                number = _number_or_none(cell)
                value = min(max(fill if number is None else number, low), high)
                line += [(value - mean) / scale, float(number is None)]
            else:
                common = self._categories[column]
                line += [float(cell == c) for c in common]
                line += [float(cell is not None and cell not in common), float(cell is None)]
        return line


# ---------------------------------------------------------------- scores

def rank_auc(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Return the chance that a random positive scores above a random negative, counting a tie as half."""
    if len(labels) != len(scores):
        raise ValueError("labels and scores differ in length")
    _check_labels(labels)
    if not all(math.isfinite(s) for s in scores):
        raise ValueError("scores must be finite")
    order = sorted(range(len(scores)), key=scores.__getitem__)
    wins = 0.0
    negatives_below = 0
    start = 0
    while start < len(order):  # each step handles one group of equal scores
        end = start
        while end < len(order) and scores[order[end]] == scores[order[start]]:
            end += 1
        positives = sum(labels[i] for i in order[start:end])
        negatives = end - start - positives
        wins += positives * (negatives_below + negatives / 2)
        negatives_below += negatives
        start = end
    total = sum(labels)
    return wins / (total * (len(labels) - total))


def score_report(labels: Sequence[int], probabilities: Sequence[float],
                 threshold: float = 0.5) -> dict[str, float]:
    """Return accuracy, precision, recall, f1 and auc. A probability equal to the threshold counts as 1."""
    auc = rank_auc(labels, probabilities)
    guesses = [int(p >= threshold) for p in probabilities]
    hits = sum(g and y for g, y in zip(guesses, labels))
    flagged = sum(guesses)
    precision = hits / flagged if flagged else 0.0
    recall = hits / sum(labels)
    return {"accuracy": fmean(g == y for g, y in zip(guesses, labels)),
            "precision": precision, "recall": recall,
            "f1": 2 * hits / (flagged + sum(labels)), "auc": auc}


def choose_threshold(labels: Sequence[int], probabilities: Sequence[float],
                     min_precision: float) -> float | None:
    """Variant 1: Return the threshold with the highest recall at the required precision, or None."""
    if len(labels) != len(probabilities):
        raise ValueError("labels and probabilities differ in length")
    _check_labels(labels)
    if not all(math.isfinite(p) for p in probabilities):
        raise ValueError("probabilities must be finite")
    if not 0 < min_precision <= 1:
        raise ValueError("min_precision must be above 0 and at most 1")
    pairs = sorted(zip(probabilities, labels), reverse=True)
    best, best_hits, hits = None, 0, 0
    for i, (probability, y) in enumerate(pairs):
        hits += y
        group_ends = i + 1 == len(pairs) or pairs[i + 1][0] != probability
        # Strictly more hits, so equal recall keeps the earlier and higher threshold.
        if group_ends and hits > best_hits and hits / (i + 1) >= min_precision:
            best, best_hits = probability, hits
    return best


# ---------------------------------------------------------------- the model

def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    return math.exp(z) / (1 + math.exp(z)) if z > -700 else 0.0


def _loss(matrix, labels, beta, penalty) -> float:
    """Summed log loss plus the penalty. beta holds the weights and then the intercept."""
    total = penalty / 2 * sum(w * w for w in beta[:-1])
    for x, y in zip(matrix, labels):
        z = sum(w * v for w, v in zip(beta, x)) + beta[-1]
        total += max(z, 0.0) - y * z + math.log1p(math.exp(-abs(z)))
    return total


def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    """Solve a small linear system by elimination with row exchange."""
    n = len(b)
    m = [row[:] + [v] for row, v in zip(a, b)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if m[p][c] == 0:
            raise ValueError("the system has no unique solution")
        m[c], m[p] = m[p], m[c]
        for r in range(c + 1, n):
            f = m[r][c] / m[c][c]
            for j in range(c, n + 1):
                m[r][j] -= f * m[c][j]
    out = [0.0] * n
    for r in reversed(range(n)):
        out[r] = (m[r][n] - sum(m[r][j] * out[j] for j in range(r + 1, n))) / m[r][r]
    return out


def fit_weights(matrix: Sequence[Sequence[float]], labels: Sequence[int],
                penalty: float = 1.0) -> tuple[list[float], float]:
    """Variant 3: Return (weights, intercept) with the lowest penalized log loss."""
    # Newton's method. The loss is convex, so a step that lowers it moves toward the one minimum.
    if len(matrix) != len(labels):
        raise ValueError("matrix and labels differ in length")
    _check_labels(labels)
    if not (penalty > 0 and math.isfinite(penalty)):
        raise ValueError("penalty must be positive")
    d = len(matrix[0])
    if any(len(x) != d for x in matrix) or not all(math.isfinite(v) for x in matrix for v in x):
        raise ValueError("matrix must be rectangular and finite")
    beta = [0.0] * (d + 1)
    loss = _loss(matrix, labels, beta, penalty)
    for _ in range(100):
        gradient = [penalty * w for w in beta[:-1]] + [0.0]
        hessian = [[penalty if i == j < d else 0.0 for j in range(d + 1)] for i in range(d + 1)]
        for x, y in zip(matrix, labels):
            full = [*x, 1.0]
            p = _sigmoid(sum(w * v for w, v in zip(beta, full)))
            for i, v in enumerate(full):
                gradient[i] += (p - y) * v
                for j in range(i + 1):
                    hessian[i][j] += p * (1 - p) * v * full[j]
        for i in range(d + 1):
            for j in range(i):
                hessian[j][i] = hessian[i][j]
        step = _solve(hessian, gradient)
        if sum(g * s for g, s in zip(gradient, step)) <= 1e-10 * (1 + loss):
            beta = [w - s for w, s in zip(beta, step)]  # the last small step polishes the answer
            break
        size = 1.0
        while size > 1e-10:  # halve the step until the loss goes down
            trial = [w - size * s for w, s in zip(beta, step)]
            trial_loss = _loss(matrix, labels, trial, penalty)
            if trial_loss < loss:
                break
            size /= 2
        else:
            break  # no step helps any more, so this is the minimum up to rounding
        beta, loss = trial, trial_loss
    return beta[:-1], beta[-1]


def _probabilities(matrix, weights, intercept) -> list[float]:
    return [_sigmoid(sum(w * v for w, v in zip(weights, x)) + intercept) for x in matrix]


def smallest_good_enough(scores: Mapping[int, float], tolerance: float) -> int:
    """Return the smallest size whose score is at most tolerance below the best score."""
    if not scores or not tolerance >= 0:
        raise ValueError("scores must not be empty and tolerance must be at least 0")
    bar = max(scores.values()) - tolerance - _ROUNDING
    return min(size for size, score in scores.items() if score >= bar)


def _strongest(matrix, labels) -> list[int]:
    """Feature positions, from the most to the least able to separate the classes alone."""
    strength = [abs(rank_auc(labels, column) - 0.5) for column in zip(*matrix)]
    return sorted(range(len(strength)), key=lambda j: -strength[j])  # a tie keeps column order


def leakage_suspects(rows: Sequence[CleanRow], label: str, cutoff: float = 0.98) -> list[str]:
    """Return the columns with a feature whose auc is at least cutoff or at most 1 - cutoff."""
    labels = [row.get(label) for row in rows]
    _check_labels(labels)
    dropped = screen_columns(rows, label)
    builder = FeatureBuilder([c for c in _columns(rows) if c != label and c not in dropped]).fit(rows)
    found = []
    for source, values in zip(builder.sources, zip(*builder.transform(rows))):
        auc = rank_auc(labels, values)
        if max(auc, 1 - auc) >= cutoff and source not in found:
            found.append(source)
    return found


class MessyClassifier:
    """A classifier that takes raw rows, and picks the fewest features that score well."""

    def __init__(self, label: str, exclude: Iterable[str] = (), tolerance: float = 0.01, seed: int = 0):
        self.label = label
        self.exclude = set(exclude)
        self.tolerance = tolerance
        self.seed = seed
        self.dropped: dict[str, str] = {}    # column to reason
        self.features: list[str] = []        # the chosen features, strongest first
        self.cv_scores: dict[int, float] = {}  # number of features to mean auc

    def fit(self, rows: Sequence[Row]) -> MessyClassifier:
        """Return self. The training uses these rows only."""
        rows = clean_rows(rows, self.label)
        labels = [row[self.label] for row in rows]
        _check_labels(labels)
        if self.label in self.exclude or not self.exclude <= set(_columns(rows)):
            raise ValueError("exclude must name existing columns other than the label")
        self.dropped = {name: "excluded" for name in _columns(rows) if name in self.exclude}
        self.dropped |= {name: why for name, why in screen_columns(rows, self.label).items()
                         if name not in self.exclude}
        columns = [c for c in _columns(rows) if c != self.label and c not in self.dropped]
        self._builder = FeatureBuilder(columns).fit(rows)
        width = len(self._builder.feature_names)
        if width == 0:
            raise ValueError("no usable column is left")

        sizes = sorted({min(k, width) for k in _CANDIDATE_SIZES})
        self.cv_scores = self._cross_validate(rows, labels, columns, sizes)
        size = smallest_good_enough(self.cv_scores, self.tolerance)

        matrix = self._builder.transform(rows)
        self._chosen = _strongest(matrix, labels)[:size]
        self.features = [self._builder.feature_names[j] for j in self._chosen]
        self._weights, self._intercept = fit_weights(self._pick(matrix, self._chosen), labels, _PENALTY)
        return self

    def predict_proba(self, rows: Sequence[Row]) -> list[float]:
        """Return the probability of label 1 for every raw row, in order."""
        matrix = self._pick(self._builder.transform(rows), self._chosen)
        return _probabilities(matrix, self._weights, self._intercept)

    @staticmethod
    def _pick(matrix, chosen):
        return [[line[j] for j in chosen] for line in matrix]

    def _cross_validate(self, rows, labels, columns, sizes) -> dict[int, float]:
        """Mean auc per size. Features are built and ranked again inside every fold."""
        folds = min(_FOLDS, labels.count(0), labels.count(1))
        if folds < 2:
            raise ValueError("each class needs at least two training rows")
        rng = random.Random(self.seed)
        fold_of = [0] * len(rows)
        for value in (0, 1):
            ids = [i for i, y in enumerate(labels) if y == value]
            rng.shuffle(ids)
            for position, i in enumerate(ids):
                fold_of[i] = position % folds
        totals = dict.fromkeys(sizes, 0.0)
        for fold in range(folds):
            fit_ids = [i for i in range(len(rows)) if fold_of[i] != fold]
            check_ids = [i for i in range(len(rows)) if fold_of[i] == fold]
            fit_rows, fit_labels = [rows[i] for i in fit_ids], [labels[i] for i in fit_ids]
            check_labels = [labels[i] for i in check_ids]
            builder = FeatureBuilder(columns).fit(fit_rows)
            fit_matrix = builder.transform(fit_rows)
            check_matrix = builder.transform([rows[i] for i in check_ids])
            ranking = _strongest(fit_matrix, fit_labels)
            for size in sizes:
                chosen = ranking[:size]
                weights, intercept = fit_weights(self._pick(fit_matrix, chosen), fit_labels, _PENALTY)
                guesses = _probabilities(self._pick(check_matrix, chosen), weights, intercept)
                totals[size] += rank_auc(check_labels, guesses) / folds
        return totals


def run_experiment(rows: Sequence[Row], label: str, exclude: Iterable[str] = (),
                   test_fraction: float = 0.25, seed: int = 0) -> dict[str, object]:
    """Return the trained model under "model", and the held-out reports under "scores" and "baseline"."""
    train, test = split_rows(clean_rows(rows, label), label, test_fraction, seed)
    model = MessyClassifier(label, exclude, seed=seed).fit(train)
    truth = [row[label] for row in test]
    base_rate = fmean(row[label] for row in train)
    return {"model": model,
            "scores": score_report(truth, model.predict_proba(test)),
            "baseline": score_report(truth, [base_rate] * len(test))}
