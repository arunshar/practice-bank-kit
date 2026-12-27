"""n017: fair flips from a biased coin, a uniform draw, and simulation."""

from __future__ import annotations

import math
from concurrent.futures import Executor, ThreadPoolExecutor
from typing import Callable

Coin = Callable[[], int]
Formula = Callable[[int], float]


def _flip(coin: Coin) -> int:
    """Call the coin once and check its answer."""
    side = coin()
    if side not in (0, 1):
        raise ValueError(f"the coin must return 0 or 1, got {side!r}")
    return int(side)


def _check_positive_int(name: str, value: int, smallest: int = 1) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an int of at least {smallest}, got {value!r}")


# Part 1 ---------------------------------------------------------------------


def fair_flip(coin: Coin) -> int:
    """Return 1 (heads) or 0 (tails), each with probability exactly 1/2.

    coin() returns 1 with a fixed unknown probability p, where 0 < p < 1,
    and 0 otherwise. Flip it twice: heads then tails counts as heads, and
    tails then heads counts as tails. Raise ValueError if the coin returns
    anything other than 0 or 1.
    """
    while True:
        # Both flips are new in every round. Reusing one would add bias.
        first, second = _flip(coin), _flip(coin)
        if first != second:
            return first


# Part 2 ---------------------------------------------------------------------


def uniform_1_to_n(n: int, coin: Coin) -> int:
    """Return an integer from 1 to n, each with probability exactly 1/n.

    The coin is the same as in fair_flip, and it is the only random source.
    When n is 1, return 1 without calling the coin. Raise ValueError if n is
    not an int of at least 1 (a bool is not accepted).
    """
    _check_positive_int("n", n)
    width = (n - 1).bit_length()  # smallest k with 2**k >= n
    while True:
        value = 0  # start over completely after a rejected draw
        for _ in range(width):
            value = value * 2 + fair_flip(coin)
        if value < n:
            return value + 1


# Part 3 ---------------------------------------------------------------------


def heads_in_random_flips(n: int, coin: Coin) -> int:
    """Run one trial of the practice distribution and return its value.

    Draw K uniformly from 1 to n, then make K fair flips. Return the number
    of heads. Raise ValueError if n is not an int of at least 1.
    """
    flips = uniform_1_to_n(n, coin)
    return sum(fair_flip(coin) for _ in range(flips))


def _subtotal(n: int, formula: Formula, trials: int, coin: Coin) -> float:
    """Add up formula(X) over the given number of trials."""
    total = 0.0
    for _ in range(trials):
        total += formula(heads_in_random_flips(n, coin))
    return total


def estimate_expectation(n: int, formula: Formula, trials: int, coin: Coin) -> float:
    """Return the average of formula(X) over independent trials.

    Each X comes from one call of heads_in_random_flips(n, coin). Raise
    ValueError if n or trials is not an int of at least 1.
    """
    _check_positive_int("n", n)
    _check_positive_int("trials", trials)
    return _subtotal(n, formula, trials, coin) / trials


# Part 4 ---------------------------------------------------------------------


def _worker(
    n: int, formula: Formula, trials: int, make_coin: Callable[[int], Coin], index: int
) -> float:
    """Run one worker's share. The coin is built here, so nothing is shared."""
    return _subtotal(n, formula, trials, make_coin(index))


def estimate_expectation_parallel(
    n: int,
    formula: Formula,
    trials: int,
    make_coin: Callable[[int], Coin],
    workers: int,
    make_executor: Callable[[int], Executor] = ThreadPoolExecutor,
) -> float:
    """Return the average of formula(X) over trials split between workers.

    Workers are numbered from 0. Worker i uses only the coin make_coin(i).
    Shares differ by at most one trial, and the lower-numbered workers take
    the extra trials. A worker with no trials does not start. The same coins
    give the same answer on every run. An error inside a worker reaches the
    caller. make_executor(count) builds the pool that runs the workers.
    Raise ValueError if n, trials or workers is not an int of at least 1.
    """
    _check_positive_int("n", n)
    _check_positive_int("trials", trials)
    _check_positive_int("workers", workers)
    base, extra = divmod(trials, workers)
    shares = [base + (1 if i < extra else 0) for i in range(min(workers, trials))]
    with make_executor(len(shares)) as pool:
        futures = [
            pool.submit(_worker, n, formula, share, make_coin, i)
            for i, share in enumerate(shares)
        ]
        # Read in worker order, so float rounding does not depend on timing.
        total = sum(future.result() for future in futures)
    # Add subtotals and divide once. Averaging averages is wrong when the
    # shares differ in size.
    return total / trials


# Variants -------------------------------------------------------------------


def estimate_with_error(
    n: int, formula: Formula, trials: int, coin: Coin
) -> tuple[float, float]:
    """Return (mean, standard error) of formula(X) over independent trials.

    The standard error is s / sqrt(trials), where s is the sample standard
    deviation with trials - 1 in the denominator. Raise ValueError if n is
    not an int of at least 1 or trials is not an int of at least 2.
    """
    _check_positive_int("n", n)
    _check_positive_int("trials", trials, smallest=2)
    mean = 0.0
    squares = 0.0  # sum of squared distances from the running mean (Welford)
    for count in range(1, trials + 1):
        value = formula(heads_in_random_flips(n, coin))
        delta = value - mean
        mean += delta / count
        squares += delta * (value - mean)
    return mean, math.sqrt(squares / (trials - 1) / trials)


def estimate_pi(trials: int, grid: int, coin: Coin) -> float:
    """Return an estimate of pi from random cells of a square grid.

    Cut the unit square into grid by grid equal cells. Each trial picks a
    row and a column with uniform_1_to_n and looks at the center of that
    cell. Return 4 times the share of trials whose center lies within
    distance 1 of the corner (0, 0). Raise ValueError if trials or grid is
    not an int of at least 1.
    """
    _check_positive_int("trials", trials)
    _check_positive_int("grid", grid)
    inside = 0
    for _ in range(trials):
        # The center is ((2a - 1) / 2g, (2b - 1) / 2g). Integers avoid rounding.
        a = 2 * uniform_1_to_n(grid, coin) - 1
        b = 2 * uniform_1_to_n(grid, coin) - 1
        if a * a + b * b <= 4 * grid * grid:
            inside += 1
    return 4 * inside / trials
