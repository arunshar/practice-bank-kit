"""m003: Card game where the player clears a deck with triples that sum to 15."""

from __future__ import annotations

import random
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement
from math import comb
from typing import Callable, NamedTuple, Optional, Sequence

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

# A strategy sees the table and the undealt cards, and it returns three table cards.
# The undealt cards arrive in sorted order, so the strategy cannot learn the deal order.
Strategy = Callable[[Sequence[Card], Sequence[Card]], Optional[Triple]]


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------
# Suits never affect a sum, so a set of cards is stored as nine small counts in one
# integer. Each value owns 4 bits. A count is at most 4, so the top bit of each field
# is free. _GUARD sets those top bits: after (state | _GUARD) - triple, a field loses
# its guard bit exactly when the state holds too few cards of that value.

def _bit(value: int) -> int:
    return 1 << (4 * (value - 1))


_GUARD = sum(8 * _bit(value) for value in range(1, MAX_VALUE + 1))

# The 13 value triples that sum to 15, each with its packed form.
_VALUE_TRIPLES: tuple[tuple[tuple[int, ...], int], ...] = tuple(
    (values, sum(_bit(value) for value in values))
    for values in combinations_with_replacement(range(1, MAX_VALUE + 1), TRIPLE_SIZE)
    if sum(values) == TARGET_SUM
)
_VALUES_OF = {packed: values for values, packed in _VALUE_TRIPLES}


def _pack(cards: Sequence[Card]) -> int:
    return sum(_bit(card.value) for card in cards)


def _size(state: int) -> int:
    total = 0
    while state:
        total += state & 15
        state >>= 4
    return total


def _moves(state: int) -> list[int]:
    guarded = state | _GUARD
    return [p for _, p in _VALUE_TRIPLES if (guarded - p) & _GUARD == _GUARD]


@lru_cache(maxsize=None)
def _most_triples(state: int) -> int:
    """Largest number of disjoint triples inside the packed cards (depth is at most 12)."""
    limit = _size(state) // TRIPLE_SIZE
    best = 0
    for packed in _moves(state):
        best = max(best, 1 + _most_triples(state - packed))
        if best == limit:  # Nothing can beat this, so stop early.
            break
    return best


def _check_cards(cards: Sequence[Card]) -> None:
    for card in cards:
        if not isinstance(card, Card):
            raise ValueError(f"not a Card: {card!r}")
        for number in card:
            if not isinstance(number, int) or isinstance(number, bool):
                raise ValueError(f"value and suit must be integers: {card!r}")
        if not 1 <= card.value <= MAX_VALUE or not 0 <= card.suit < NUM_SUITS:
            raise ValueError(f"value or suit out of range: {card!r}")
    if len(set(cards)) != len(cards):
        raise ValueError("the same card appears more than once")


def _pick_cards(table: Sequence[Card], values: Sequence[int]) -> Triple:
    """Choose table cards that carry the given values."""
    left = list(table)
    chosen = []
    for value in values:
        card = next(card for card in left if card.value == value)
        left.remove(card)
        chosen.append(card)
    return (chosen[0], chosen[1], chosen[2])


# ---------------------------------------------------------------------------
# Part 1: the game and the repaired draw method
# ---------------------------------------------------------------------------

def build_deck() -> list[Card]:
    """Return the 36 different cards, sorted by value and then by suit."""
    return [Card(v, s) for v in range(1, MAX_VALUE + 1) for s in range(NUM_SUITS)]


class CardGame:
    """One game, dealt from the front of deck_order.

    deck_order must be a non-empty sequence of different valid cards. table_size must be
    an integer from 1 to the number of cards. Raise ValueError otherwise.
    """

    def __init__(self, deck_order: Sequence[Card], table_size: int = DEFAULT_TABLE_SIZE) -> None:
        """Deal the first table_size cards to the table."""
        cards = list(deck_order)
        _check_cards(cards)
        if not isinstance(table_size, int) or isinstance(table_size, bool):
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
        """Take three table cards that sum to 15, add 15 points, and deal up to three more.

        Raise ValueError, and change nothing, unless cards holds exactly three different
        cards that all lie on the table and sum to 15.
        """
        # Check everything first, so that a rejected draw leaves the game unchanged.
        chosen = list(cards)
        _check_cards(chosen)
        if len(chosen) != TRIPLE_SIZE:
            raise ValueError("a draw takes exactly three cards")
        if any(card not in self._table for card in chosen):  # This check was missing.
            raise ValueError("every drawn card must lie on the table")
        if sum(card.value for card in chosen) != TARGET_SUM:
            raise ValueError("the drawn cards must sum to 15")
        self._table = [card for card in self._table if card not in chosen]
        self._table += self._stock[:TRIPLE_SIZE]
        self._stock = self._stock[TRIPLE_SIZE:]
        self._score += POINTS_PER_TRIPLE

    def is_over(self) -> bool:
        """Return True when no three table cards sum to 15."""
        return find_triple(self._table) is None

    def is_perfect(self) -> bool:
        """Return True when every card of the deck has been taken."""
        return not self._table and not self._stock


# ---------------------------------------------------------------------------
# Part 2: any valid triple
# ---------------------------------------------------------------------------

def find_triple(cards: Sequence[Card]) -> Optional[Triple]:
    """Return any three different cards that sum to 15, or None when there are none.

    Raise ValueError when a card is invalid or appears twice.
    """
    _check_cards(cards)
    earlier: dict[int, Card] = {}  # value -> one card seen before position j
    for j, second in enumerate(cards):
        for third in cards[j + 1:]:
            first = earlier.get(TARGET_SUM - second.value - third.value)
            if first is not None:
                return (first, second, third)
        earlier[second.value] = second
    return None


