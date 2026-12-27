"""b088: CLIP contrastive loss with the Python 3 standard library.

The base function is clip_loss. Every other public function is a variant that
the question file describes. Embeddings are lists of rows, one row per pair.
"""

import math
from typing import Hashable, List, Sequence, Tuple

Vector = Sequence[float]
Matrix = Sequence[Vector]

# CLIP starts from the temperature 0.07, which is the scale 1 / 0.07.
DEFAULT_LOGIT_SCALE = 1.0 / 0.07


# ---------------------------------------------------------------------------
# Input checks and small numeric helpers
# ---------------------------------------------------------------------------

def _check_scale(logit_scale: float) -> None:
    """The scale multiplies the similarities, so it must be positive and finite."""
    if not math.isfinite(logit_scale) or logit_scale <= 0:
        raise ValueError("the logit scale must be a positive finite number")


def _check_batch(images: Matrix, texts: Matrix) -> None:
    """Both batches need the same non-zero number of rows and the same width."""
    if len(images) == 0 or len(texts) == 0:
        raise ValueError("the batch must hold at least one pair")
    if len(images) != len(texts):
        raise ValueError("images and texts must have the same number of rows")
    width = len(images[0])
    if width == 0:
        raise ValueError("an embedding needs at least one coordinate")
    for row in list(images) + list(texts):
        if len(row) != width:
            raise ValueError("every embedding must have the same width")


def _unit_and_norm(vector: Vector) -> Tuple[List[float], float]:
    """Return the unit vector and the original length.

    Dividing by the largest absolute value first keeps the squares in range,
    so entries such as 1e200 or 1e-200 are safe.
    """
    if not all(math.isfinite(value) for value in vector):
        raise ValueError("every coordinate must be finite")
    largest = max(abs(value) for value in vector)
    if largest == 0:
        raise ValueError("a zero vector has no direction")
    shrunk = [value / largest for value in vector]
    length = math.sqrt(sum(value * value for value in shrunk))
    return [value / length for value in shrunk], largest * length


def l2_normalize(vector: Vector) -> List[float]:
    """Return the vector divided by its Euclidean length."""
    if len(vector) == 0:
        raise ValueError("an embedding needs at least one coordinate")
    return _unit_and_norm(vector)[0]


def _dot(left: Vector, right: Vector) -> float:
    return sum(a * b for a, b in zip(left, right))


def _softplus(value: float) -> float:
    """log(1 + e^value). The exponent is never positive, so it cannot overflow."""
    return max(value, 0.0) + math.log1p(math.exp(-abs(value)))


def _softmax(scores: Vector) -> List[float]:
    largest = max(scores)
    weights = [math.exp(score - largest) for score in scores]
    total = sum(weights)
    return [weight / total for weight in weights]


def cross_entropy(scores: Vector, target: int) -> float:
    """Return -log softmax(scores)[target] without overflow."""
    if isinstance(target, bool) or not isinstance(target, int):
        raise ValueError("the target must be an integer index")
    if not 0 <= target < len(scores):
        # A negative index would silently read from the end of the list.
        raise ValueError("the target index is out of range")
    # The loss is log(sum of e^gap), and the gap of the target itself is 0.
    gaps = [score - scores[target] for score in scores]
    largest = max(gaps)
    if largest == 0:
        # The target has the top score. log1p keeps a tiny loss accurate.
        return math.log1p(sum(math.exp(gap) for index, gap in enumerate(gaps)
                              if index != target))
    return largest + math.log(sum(math.exp(gap - largest) for gap in gaps))


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def clip_logits(images: Matrix, texts: Matrix,
                logit_scale: float = DEFAULT_LOGIT_SCALE) -> List[List[float]]:
    """Return the N by N matrix with entry scale * cosine(image i, text j)."""
    _check_scale(logit_scale)
    _check_batch(images, texts)
    image_units = [l2_normalize(row) for row in images]
    text_units = [l2_normalize(row) for row in texts]
    return [[logit_scale * _dot(image, text) for text in text_units]
            for image in image_units]


