"""Fair card shuffling and three small variants (standard library only)."""

import secrets
from collections.abc import Callable, MutableSequence, Sequence
from typing import TypeVar

T = TypeVar("T")

DECK_SIZE = 52


def new_deck() -> list[int]:
    """Return the integers from 1 to 52 in increasing order."""
    return list(range(1, DECK_SIZE + 1))


def _draw(randbelow: Callable[[int], int], bound: int) -> int:
    """Call the source and reject anything outside 0 .. bound - 1."""
    value = randbelow(bound)
    # A negative value would silently index from the end of the list.
    if not isinstance(value, int) or not 0 <= value < bound:
        raise ValueError(f"random source returned {value!r} for bound {bound}")
    return value


def shuffle_deck(
    deck: MutableSequence[T], randbelow: Callable[[int], int] | None = None
) -> None:
    """Reorder deck in place so that all orders are equally likely.

    randbelow(n) must return an integer from 0 to n - 1, each equally likely.
    Without it, the operating system's secure source is used. Returns None.
    Raises ValueError if the source returns a value outside its range.
    """
    source = secrets.randbelow if randbelow is None else randbelow
    # Fisher-Yates: positions after `last` are final. Fill `last` with a card
    # chosen from those not yet placed, which may be the card already there.
    for last in range(len(deck) - 1, 0, -1):
        pick = _draw(source, last + 1)
        deck[last], deck[pick] = deck[pick], deck[last]


def shuffled_copy(
    cards: Sequence[T], randbelow: Callable[[int], int] | None = None
) -> list[T]:
    """Return a new list of the cards in random order, leaving cards unchanged.

    All orders are equally likely. randbelow is as for shuffle_deck.
    """
    result = list(cards)
    shuffle_deck(result, randbelow)
    return result


def deal(
    cards: Sequence[T], k: int, randbelow: Callable[[int], int] | None = None
) -> list[T]:
    """Return k cards from different positions, in random order.

    Every ordered hand is equally likely, and cards is not changed. Raises
    ValueError if k is below 0 or above len(cards). randbelow is as for
    shuffle_deck.
    """
    size = len(cards)
    if not 0 <= k <= size:
        raise ValueError(f"cannot deal {k} cards from {size}")
    source = secrets.randbelow if randbelow is None else randbelow
    # The first k steps of a shuffle. Only positions that changed are stored.
    moved: dict[int, T] = {}
    hand: list[T] = []
    for i in range(k):
        pick = i + _draw(source, size - i)
        hand.append(moved[pick] if pick in moved else cards[pick])
        moved[pick] = moved[i] if i in moved else cards[i]
    return hand


def index_from_bits(n: int, bit: Callable[[], int]) -> int:
    """Return an integer from 0 to n - 1, each equally likely.

    bit() must return 0 or 1 with equal chance, independently on each call.
    Raises ValueError if n is below 1 or if bit() returns another value.
    """
    if n < 1:
        raise ValueError("n must be at least 1")
    width = (n - 1).bit_length()
    while True:
        value = 0
        for _ in range(width):
            b = bit()
            if b not in (0, 1):
                raise ValueError(f"bit source returned {b!r}")
            value = value * 2 + int(b)  # keeps the result an int for 1.0
        # Rejection sampling: folding large values back would favor some results.
        if value < n:
            return value
