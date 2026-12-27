"""Split conformal prediction intervals with an exact finite-sample rank."""

import math
from fractions import Fraction


def conformal_rank(n, alpha):
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between 0 and 1")
    return math.ceil((n + 1) * (1 - Fraction(alpha)))


def split_conformal(cal_true, cal_pred, cal_scale, new_pred, new_scale, alpha):
    n = len(cal_true)
    if len(cal_pred) != n or len(cal_scale) != n:
        raise ValueError("calibration lists must have the same length")
    if len(new_pred) != len(new_scale):
        raise ValueError("new lists must have the same length")
    if any(s <= 0 for s in cal_scale) or any(s <= 0 for s in new_scale):
        raise ValueError("scales must be positive")

    k = conformal_rank(n, alpha)
    if k > n:
        return [(-math.inf, math.inf) for _ in new_pred]

    scores = sorted(
        abs(y - p) / s for y, p, s in zip(cal_true, cal_pred, cal_scale)
    )
    q = scores[k - 1]
    return [(p - q * s, p + q * s) for p, s in zip(new_pred, new_scale)]