def clip_loss(images: Matrix, texts: Matrix,
              logit_scale: float = DEFAULT_LOGIT_SCALE) -> float:
    """Return the symmetric contrastive loss of a batch of matched pairs."""
    logits = clip_logits(images, texts, logit_scale)
    size = len(logits)
    # Row i asks which text belongs to image i.
    image_to_text = sum(cross_entropy(logits[i], i) for i in range(size)) / size
    # Column j asks which image belongs to text j.
    columns = list(zip(*logits))
    text_to_image = sum(cross_entropy(columns[j], j) for j in range(size)) / size
    return (image_to_text + text_to_image) / 2


# ---------------------------------------------------------------------------
# Variant 1: other forms of the temperature
# ---------------------------------------------------------------------------

def scale_from_temperature(temperature: float) -> float:
    """Turn a divisor into a multiplier."""
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("the temperature must be a positive finite number")
    scale = 1.0 / temperature
    _check_scale(scale)
    return scale


def scale_from_log(log_scale: float, max_scale: float = 100.0) -> float:
    """Turn a learned log scale into a multiplier that is at most max_scale."""
    if not math.isfinite(log_scale):
        raise ValueError("the log scale must be finite")
    _check_scale(max_scale)
    if log_scale >= math.log(max_scale):
        return max_scale  # This check also avoids an overflow in exp.
    scale = math.exp(log_scale)
    _check_scale(scale)
    return scale


# ---------------------------------------------------------------------------
# Variant 2: no stored N by N matrix
# ---------------------------------------------------------------------------

def clip_loss_low_memory(images: Matrix, texts: Matrix,
                         logit_scale: float = DEFAULT_LOGIT_SCALE) -> float:
    """Same value as clip_loss, with O(N) numbers beside the unit vectors.

    Each column keeps a running log-sum-exp of its negatives. It is stored as
    a largest gap and a sum of exponentials relative to that gap.
    """
    _check_scale(logit_scale)
    _check_batch(images, texts)
    image_units = [l2_normalize(row) for row in images]
    text_units = [l2_normalize(row) for row in texts]
    size = len(images)
    positive = [logit_scale * _dot(image_units[i], text_units[i])
                for i in range(size)]
    column_top = [-math.inf] * size
    column_sum = [0.0] * size
    total = 0.0
    for i in range(size):
        row_top, row_sum = -math.inf, 0.0
        for j in range(size):
            if i == j:
                continue
            score = logit_scale * _dot(image_units[i], text_units[j])
            row_top, row_sum = _add_exp(row_top, row_sum, score - positive[i])
            column_top[j], column_sum[j] = _add_exp(
                column_top[j], column_sum[j], score - positive[j])
        total += _loss_from_negatives(row_top, row_sum)
    for j in range(size):
        total += _loss_from_negatives(column_top[j], column_sum[j])
    return total / (2 * size)


def _add_exp(top: float, total: float, value: float) -> Tuple[float, float]:
    """Add e^value to the number e^top * total, and return the new pair."""
    if value > top:
        return value, total * math.exp(top - value) + 1.0
    return top, total + math.exp(value - top)


def _loss_from_negatives(top: float, total: float) -> float:
    """Return log(1 + e^top * total). No negatives means a loss of 0."""
    if total == 0:
        return 0.0
    return _softplus(top + math.log(total))


# ---------------------------------------------------------------------------
# Variant 3: gradients by hand
# ---------------------------------------------------------------------------

