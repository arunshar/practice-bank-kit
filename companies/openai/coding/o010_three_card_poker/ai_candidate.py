"""Three-card poker: card parsing, hand ranking, discard rules and a logged game.

Every hand is reduced to a tuple that Python can compare directly. The category order
and the discard rule are parameters, so all three parts of the task share one engine.
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Mapping, Optional, Sequence

HAND_SIZE = 3
SUITS = ("S", "H", "D", "C")
RANK_NAMES = {str(n): n for n in range(2, 11)} | {"J": 11, "Q": 12, "K": 13, "A": 14}

# Category names listed from strongest to weakest.
PART1_ORDER = ("three_of_a_kind", "pair", "high_card")
PART2_ORDER = ("three_of_a_kind", "flush", "pair", "high_card")


@dataclass(frozen=True)
class Card:
    """One playing card. rank is 2 to 14 (J=11, Q=12, K=13, A=14), suit is S, H, D or C.

    Raise ValueError for any other rank or suit.
    """

    rank: int
    suit: str

    def __post_init__(self) -> None:
        if type(self.rank) is not int or not 2 <= self.rank <= 14:
            raise ValueError(f"rank must be an integer from 2 to 14, got {self.rank!r}")
        if self.suit not in SUITS:
            raise ValueError(f"suit must be one of {SUITS}, got {self.suit!r}")

    def __str__(self) -> str:
        return _NAME_OF_RANK[self.rank] + self.suit


_NAME_OF_RANK = {value: name for name, value in RANK_NAMES.items()}

Hand = Sequence[Card]
# A discard rule receives (category, cards) and returns True to throw the hand out.
DiscardRule = Callable[[str, tuple[Card, ...]], bool]
Event = tuple


@dataclass
class Player:
    """A named player and the cards received so far, in the order received."""

    name: str
    cards: list[Card] = field(default_factory=list)


def parse_card(text: str) -> Card:
    """Return the card written as rank then suit, such as '10H', 'KD' or 'AS'.

    Raise ValueError for any other text.
    """
    if not isinstance(text, str) or text[:-1] not in RANK_NAMES:
        raise ValueError(f"not a card: {text!r}")
    return Card(RANK_NAMES[text[:-1]], text[-1])


def standard_deck() -> list[Card]:
    """Return the 52 distinct cards, unshuffled."""
    return [Card(rank, suit) for suit in SUITS for rank in range(2, 15)]


def shuffled_deck(seed: Optional[int] = None) -> list[Card]:
    """Return the 52 distinct cards in random order. The same seed gives the same order."""
    deck = standard_deck()
    random.Random(seed).shuffle(deck)
    return deck


def _is_three_of_a_kind(hand: Hand) -> bool:
    return len({card.rank for card in hand}) == 1


def _is_flush(hand: Hand) -> bool:
    return len({card.suit for card in hand}) == 1


def _is_pair(hand: Hand) -> bool:
    return len({card.rank for card in hand}) == 2


_CATEGORY_TESTS: dict[str, Callable[[Hand], bool]] = {
    "three_of_a_kind": _is_three_of_a_kind,
    "flush": _is_flush,
    "pair": _is_pair,
    "high_card": lambda hand: True,
}


def _validate_order(order: Sequence[str]) -> None:
    unknown = [name for name in order if name not in _CATEGORY_TESTS]
    if unknown:
        raise ValueError(f"unknown categories: {unknown}")
    if len(set(order)) != len(order):
        raise ValueError("a category appears twice in the order")
    if not order or order[-1] != "high_card":
        raise ValueError("the order must end with 'high_card'")


def classify(hand: Hand, order: Sequence[str] = PART1_ORDER) -> str:
    """Return the strongest category in order that the three-card hand satisfies.

    Raise ValueError for a hand that does not have three cards or for a bad order.
    """
    _validate_order(order)
    if len(hand) != HAND_SIZE:
        raise ValueError(f"a hand needs {HAND_SIZE} cards, got {len(hand)}")
    for name in order:
        if _CATEGORY_TESTS[name](hand):
            return name
    raise AssertionError("unreachable: every hand is at least a high card")


def _rank_value(card: Card, ace_high: bool) -> int:
    return 1 if card.rank == 14 and not ace_high else card.rank


def _hand_key(hand: Hand, order: Sequence[str], ace_high: bool) -> tuple[int, ...]:
    """Return (category strength, ranks in comparison order). A larger key is a better hand."""
    strength = len(order) - order.index(classify(hand, order))
    counts = Counter(_rank_value(card, ace_high) for card in hand)
    ranks = sorted(counts.elements(), key=lambda rank: (counts[rank], rank), reverse=True)
    return (strength, *ranks)


def compare_hands(
    first: Hand,
    second: Hand,
    order: Sequence[str] = PART1_ORDER,
    ace_high: bool = True,
) -> int:
    """Return 1 if first wins, -1 if second wins, and 0 if the hands are equal."""
    first_key = _hand_key(first, order, ace_high)
    second_key = _hand_key(second, order, ace_high)
    return (first_key > second_key) - (first_key < second_key)


def find_winners(
    hands: Mapping[str, Hand],
    order: Sequence[str] = PART1_ORDER,
    ace_high: bool = True,
) -> list[str]:
    """Return the names of every player who holds the best hand, in mapping order.

    Return an empty list when there are no hands.
    """
    _validate_order(order)
    if not hands:
        return []
    keys = {name: _hand_key(hand, order, ace_high) for name, hand in hands.items()}
    best = max(keys.values())
    return [name for name, key in keys.items() if key == best]


def discard_unless_pair(category: str, cards: tuple[Card, ...]) -> bool:
    """Return True for every hand whose category is not exactly 'pair'."""
    return category != "pair"


def discard_below_pair(category: str, cards: tuple[Card, ...]) -> bool:
    """Return True only for a hand whose category is 'high_card'."""
    return category == "high_card"


class Game:
    """One round of three-card poker that records everything it does.

    deck is in draw order, so deck[0] is dealt first. The caller's deck is not changed.
    Raise ValueError for fewer than two players, a blank or repeated name, a deck with
    fewer than three cards per player, or a bad order.
    """

    def __init__(
        self,
        names: Sequence[str],
        deck: Sequence[Card],
        order: Sequence[str] = PART1_ORDER,
        discard: Optional[DiscardRule] = None,
        ace_high: bool = True,
    ) -> None:
        if len(names) < 2:
            raise ValueError("the game needs at least two players")
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ValueError("every player needs a name that is not blank")
        if len(set(names)) != len(names):
            raise ValueError("player names must be different")
        if len(deck) < HAND_SIZE * len(names):
            raise ValueError("the deck is too small for this many players")
        _validate_order(order)
        self.players = [Player(name) for name in names]
        self._deck = tuple(deck)
        self._order = tuple(order)
        self._discard = discard
        self._ace_high = ace_high
        self._dealt = 0
        self._winners: Optional[list[str]] = None
        self._log: list[Event] = [("start", tuple(names))]

    @property
    def log(self) -> list[Event]:
        """Return a copy of the events so far, oldest first."""
        return list(self._log)

    def deal_card(self) -> tuple[str, Card]:
        """Deal one card to the next player in turn, log it, and return (name, card).

        Raise RuntimeError when every player already has three cards.
        """
        if self._dealt >= HAND_SIZE * len(self.players):
            raise RuntimeError("every player already has three cards")
        player = self.players[self._dealt % len(self.players)]
        card = self._deck[self._dealt]
        player.cards.append(card)
        self._dealt += 1
        self._log.append(("deal", player.name, str(card)))
        return player.name, card

    def check_result(self) -> list[str]:
        """Log hands, discards and the result, then return the winners in seating order.

        The list is empty when every hand is discarded. A second call returns the same
        names and logs nothing. Raise RuntimeError when the deal is not finished.
        """
        if self._winners is not None:
            return list(self._winners)
        if self._dealt < HAND_SIZE * len(self.players):
            raise RuntimeError("the deal is not finished")

        hand_events: list[Event] = []
        discard_events: list[Event] = []
        remaining: dict[str, tuple[Card, ...]] = {}
        for player in self.players:
            cards = tuple(player.cards)
            category = classify(cards, self._order)
            hand_events.append(("hand", player.name, tuple(str(card) for card in cards), category))
            if self._discard is not None and self._discard(category, cards):
                discard_events.append(("discard", player.name, category))
            else:
                remaining[player.name] = cards

        winners = find_winners(remaining, self._order)
        self._log.extend(hand_events)
        self._log.extend(discard_events)
        self._log.append(("winner", tuple(winners)))
        self._winners = winners
        return list(winners)

    def play(self) -> list[Event]:
        """Deal all cards that remain, decide the result, and return the full log."""
        rounds_left = HAND_SIZE - self._dealt // len(self.players)
        for _ in range(rounds_left):
            for _ in self.players:
                self.deal_card()
        self.check_result()
        return self.log


def format_log(events: Sequence[Event]) -> list[str]:
    """Return one readable line per event. Raise ValueError for an unknown event kind."""
    lines: list[str] = []
    for event in events:
        kind = event[0]
        if kind == "start":
            lines.append(f"Game starts: {', '.join(event[1])}")
        elif kind == "deal":
            lines.append(f"{event[1]} receives {event[2]}")
        elif kind == "hand":
            lines.append(f"{event[1]} holds {' '.join(event[2])} ({event[3]})")
        elif kind == "discard":
            lines.append(f"{event[1]} is discarded ({event[2]})")
        elif kind == "winner":
            names = event[1]
            if not names:
                lines.append("No winner")
            elif len(names) == 1:
                lines.append(f"Winner: {names[0]}")
            else:
                lines.append(f"Tie: {', '.join(names)}")
        else:
            raise ValueError(f"unknown event kind: {kind!r}")
    return lines
