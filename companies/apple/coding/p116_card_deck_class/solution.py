"""Playing cards, a deck that shuffles and draws, and three variants."""

import secrets
from collections.abc import Callable
from dataclasses import dataclass

RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")
SUITS = ("C", "D", "H", "S")


@dataclass(frozen=True)
class Card:
    """One playing card. str(card) is its rank followed by its suit, such as "10H"."""

    rank: str
    suit: str

    def __post_init__(self) -> None:
        """Raise ValueError for an unknown rank or suit."""
        if self.rank not in RANKS:
            raise ValueError(f"unknown rank: {self.rank!r}")
        if self.suit not in SUITS:
            raise ValueError(f"unknown suit: {self.suit!r}")

    def __str__(self) -> str:
        return self.rank + self.suit

    def __lt__(self, other: object) -> bool:
        """Return True if this card comes before other, by rank and then by suit."""
        if not isinstance(other, Card):
            return NotImplemented
        return self._key() < other._key()

    def _key(self) -> tuple[int, int]:
        # Positions, because the text "10" sorts before "2" and "A" before "K".
        return RANKS.index(self.rank), SUITS.index(self.suit)


class Deck:
    """A 52-card deck. A fresh deck draws 2C, 2D, 2H, 2S, 3C and so on."""

    def __init__(self, randbelow: Callable[[int], int] | None = None) -> None:
        """Start with all 52 cards.

        randbelow(n) must return an integer from 0 to n - 1, each equally likely.
        Without it, the operating system's secure source is used.
        """
        self._randbelow = secrets.randbelow if randbelow is None else randbelow
        # The top of the deck is the end of the list, so a draw shifts nothing.
        self._pile = [Card(r, s) for r in reversed(RANKS) for s in reversed(SUITS)]

    def _pick(self, bound: int) -> int:
        """Call the source and reject anything outside 0 .. bound - 1."""
        value = self._randbelow(bound)
        # A negative value would silently index from the end of the list.
        if not isinstance(value, int) or not 0 <= value < bound:
            raise ValueError(f"random source returned {value!r} for bound {bound}")
        return value

    def shuffle(self) -> None:
        """Put the remaining cards in random order, all orders equally likely."""
        # Fisher-Yates: cards after `last` are final. Position `last` receives one
        # of the cards not yet placed, which may be the card already there.
        for last in range(len(self._pile) - 1, 0, -1):
            pick = self._pick(last + 1)
            self._pile[last], self._pile[pick] = self._pile[pick], self._pile[last]

    def draw(self) -> str:
        """Remove the top card and return its text, or "" if the deck is empty."""
        return str(self._pile.pop()) if self._pile else ""

    def order(self) -> list[str]:
        """Return the remaining cards by rank, then suit. The draw order is unchanged."""
        return [str(card) for card in sorted(self._pile)]

    def size(self) -> int:
        """Return the number of cards still in the deck."""
        return len(self._pile)


class QuickShuffleDeck(Deck):
    """Variant 1: a Deck with the same behavior, whose shuffle() takes constant time."""

    def __init__(self, randbelow: Callable[[int], int] | None = None) -> None:
        """Start with all 52 cards. randbelow is as for Deck."""
        super().__init__(randbelow)
        self._random_order = False

    def shuffle(self) -> None:
        """Make all orders of the remaining cards equally likely."""
        # Only record the wish. Each later draw then chooses its card at random.
        self._random_order = True

    def draw(self) -> str:
        """Remove the top card and return its text, or "" if the deck is empty."""
        if self._random_order and len(self._pile) > 1:
            pick = self._pick(len(self._pile))
            self._pile[pick], self._pile[-1] = self._pile[-1], self._pile[pick]
        return super().draw()


def _require_count(name: str, value: object, least: int) -> None:
    """Raise ValueError unless value is an integer (no boolean) of at least `least`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be an integer of at least {least}")


def deal_hands(deck: Deck, players: int, cards_each: int) -> list[list[str]]:
    """Variant 2: return one list of drawn cards per player, one card at a time in turn.

    Raises ValueError, and draws nothing, if players is below 1, if cards_each is
    below 0, if either is not an integer, or if the deck holds too few cards.
    """
    _require_count("players", players, 1)
    _require_count("cards_each", cards_each, 0)
    if players * cards_each > deck.size():
        raise ValueError(f"{deck.size()} cards are too few for this deal")
    hands: list[list[str]] = [[] for _ in range(players)]
    for _ in range(cards_each):
        for hand in hands:
            hand.append(deck.draw())
    return hands


def index_from_bits(n: int, bit: Callable[[], int]) -> int:
    """Variant 3: return an integer from 0 to n - 1, each equally likely.

    bit() must return 0 or 1 with equal chance, independently on each call.
    Raises ValueError if n is not an integer of at least 1, or if bit() returns
    another value.
    """
    _require_count("n", n, 1)
    width = (n - 1).bit_length()
    while True:
        value = 0
        for _ in range(width):
            b = bit()
            if b not in (0, 1):
                raise ValueError(f"bit source returned {b!r}")
            value = value * 2 + int(b)
        # Rejection sampling: folding large values back would favor some results.
        if value < n:
            return value