def clip_loss_and_gradients(
    images: Matrix, texts: Matrix, logit_scale: float = DEFAULT_LOGIT_SCALE,
) -> Tuple[float, List[List[float]], List[List[float]], float]:
    """Return loss, d/d images, d/d texts and d/d log(scale).

    The first two gradients are for the raw embeddings, before normalization.
    """
    logits = clip_logits(images, texts, logit_scale)
    size = len(logits)
    row_probs = [_softmax(row) for row in logits]
    column_probs = [_softmax(column) for column in zip(*logits)]
    # d loss / d logits = (row softmax + column softmax - 2 * identity) / 2N
    logit_grad = [[(row_probs[i][j] + column_probs[j][i] - 2.0 * (i == j))
                   / (2 * size) for j in range(size)] for i in range(size)]
    # d logits / d log(scale) equals the logits themselves.
    log_scale_grad = sum(logit_grad[i][j] * logits[i][j]
                         for i in range(size) for j in range(size))
    image_units = [l2_normalize(row) for row in images]
    text_units = [l2_normalize(row) for row in texts]
    image_grad = [_raw_gradient(images[i], logit_grad[i], text_units, logit_scale)
                  for i in range(size)]
    text_grad = [_raw_gradient(texts[j], [row[j] for row in logit_grad],
                               image_units, logit_scale)
                 for j in range(size)]
    columns = list(zip(*logits))
    loss = sum(cross_entropy(logits[i], i) + cross_entropy(columns[i], i)
               for i in range(size)) / (2 * size)
    return loss, image_grad, text_grad, log_scale_grad


def _raw_gradient(raw: Vector, weights: Vector, others: Matrix,
                  logit_scale: float) -> List[float]:
    """Send the gradient of one row of logits back through normalization."""
    unit, norm = _unit_and_norm(raw)
    unit_grad = [logit_scale * sum(weight * other[k]
                                   for weight, other in zip(weights, others))
                 for k in range(len(raw))]
    # Only the part at right angles to the vector changes its direction.
    along = _dot(unit_grad, unit)
    return [(g - along * u) / norm for g, u in zip(unit_grad, unit)]


# ---------------------------------------------------------------------------
# Variant 4: one worker's share of a distributed batch
# ---------------------------------------------------------------------------

def local_clip_loss(all_images: Matrix, all_texts: Matrix, start: int, stop: int,
                    logit_scale: float = DEFAULT_LOGIT_SCALE) -> float:
    """Loss of the pairs start..stop-1 against the gathered global batch."""
    _check_scale(logit_scale)
    _check_batch(all_images, all_texts)
    if not 0 <= start < stop <= len(all_images):
        raise ValueError("the worker needs a non-empty range inside the batch")
    image_units = [l2_normalize(row) for row in all_images]
    text_units = [l2_normalize(row) for row in all_texts]
    total = 0.0
    for i in range(start, stop):
        # The target is the global index i, not the local index i - start.
        total += cross_entropy(
            [logit_scale * _dot(image_units[i], text) for text in text_units], i)
        total += cross_entropy(
            [logit_scale * _dot(image, text_units[i]) for image in image_units], i)
    return total / (2 * (stop - start))


# ---------------------------------------------------------------------------
# Variant 5: several correct matches in one batch
# ---------------------------------------------------------------------------

def clip_loss_with_groups(images: Matrix, texts: Matrix,
                          group_ids: Sequence[Hashable],
                          logit_scale: float = DEFAULT_LOGIT_SCALE) -> float:
    """Pairs with equal group ids all match, and they share the target equally."""
    logits = clip_logits(images, texts, logit_scale)
    size = len(logits)
    if len(group_ids) != size:
        raise ValueError("there must be one group id per pair")
    columns = list(zip(*logits))
    total = 0.0
    for i in range(size):
        # A pair always matches itself, even if its id is NaN, which differs from itself.
        matches = [j for j in range(size) if j == i or group_ids[j] == group_ids[i]]
        for scores in (logits[i], columns[i]):
            total += sum(cross_entropy(scores, j) for j in matches) / len(matches)
    return total / (2 * size)


# ---------------------------------------------------------------------------
# Variant 6: the pairwise sigmoid loss
# ---------------------------------------------------------------------------

def sigmoid_pair_loss(images: Matrix, texts: Matrix, logit_scale: float = 10.0,
                      bias: float = -10.0) -> float:
    """Treat each of the N * N pairs as its own yes or no question."""
    if not math.isfinite(bias):
        raise ValueError("the bias must be finite")
    logits = clip_logits(images, texts, logit_scale)
    size = len(logits)
    total = 0.0
    for i in range(size):
        for j in range(size):
            sign = 1.0 if i == j else -1.0
            total += _softplus(-sign * (logits[i][j] + bias))
    return total / size  # The sum over N * N pairs is divided by N.
