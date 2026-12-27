"""Card game where the player clears a 36-card deck with triples that sum to 15.

The module holds the game itself, a naive and an improved strategy, a seeded simulator,
an exact planner for a known deal order, and a counter for starting tables with no move.
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement
from math import comb
from typing import Callable, Iterable, NamedTuple, Optional, Sequence

TARGET_SUM = 15
TRIPLE_SIZE = 3
POINTS_PER_TRIPLE = 15
NUM_SUITS = 4
MAX_VALUE = 9
DEFAULT_TABLE_SIZE = 16


class Card(NamedTuple):
    """One card, with a value from 1 to 9 and a suit from 0 to 3."""

    value: int
    suit: int


Triple = tuple[Card, Card, Card]
Strategy = Callable[[Sequence[Card], Sequence[Card]], Optional[Triple]]

# Suits never affect a sum, so the search works on nine counts, one for each value.
Counts = tuple[int, ...]
Values = tuple[int, int, int]

VALUE_TRIPLES: tuple[Values, ...] = tuple(
    values
    for values in combinations_with_replacement(range(1, MAX_VALUE + 1), TRIPLE_SIZE)
    if sum(values) == TARGET_SUM
)


def _is_int(number: object) -> bool:
    return isinstance(number, int) and not isinstance(number, bool)


def _validate_cards(cards: Sequence[Card]) -> None:
    """Raise ValueError unless all cards are valid and different."""
    for card in cards:
        if not isinstance(card, Card):
            raise ValueError(f"not a Card: {card!r}")
        if not _is_int(card.value) or not _is_int(card.suit):
            raise ValueError(f"value and suit must be integers: {card!r}")
        if not 1 <= card.value <= MAX_VALUE or not 0 <= card.suit < NUM_SUITS:
            raise ValueError(f"value or suit out of range: {card!r}")
    if len(set(cards)) != len(cards):
        raise ValueError("the same card appears more than once")


def _count_values(cards: Iterable[Card]) -> Counts:
    tally = Counter(card.value for card in cards)
    return tuple(tally[value] for value in range(1, MAX_VALUE + 1))


def _add(left: Counts, right: Counts) -> Counts:
    return tuple(a + b for a, b in zip(left, right))


def _remove(counts: Counts, values: Values) -> Counts:
    left = list(counts)
    for value in values:
        left[value - 1] -= 1
    return tuple(left)


@lru_cache(maxsize=None)
def _legal_triples(counts: Counts) -> tuple[Values, ...]:
    """Return the value triples that these counts can supply."""
    return tuple(
        values
        for values in VALUE_TRIPLES
        if all(counts[value - 1] >= values.count(value) for value in values)
    )


@lru_cache(maxsize=None)
def _most_triples(counts: Counts) -> int:
    """Return the largest number of disjoint triples that these counts can form.

    The search is recursive, and the results are memoized.
    """
    limit = sum(counts) // TRIPLE_SIZE
    if limit == 0:
        return 0
    lowest = next(value for value in range(1, MAX_VALUE + 1) if counts[value - 1])
    best = 0
    for values in _legal_triples(counts):
        if values[0] != lowest:
            continue
        best = max(best, 1 + _most_triples(_remove(counts, values)))
        if best == limit:
            break
    return best


def _pick_cards(table: Sequence[Card], values: Values) -> Triple:
    """Choose different table cards that carry the given values."""
    left = list(table)
    chosen = []
    for value in values:
        card = next(card for card in left if card.value == value)
        left.remove(card)
        chosen.append(card)
    return (chosen[0], chosen[1], chosen[2])


def build_deck() -> list[Card]:
    """Return the 36 different cards, sorted by value and then by suit."""
    return [Card(value, suit) for value in range(1, MAX_VALUE + 1) for suit in range(NUM_SUITS)]


class CardGame:
    """One game, dealt from the front of deck_order."""

    def __init__(self, deck_order: Sequence[Card], table_size: int = DEFAULT_TABLE_SIZE) -> None:
        """Deal the first table_size cards. Raise ValueError for a bad deck or size."""
        cards = list(deck_order)
        _validate_cards(cards)
        if not _is_int(table_size):
            raise ValueError("table_size must be an integer")
        if not 1 <= table_size <= len(cards):
            raise ValueError("table_size must be between 1 and the number of cards")
        self._table = cards[:table_size]
        self._stock = cards[table_size:]
        self._score = 0

    @property
    def table(self) -> tuple[Card, ...]:
        """Return the cards on the table, oldest first."""
        return tuple(self._table)

    @property
    def undealt(self) -> tuple[Card, ...]:
        """Return the undealt cards in sorted order, which hides the deal order."""
        return tuple(sorted(self._stock))

    @property
    def score(self) -> int:
        """Return the points earned so far."""
        return self._score

    def draw_cards(self, cards: Sequence[Card]) -> None:
        """Take three table cards that sum to 15, score them, and deal replacements.

        Raise ValueError, and change nothing, when the draw is illegal.
        """
        chosen = list(cards)
        _validate_cards(chosen)
        if len(chosen) != TRIPLE_SIZE:
            raise ValueError("a draw takes exactly three cards")
        if not set(chosen) <= set(self._table):
            raise ValueError("every drawn card must lie on the table")
        if sum(card.value for card in chosen) != TARGET_SUM:
            raise ValueError("the drawn cards must sum to 15")

        self._table = [card for card in self._table if card not in chosen]
        if len(self._stock) >= TRIPLE_SIZE:
            self._table.extend(self._stock[:TRIPLE_SIZE])
            self._stock = self._stock[TRIPLE_SIZE:]
        self._score += POINTS_PER_TRIPLE

    def is_over(self) -> bool:
        """Return True when no three table cards sum to 15."""
        return find_triple(self._table) is None

    def is_perfect(self) -> bool:
        """Return True when every card of the deck has been taken."""
        return not self._table and not self._stock


def find_triple(cards: Sequence[Card]) -> Optional[Triple]:
    """Return any three different cards that sum to 15, or None when there are none."""
    _validate_cards(cards)
    seen: dict[int, Card] = {}
    for index, second in enumerate(cards):
        for third in cards[index + 1:]:
            first = seen.get(TARGET_SUM - second.value - third.value)
            if first is not None:
                return (first, second, third)
        seen[second.value] = second
    return None


def naive_strategy(table: Sequence[Card], undealt: Sequence[Card]) -> Optional[Triple]:
    """Return any valid triple from the table, or None when there is none."""
    return find_triple(table)


@dataclass(frozen=True)
class Report:
    """The result of a batch of games."""

    games: int
    perfect_games: int
    total_score: int

    @property
    def perfect_rate(self) -> float:
        """Return the share of games that were perfect, from 0.0 to 1.0."""
        return self.perfect_games / self.games

    @property
    def average_score(self) -> float:
        """Return the mean score per game."""
        return self.total_score / self.games


def play_game(
    deck_order: Sequence[Card], strategy: Strategy, table_size: int = DEFAULT_TABLE_SIZE
) -> CardGame:
    """Play until no triple exists and return the finished game."""
    game = CardGame(deck_order, table_size)
    while not game.is_over():
        choice = strategy(game.table, game.undealt)
        if choice is None:
            raise ValueError("the strategy gave up while a triple exists")
        game.draw_cards(choice)
    return game


def shuffled_decks(num_games: int, seed: int) -> list[list[Card]]:
    """Return num_games shuffled decks. The same seed gives the same decks."""
    if not _is_int(num_games) or num_games < 1:
        raise ValueError("num_games must be a positive integer")
    rng = random.Random(seed)
    decks = []
    for _ in range(num_games):
        deck = build_deck()
        rng.shuffle(deck)
        decks.append(deck)
    return decks


def evaluate_strategy(
    strategy: Strategy, num_games: int, seed: int, table_size: int = DEFAULT_TABLE_SIZE
) -> Report:
    """Play num_games seeded games with the strategy and summarize the results."""
    games = [play_game(deck, strategy) for deck in shuffled_decks(num_games, seed)]
    return Report(
        games=num_games,
        perfect_games=sum(game.is_perfect() for game in games),
        total_score=sum(game.score for game in games),
    )


def improved_strategy(table: Sequence[Card], undealt: Sequence[Card]) -> Optional[Triple]:
    """Return the triple that leaves the most triples in the cards still in the game."""
    _validate_cards([*table, *undealt])
    on_table = _count_values(table)
    remaining = _add(on_table, _count_values(undealt))
    options = _legal_triples(on_table)
    if not options:
        return None
    best = max(options, key=lambda values: _most_triples(_remove(remaining, values)))
    return _pick_cards(table, best)


def best_plan_known_order(
    deck_order: Sequence[Card], table_size: int = DEFAULT_TABLE_SIZE
) -> list[Triple]:
    """Return a list of draws that earns the highest score for this deal order."""
    game = CardGame(deck_order, table_size)
    cards = list(deck_order)

    def advance(counts: Counts, position: int, values: Values) -> tuple[Counts, int]:
        dealt = cards[position:position + TRIPLE_SIZE]
        return _add(_remove(counts, values), _count_values(dealt)), position + len(dealt)

    @lru_cache(maxsize=None)
    def best(counts: Counts, position: int) -> int:
        limit = _most_triples(_add(counts, _count_values(cards[position:])))
        if position == len(cards):
            return limit
        found = 0
        for values in _legal_triples(counts):
            found = max(found, 1 + best(*advance(counts, position, values)))
            if found >= limit:
                break
        return found

    plan: list[Triple] = []
    counts, position = _count_values(cards[:table_size]), table_size
    while (goal := best(counts, position)) > 0:
        values = next(
            option
            for option in _legal_triples(counts)
            if 1 + best(*advance(counts, position, option)) == goal
        )
        draw = _pick_cards(game.table, values)
        game.draw_cards(draw)
        plan.append(draw)
        counts, position = advance(counts, position, values)
    return plan


def count_dead_starts(table_size: int = DEFAULT_TABLE_SIZE) -> int:
    """Return how many sets of table_size cards from the 36 contain no triple of sum 15."""
    if not _is_int(table_size):
        raise ValueError("table_size must be an integer")
    if not 0 <= table_size <= NUM_SUITS * MAX_VALUE:
        raise ValueError("table_size must be between 0 and 36")

    def extend(chosen: Counts, needed: int) -> int:
        padded = chosen + (0,) * (MAX_VALUE - len(chosen))
        if _legal_triples(padded):
            return 0
        if len(chosen) == MAX_VALUE:
            return 1 if needed == 0 else 0
        return sum(
            comb(NUM_SUITS, copies) * extend(chosen + (copies,), needed - copies)
            for copies in range(min(NUM_SUITS, needed) + 1)
        )

    return extend((), table_size)


if __name__ == "__main__":
    for name, player in (("naive", naive_strategy), ("improved", improved_strategy)):
        print(name, evaluate_strategy(player, num_games=1000, seed=15))
