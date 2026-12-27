"""i023: Experiment bucket allocation and rebalancing."""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
from typing import Iterable, Mapping, Optional, Sequence, Union

BUCKET_COUNT = 1000

Percentage = Union[int, float, Decimal, Fraction]
IdRange = tuple[int, int]


def _check_int(value: object, what: str, minimum: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{what} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{what} must be at least {minimum}, got {value}")
    return value


def _owner_table(
    groups: Mapping[str, Iterable[int]], universe_size: int
) -> list[Optional[tuple[str]]]:
    """Return owner[id], which is (name,), or None for an id that nobody holds.

    The one-item tuple keeps "nobody" apart from every possible group name.
    """
    _check_int(universe_size, "universe_size", 1)
    owner: list[Optional[tuple[str]]] = [None] * universe_size
    for name, ids in groups.items():
        for bucket in ids:
            # Without this check, -1 would silently address the last slot.
            _check_int(bucket, "bucket id", 0)
            if bucket >= universe_size:
                raise ValueError(f"bucket id {bucket} is out of range")
            if owner[bucket] is not None:
                raise ValueError(f"bucket id {bucket} is assigned twice")
            owner[bucket] = (name,)
    return owner


def unallocated_ids(
    groups: Mapping[str, Iterable[int]], universe_size: int = BUCKET_COUNT
) -> list[int]:
    """Return, in ascending order, every id in 0..universe_size-1 that no group holds.

    Raise ValueError for an invalid id or an id that is assigned twice.
    """
    owner = _owner_table(groups, universe_size)
    return [bucket for bucket, holder in enumerate(owner) if holder is None]


def percentages_to_counts(
    percentages: Mapping[str, Percentage], universe_size: int = BUCKET_COUNT
) -> dict[str, int]:
    """Return the integer number of ids for each group's percentage of all ids.

    The counts add up to the exact total rounded down. See the rounding rule in
    question.md. Raise ValueError for a negative or non-finite percentage, for a
    value that is not a number, or for a sum above 100.
    """
    _check_int(universe_size, "universe_size", 1)
    exact: dict[str, Fraction] = {}
    for name, value in percentages.items():
        if isinstance(value, bool) or not isinstance(
            value, (int, float, Decimal, Fraction)
        ):
            raise ValueError(f"percentage of {name!r} is not a number: {value!r}")
        try:
            # str() turns the float 33.3 into exactly 333/10.
            share = Fraction(str(value)) if isinstance(value, float) else Fraction(value)
        except (ValueError, OverflowError) as error:  # nan or infinity
            raise ValueError(f"percentage of {name!r} is not finite") from error
        if share < 0:
            raise ValueError(f"percentage of {name!r} is negative")
        exact[name] = share * universe_size / 100

    total = sum(exact.values(), Fraction(0))
    if total > universe_size:
        raise ValueError("percentages add up to more than 100")

    counts = {name: value.numerator // value.denominator for name, value in exact.items()}
    missing = total.numerator // total.denominator - sum(counts.values())
    # sorted() is stable, so equal fractions stay in input order.
    by_loss = sorted(exact, key=lambda name: counts[name] - exact[name])
    for name in by_loss[:missing]:
        counts[name] += 1
    return counts


def rebalance(
    groups: Mapping[str, Iterable[int]],
    targets: Mapping[str, int],
    universe_size: int = BUCKET_COUNT,
) -> dict[str, list[int]]:
    """Return each group's ascending ids after the change to the target counts.

    The result has one entry per name in targets, and entry g holds exactly
    targets[g] ids. The rules for which ids stay and move are in question.md.
    Raise ValueError for invalid groups, a current group without a target, an
    invalid target, or a target total above universe_size.
    """
    owner = _owner_table(groups, universe_size)
    for name in groups:
        if name not in targets:
            raise ValueError(f"group {name!r} has no target")
    for name, count in targets.items():
        _check_int(count, f"target of {name!r}", 0)
    if sum(targets.values()) > universe_size:
        raise ValueError("targets add up to more than the number of ids")

    # Pass 1: each group keeps its smallest ids, up to its target.
    need = dict(targets)  # Ids that each group still lacks.
    free: list[int] = []
    released: list[int] = []
    for bucket, holder in enumerate(owner):
        if holder is None:
            free.append(bucket)
        elif need[holder[0]] > 0:
            need[holder[0]] -= 1
        else:
            released.append(bucket)
            owner[bucket] = None

    # Pass 2: fill the gaps from free ids, and then from released ids.
    # The total check above guarantees that the supply is large enough.
    supply = iter(free + released)
    for name, count in need.items():
        for _ in range(count):
            owner[next(supply)] = (name,)

    # Pass 3: read the table in id order, so every list comes out ascending.
    result: dict[str, list[int]] = {name: [] for name in targets}
    for bucket, holder in enumerate(owner):
        if holder is not None:
            result[holder[0]].append(bucket)
    return result


def ids_to_ranges(ids: Iterable[int]) -> list[IdRange]:
    """Return the ids as ascending inclusive (first, last) pairs.

    Consecutive ids share one pair. Raise ValueError for a negative, repeated or
    non-integer id.
    """
    ordered = sorted(_check_int(value, "bucket id", 0) for value in ids)
    ranges: list[IdRange] = []
    for value in ordered:
        if ranges and value == ranges[-1][1]:
            raise ValueError(f"bucket id {value} is repeated")
        if ranges and value == ranges[-1][1] + 1:
            ranges[-1] = (ranges[-1][0], value)
        else:
            ranges.append((value, value))
    return ranges


def _check_ranges(ranges: Iterable[IdRange]) -> list[IdRange]:
    """Return the pairs in ascending order after checking ends and overlaps."""
    ranges = list(ranges)
    for pair in ranges:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"a range needs two ends, got {pair!r}")
        first = _check_int(pair[0], "range start", 0)
        _check_int(pair[1], "range end", first)
    ordered = sorted((pair[0], pair[1]) for pair in ranges)
    for (_, last), (first, _) in zip(ordered, ordered[1:]):
        if first <= last:
            raise ValueError(f"two ranges share bucket id {first}")
    return ordered


def ranges_to_ids(ranges: Sequence[IdRange]) -> list[int]:
    """Return, in ascending order, every id covered by the inclusive pairs.

    Raise ValueError for an invalid or reversed pair, or for two pairs that share
    an id.
    """
    return [
        bucket
        for first, last in _check_ranges(ranges)
        for bucket in range(first, last + 1)
    ]


def resize_range(
    ranges: Mapping[str, IdRange],
    name: str,
    desired_size: int,
    universe_size: int = BUCKET_COUNT,
) -> dict[str, IdRange]:
    """Return the ranges after the named bucket gets exactly desired_size ids.

    Pairs are inclusive. An existing bucket keeps its first id, a new bucket gets
    the lowest first id at which it fits, and size 0 leaves the name out. All other
    buckets stay the same. Raise ValueError for invalid input or when the range
    does not fit.
    """
    _check_int(universe_size, "universe_size", 1)
    _check_int(desired_size, "desired_size", 0)
    ordered = _check_ranges(ranges.values())
    if ordered and ordered[-1][1] >= universe_size:
        raise ValueError(f"bucket id {ordered[-1][1]} is out of range")

    result = {key: (pair[0], pair[1]) for key, pair in ranges.items()}
    if desired_size == 0:
        result.pop(name, None)
        return result

    if name in result:
        first = result[name][0]
        # The range may grow up to the next range or the end of the universe.
        limit = min((lo for lo, _ in ordered if lo > first), default=universe_size)
        if first + desired_size > limit:
            raise ValueError(f"{name!r} cannot grow to {desired_size} ids in place")
    else:
        first = 0
        for lo, last in ordered:
            if first + desired_size <= lo:
                break
            first = last + 1
        if first + desired_size > universe_size:
            raise ValueError(f"no gap holds {desired_size} ids")
    result[name] = (first, first + desired_size - 1)
    return result
