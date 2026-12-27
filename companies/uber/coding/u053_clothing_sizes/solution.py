"""u053: Sort clothing sizes."""

from __future__ import annotations

from typing import Iterable, Sequence


def _rank_by_label(order: Sequence[str]) -> dict[str, int]:
    """Check the order and map each label to its position."""
    if isinstance(order, str):
        raise ValueError("order must be a sequence of labels, not one string")
    ranks: dict[str, int] = {}
    for position, label in enumerate(order):
        if not isinstance(label, str) or not label:
            raise ValueError(f"invalid label in order: {label!r}")
        if label in ranks:
            raise ValueError(f"repeated label in order: {label!r}")
        ranks[label] = position
    return ranks


def _count_known(labels: Iterable[str], ranks: dict[str, int]) -> list[int]:
    """Count the labels at each rank and skip the unknown ones."""
    if isinstance(labels, str):
        raise ValueError("expected a collection of labels, not one string")
    counts = [0] * len(ranks)
    for label in labels:
        if not isinstance(label, str):
            raise ValueError(f"label is not a string: {label!r}")
        rank = ranks.get(label)
        if rank is not None:
            counts[rank] += 1
    return counts


def sort_sizes(sizes: str) -> str:
    """Return the S, M and L characters of sizes, with S first and L last.

    Other characters are left out. Raise ValueError if sizes is not a string.
    """
    if not isinstance(sizes, str):
        raise ValueError("sizes must be a string")
    counts = {"S": 0, "M": 0, "L": 0}
    for size in sizes:
        if size in counts:
            counts[size] += 1
    # A dict keeps insertion order, but the explicit "SML" shows the intent.
    return "".join(size * counts[size] for size in "SML")


def sort_size_labels(labels: Iterable[str], order: Sequence[str]) -> list[str]:
    """Return the labels that appear in order, arranged as order lists them.

    Other labels are left out, and the input does not change. Raise ValueError
    for a label that is not a string, for a plain string in place of a
    collection, and for an order with a repeated, empty or non-string entry.
    """
    ranks = _rank_by_label(order)
    counts = _count_known(labels, ranks)
    result: list[str] = []
    for label, rank in ranks.items():
        result.extend([label] * counts[rank])
    return result


def is_correct_result(
    labels: Iterable[str], result: Iterable[str], order: Sequence[str]
) -> bool:
    """Return True if result is the correct sorted form of labels.

    A correct result follows order and holds every label that appears in order
    as many times as labels does, and nothing else. Raise ValueError for the
    same invalid inputs as sort_size_labels.
    """
    ranks = _rank_by_label(order)
    expected_counts = _count_known(labels, ranks)
    if isinstance(result, str):
        raise ValueError("result must be a collection of labels, not one string")
    result = list(result)
    result_counts = _count_known(result, ranks)  # also checks the types
    previous_rank = -1
    for label in result:
        rank = ranks.get(label)
        if rank is None or rank < previous_rank:
            return False
        previous_rank = rank
    return result_counts == expected_counts


def sort_sizes_in_place(sizes: list[str]) -> None:
    """Reorder a list of "S", "M" and "L" so that S comes first and L last.

    Return None. Raise ValueError for a plain string. Raise ValueError for any
    other entry and leave the list as it was.
    """
    if isinstance(sizes, str):
        raise ValueError("sizes must be a list of letters, not one string")
    # Check everything first, so that a bad entry cannot leave a half-sorted list.
    for size in sizes:
        if size not in ("S", "M", "L"):
            raise ValueError(f"unknown size: {size!r}")

    # Invariant: sizes[:low] is S, sizes[low:current] is M,
    # sizes[current:high + 1] is unread, and sizes[high + 1:] is L.
    low, current, high = 0, 0, len(sizes) - 1
    while current <= high:
        size = sizes[current]
        if size == "S":
            sizes[low], sizes[current] = sizes[current], sizes[low]
            low += 1
            current += 1
        elif size == "M":
            current += 1
        else:
            # The entry that arrives from high is unread, so current stays.
            sizes[current], sizes[high] = sizes[high], sizes[current]
            high -= 1


def sort_garments(
    garments: Iterable[tuple[str, str]], order: Sequence[str]
) -> list[tuple[str, str]]:
    """Return the (name, size) pairs arranged by size, as order lists the sizes.

    Pairs of the same size keep their input order. Pairs whose size is not in
    order are left out. Raise ValueError for a size that is not a string and
    for an invalid order.
    """
    ranks = _rank_by_label(order)
    buckets: list[list[tuple[str, str]]] = [[] for _ in ranks]
    for garment in garments:
        size = garment[1]
        if not isinstance(size, str):
            raise ValueError(f"size is not a string: {size!r}")
        rank = ranks.get(size)
        if rank is not None:
            buckets[rank].append(garment)
    return [garment for bucket in buckets for garment in bucket]
