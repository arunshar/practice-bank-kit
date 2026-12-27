"""Set card game: check three cards, and list every set in a collection."""

from __future__ import annotations

from itertools import combinations
from typing import Hashable, Sequence

Card = Sequence[Hashable]
Triple = tuple[int, int, int]


def _check_cards(cards: Sequence[Card]) -> None:
    """Raise ValueError unless all cards share one positive attribute count."""
    if not cards:
        return
    width = len(cards[0])
    if width == 0:
        raise ValueError("a card needs at least one attribute")
    if any(len(card) != width for card in cards):
        raise ValueError("all cards must have the same number of attributes")


def is_set(first: Card, second: Card, third: Card) -> bool:
    """Return True when the three cards form a set.

    Each attribute must be the same on all three cards or different on all
    three. Raise ValueError when the cards have different attribute counts or
    have no attributes.
    """
    _check_cards((first, second, third))
    # Three values hold 1, 2 or 3 distinct ones. Only 2 breaks the rule.
    return all(len({a, b, c}) != 2 for a, b, c in zip(first, second, third))


def find_sets_basic(cards: Sequence[Card]) -> list[Triple]:
    """Return every (i, j, k) with i < j < k whose cards form a set.

    The list is in increasing order. An attribute may take any number of
    distinct values. Raise ValueError when the cards have different attribute
    counts or have no attributes.
    """
    _check_cards(cards)
    return [
        (i, j, k)
        for i, j, k in combinations(range(len(cards)), 3)
        if is_set(cards[i], cards[j], cards[k])
    ]


def _encode(cards: Sequence[Card]) -> list[tuple[int, ...]]:
    """Replace each attribute value with 0, 1 or 2, by first appearance."""
    if not cards:
        return []
    code_of: list[dict[Hashable, int]] = [{} for _ in cards[0]]
    encoded = []
    for card in cards:
        row = []
        for column, value in enumerate(card):
            codes = code_of[column]
            if value not in codes:
                if len(codes) == 3:
                    raise ValueError(
                        f"attribute {column} has more than three values"
                    )
                codes[value] = len(codes)
            row.append(codes[value])
        encoded.append(tuple(row))
    return encoded


def find_sets(cards: Sequence[Card]) -> list[Triple]:
    """Return every (i, j, k) with i < j < k whose cards form a set.

    The list is in increasing order. Raise ValueError when the cards have
    different attribute counts, have no attributes, or show more than three
    distinct values for one attribute.
    """
    _check_cards(cards)
    codes = _encode(cards)
    count = len(codes)
    result: list[Triple] = []
    for i in range(count):
        first = codes[i]
        # Positions to the right of j, grouped by card, largest first.
        later: dict[tuple[int, ...], list[int]] = {}
        row: list[Triple] = []
        for j in range(count - 1, i, -1):
            second = codes[j]
            # The three codes of a valid attribute add up to 0 modulo 3, so
            # the first two cards fix the third one.
            needed = tuple((-a - b) % 3 for a, b in zip(first, second))
            for k in later.get(needed, ()):
                row.append((i, j, k))
            # Add j only after the lookup, so that k > j holds.
            later.setdefault(second, []).append(j)
        # j and k were both visited from right to left.
        row.reverse()
        result.extend(row)
    return result
