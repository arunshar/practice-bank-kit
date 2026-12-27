"""Smallest number of candies for rated children, in a row and in three variants."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import groupby

_ASCII_DIGITS = frozenset("0123456789")


def _check_rating(rating: int) -> None:
    # type() is used so that True and False, which are ints in Python, are rejected.
    if type(rating) is not int:
        raise ValueError(f"a rating must be an integer, got {rating!r}")


def _check_row(ratings: Sequence[int]) -> None:
    if len(ratings) == 0:
        raise ValueError("there must be at least one child")
    for rating in ratings:
        _check_rating(rating)


def _parse_int(token: str) -> int:
    digits = token[1:] if token.startswith("-") else token
    # int() alone would also accept "+5", "1_000" and non-ASCII digits.
    if not digits or not set(digits) <= _ASCII_DIGITS:
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def min_candies(ratings: Sequence[int]) -> int:
    """Return the smallest total number of candies for children in a row.

    Every child gets at least 1, and a child rated strictly higher than a direct
    neighbor gets strictly more than that neighbor. Raise ValueError for an empty
    row or a rating that is not an int. The input is not changed.
    """
    return sum(candy_assignment(ratings))


def candy_assignment(ratings: Sequence[int]) -> list[int]:
    """Return the candies per child, in row order, with the smallest possible total.

    Every child gets at least 1, and a child rated strictly higher than a direct
    neighbor gets strictly more than that neighbor. Raise ValueError for an empty
    row or a rating that is not an int. The input is not changed.
    """
    _check_row(ratings)
    n = len(ratings)
    candies = [1] * n
    # After this pass, every "higher than the left neighbor" rule holds.
    for i in range(1, n):
        if ratings[i] > ratings[i - 1]:
            candies[i] = candies[i - 1] + 1
    # Add the "higher than the right neighbor" rules. max() keeps the left rule true.
    for i in range(n - 2, -1, -1):
        if ratings[i] > ratings[i + 1]:
            candies[i] = max(candies[i], candies[i + 1] + 1)
    return candies


def min_candies_from_text(text: str) -> int:
    """Return the smallest total for a row given as text.

    The first number is the count of children and the rest are their ratings.
    Raise ValueError when a token is not a plain ASCII integer, when the count is
    below 1, or when the number of ratings differs from the count.
    """
    numbers = [_parse_int(token) for token in text.split()]
    if not numbers:
        raise ValueError("the text is empty")
    count, ratings = numbers[0], numbers[1:]
    if count < 1:
        raise ValueError(f"the count must be at least 1, got {count}")
    if len(ratings) != count:
        raise ValueError(f"expected {count} ratings, got {len(ratings)}")
    return min_candies(ratings)


def min_candies_stream(ratings: Iterable[int]) -> int:
    """Return the same total as min_candies for ratings that can be read only once.

    The argument may be any iterable, such as a generator. Raise ValueError when it
    yields nothing or yields a rating that is not an int.
    """
    iterator = iter(ratings)
    try:
        previous = next(iterator)
    except StopIteration:
        raise ValueError("there must be at least one child") from None
    _check_rating(previous)

    total = 1
    up = 0  # Steps in the current strictly rising run.
    down = 0  # Steps in the current strictly falling run.
    peak = 0  # Rising steps that led to the child on top of the falling run.
    for rating in iterator:
        _check_rating(rating)
        if rating > previous:
            up += 1
            down = 0
            peak = up
            total += up + 1
        elif rating == previous:
            up = down = peak = 0
            total += 1
        else:
            up = 0
            down += 1
            # The new child takes 1, and the down - 1 children between the top and
            # the new child move up by 1 each. That adds down candies.
            total += down
            # The top child holds peak + 1. It needs one more only when the falling
            # side has become longer than the rising side.
            if down > peak:
                total += 1
        previous = rating
    return total


def min_candies_circle(ratings: Sequence[int]) -> int:
    """Return the smallest total when the last child also stands next to the first.

    The other rules match min_candies. One child alone gets 1 candy. Raise
    ValueError for an empty circle or a rating that is not an int.
    """
    _check_row(ratings)
    start = min(range(len(ratings)), key=ratings.__getitem__)
    # A lowest-rated child never has to beat a neighbor, so it takes exactly 1.
    # Cut the circle there and put a copy of that child at the far end.
    row = [*ratings[start:], *ratings[:start], ratings[start]]
    return min_candies(row) - 1  # The copy took 1 candy.


def min_candies_equal_match(ratings: Sequence[int]) -> int:
    """Return the smallest total when equal neighbors must also get equal candies.

    The children stand in a row, and the other rules match min_candies. Raise
    ValueError for an empty row or a rating that is not an int.
    """
    _check_row(ratings)
    # Each block of equal neighbors acts as one child who is paid several times.
    blocks = [(rating, len(list(group))) for rating, group in groupby(ratings)]
    per_block = candy_assignment([rating for rating, _ in blocks])
    return sum(candy * size for candy, (_, size) in zip(per_block, blocks))