def naive_strategy(table: Sequence[Card], undealt: Sequence[Card]) -> Optional[Triple]:
    """Return any valid triple from the table, or None when there is none."""
    return find_triple(table)


# ---------------------------------------------------------------------------
# Part 3: simulation
# ---------------------------------------------------------------------------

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
    """Play until no triple exists and return the finished game.

    Raise ValueError when the strategy returns an illegal draw, or None while a triple exists.
    """
    game = CardGame(deck_order, table_size)
    while not game.is_over():
        choice = strategy(game.table, game.undealt)
        if choice is None:
            raise ValueError("the strategy gave up while a triple exists")
        game.draw_cards(choice)
    return game


def shuffled_decks(num_games: int, seed: int) -> list[list[Card]]:
    """Return num_games shuffled 36-card decks. The same seed gives the same decks.

    Raise ValueError when num_games is not a positive integer.
    """
    if not isinstance(num_games, int) or isinstance(num_games, bool) or num_games < 1:
        raise ValueError("num_games must be a positive integer")
    rng = random.Random(seed)  # A private generator keeps the global one untouched.
    decks = []
    for _ in range(num_games):
        deck = build_deck()
        rng.shuffle(deck)
        decks.append(deck)
    return decks


def evaluate_strategy(
    strategy: Strategy, num_games: int, seed: int, table_size: int = DEFAULT_TABLE_SIZE
) -> Report:
    """Play the decks of shuffled_decks(num_games, seed) and return the Report."""
    perfect = 0
    total = 0
    for deck in shuffled_decks(num_games, seed):
        game = play_game(deck, strategy, table_size)
        perfect += game.is_perfect()
        total += game.score
    return Report(num_games, perfect, total)


# ---------------------------------------------------------------------------
# Part 4: a better strategy that does not know the deal order
# ---------------------------------------------------------------------------

def improved_strategy(table: Sequence[Card], undealt: Sequence[Card]) -> Optional[Triple]:
    """Return a valid triple chosen to raise the perfect-game rate, or None.

    When undealt is empty, following these choices to the end must earn the highest score
    that the table allows. The result must not depend on the order of undealt. Raise
    ValueError when a card is invalid or appears twice across the two arguments.
    """
    _check_cards([*table, *undealt])
    on_table = _pack(table)
    everything_left = on_table + _pack(undealt)
    limit = _size(everything_left) // TRIPLE_SIZE - 1
    best_move, best_count = None, -1
    for packed in _moves(on_table):
        # How many triples could the cards that stay in the game still form?
        count = _most_triples(everything_left - packed)
        if count > best_count:
            best_move, best_count = packed, count
            if count == limit:
                break
    return None if best_move is None else _pick_cards(table, _VALUES_OF[best_move])


# ---------------------------------------------------------------------------
# Variant: the player knows the deal order
# ---------------------------------------------------------------------------

def best_plan_known_order(
    deck_order: Sequence[Card], table_size: int = DEFAULT_TABLE_SIZE
) -> list[Triple]:
    """Return a list of draws, in order, that earns the highest score for this deal order.

    Raise ValueError for the same bad input as CardGame.
    """
    game = CardGame(deck_order, table_size)  # This also validates the input.
    cards = list(deck_order)
    total = len(cards)

    @lru_cache(maxsize=None)
    def rest(position: int) -> int:
        return _pack(cards[position:])

    def after(state: int, position: int, packed: int) -> tuple[int, int]:
        dealt = cards[position:position + TRIPLE_SIZE]
        return state - packed + _pack(dealt), position + len(dealt)

    @lru_cache(maxsize=None)
    def best(state: int, position: int) -> int:
        if position == total:
            return _most_triples(state)  # No more deals, so only the table matters.
        limit = _most_triples(state + rest(position))
        found = 0
        for packed in _moves(state):
            found = max(found, 1 + best(*after(state, position, packed)))
            if found == limit:
                break
        return found

    plan: list[Triple] = []
    state, position = _pack(cards[:table_size]), table_size
    while (goal := best(state, position)) > 0:
        packed = next(p for p in _moves(state) if 1 + best(*after(state, position, p)) == goal)
        draw = _pick_cards(game.table, _VALUES_OF[packed])
        game.draw_cards(draw)
        plan.append(draw)
        state, position = after(state, position, packed)
    return plan


# ---------------------------------------------------------------------------
# Follow-up: starting tables that no strategy can play
# ---------------------------------------------------------------------------

def count_dead_starts(table_size: int = DEFAULT_TABLE_SIZE) -> int:
    """Return how many sets of table_size cards from the 36 contain no triple of sum 15.

    Raise ValueError when table_size is not an integer from 0 to 36.
    """
    deck_size = NUM_SUITS * MAX_VALUE
    if not isinstance(table_size, int) or isinstance(table_size, bool):
        raise ValueError("table_size must be an integer")
    if not 0 <= table_size <= deck_size:
        raise ValueError("table_size must be between 0 and 36")

    def extend(value: int, state: int, needed: int) -> int:
        if _moves(state):  # Adding cards never removes a triple.
            return 0
        if value > MAX_VALUE:
            return 1 if needed == 0 else 0
        return sum(
            comb(NUM_SUITS, copies) * extend(value + 1, state + copies * _bit(value), needed - copies)
            for copies in range(min(NUM_SUITS, needed) + 1)
        )

    return extend(1, 0, table_size)


if __name__ == "__main__":
    for name, player in (("naive", naive_strategy), ("improved", improved_strategy)):
        print(name, evaluate_strategy(player, num_games=1000, seed=15))
