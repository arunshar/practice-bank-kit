"""Camel Cards: compare two hands under a configurable ranking of hand types.

Each HandType recognizes one category of hand. A Ruleset orders the types from strongest to
weakest and turns every hand into a sortable key, so a new type needs one class and one
position in the ranking. Partial hands are completed directly when the ranking depends only
on group sizes, and by enumeration otherwise.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from itertools import product
from typing import Iterator, Optional, Sequence

HAND_1 = "HAND_1"
HAND_2 = "HAND_2"
TIE = "TIE"
UNKNOWN = "UNKNOWN"

LABELS = "123456789"
LOST = "?"


class HandType(ABC):
    """One category of hand, such as two pair."""

    name: str = ""

    @abstractmethod
    def matches(self, cards: str) -> bool:
        """Return True when the complete hand belongs to this type."""


class GroupType(HandType):
    """A hand type described by its group sizes, for example (2, 2, 1) for two pair."""

    def __init__(self, name: str, sizes: tuple[int, ...]) -> None:
        self.name = name
        self.sizes = sizes

    def matches(self, cards: str) -> bool:
        return group_sizes(cards) == self.sizes

    def can_become(self, known_cards: str) -> bool:
        """Return True when adding cards to known_cards can produce this type."""
        known = group_sizes(known_cards)
        return all(have <= want for have, want in zip(known, self.sizes))


class Ruleset:
    """A hand size and a ranking of hand types, from strongest to weakest."""

    def __init__(self, hand_size: int, hand_types: Sequence[HandType]) -> None:
        if type(hand_size) is not int or not 1 <= hand_size <= len(LABELS):
            raise ValueError(f"hand_size must be an integer from 1 to {len(LABELS)}")
        names = [hand_type.name for hand_type in hand_types]
        if not names:
            raise ValueError("a ruleset needs at least one hand type")
        if "" in names or len(set(names)) != len(names):
            raise ValueError("hand type names must be non-empty and unique")
        self.hand_size = hand_size
        self.hand_types = tuple(hand_types)
        self._groups_only = self._is_full_group_ranking()

    def _is_full_group_ranking(self) -> bool:
        """Return True when the types are exactly the possible splits into group sizes."""
        if not all(isinstance(hand_type, GroupType) for hand_type in self.hand_types):
            return False
        sizes = sorted(hand_type.sizes for hand_type in self.hand_types)
        return sizes == sorted(partitions(self.hand_size, self.hand_size))

    def type_names(self) -> list[str]:
        """Return the type names from strongest to weakest."""
        return [hand_type.name for hand_type in self.hand_types]

    def with_type(self, new_type: HandType, above: str) -> Ruleset:
        """Return a new ruleset with new_type placed directly above the named type."""
        names = self.type_names()
        if above not in names:
            raise ValueError(f"unknown hand type: {above!r}")
        ranking = list(self.hand_types)
        ranking.insert(names.index(above), new_type)
        return Ruleset(self.hand_size, ranking)

    def hand_type(self, cards: str) -> str:
        """Return the name of the strongest type that the hand matches."""
        self.validate(cards)
        return self.hand_types[self._rank(cards)].name

    def compare(self, hand1: str, hand2: str) -> int:
        """Return 1 if hand1 wins, -1 if hand2 wins and 0 for a tie."""
        self.validate(hand1)
        self.validate(hand2)
        key1, key2 = self._key(hand1), self._key(hand2)
        if key1 == key2:
            return 0
        return 1 if key1 > key2 else -1

    def validate(self, cards: str) -> None:
        """Raise ValueError unless cards is a complete hand."""
        if not isinstance(cards, str) or len(cards) != self.hand_size:
            raise ValueError(f"expected a string of {self.hand_size} cards, got {cards!r}")
        if any(card not in LABELS for card in cards):
            raise ValueError(f"cards must be digits from 1 to 9, got {cards!r}")

    def pad(self, partial: str) -> str:
        """Validate a partial hand and mark every missing trailing card with '?'."""
        if not isinstance(partial, str) or len(partial) > self.hand_size:
            raise ValueError(f"expected at most {self.hand_size} cards, got {partial!r}")
        if any(card not in LABELS + LOST for card in partial):
            raise ValueError(f"cards must be digits from 1 to 9 or '?', got {partial!r}")
        return partial.ljust(self.hand_size, LOST)

    def complete(self, partial: str, strongest: bool) -> str:
        """Return the strongest or the weakest complete hand that fits the known cards."""
        padded = self.pad(partial)
        if LOST not in padded:
            return padded
        if self._groups_only:
            return self._complete_by_groups(padded, strongest)
        choices = [LABELS if card == LOST else card for card in padded]
        hands = ("".join(cards) for cards in product(*choices))
        return max(hands, key=self._key) if strongest else min(hands, key=self._key)

    def _complete_by_groups(self, padded: str, strongest: bool) -> str:
        """Pick the best reachable type, then settle the lost cards from newest to oldest."""
        ranking = self.hand_types if strongest else self.hand_types[::-1]
        labels = LABELS[::-1] if strongest else LABELS
        known = padded.replace(LOST, "")
        target = next(hand_type for hand_type in ranking if hand_type.can_become(known))
        cards = list(padded)
        for position in reversed(range(self.hand_size)):
            if cards[position] != LOST:
                continue
            label = next(c for c in labels if target.can_become(known + c))
            cards[position] = label
            known += label
        return "".join(cards)

    def _rank(self, cards: str) -> int:
        for index, hand_type in enumerate(self.hand_types):
            if hand_type.matches(cards):
                return index
        raise ValueError(f"no hand type matches {cards!r}")

    def _key(self, cards: str) -> tuple[int, str]:
        """Return a key that is larger for a stronger hand, with the newest card first."""
        return -self._rank(cards), cards[::-1]


class Hand:
    """One player's cards in dealt sequence, together with the rules in play."""

    def __init__(self, cards: str, rules: Ruleset) -> None:
        rules.validate(cards)
        self.cards = cards
        self.rules = rules

    def hand_type(self) -> str:
        """Return the name of this hand's type."""
        return self.rules.hand_type(self.cards)

    def compare(self, other: Hand) -> int:
        """Return 1 if this hand wins, -1 if the other hand wins and 0 for a tie."""
        if self.rules.hand_size != other.rules.hand_size:
            raise ValueError("cannot compare hands that use different rules")
        return self.rules.compare(self.cards, other.cards)


def four_card_rules() -> Ruleset:
    """Return the ranking for four-card hands."""
    return Ruleset(4, [
        GroupType("four of a kind", (4,)),
        GroupType("two pair", (2, 2)),
        GroupType("three of a kind", (3, 1)),
        GroupType("one pair", (2, 1, 1)),
        GroupType("high card", (1, 1, 1, 1)),
    ])


def five_card_rules() -> Ruleset:
    """Return the ranking for five-card hands."""
    return Ruleset(5, [
        GroupType("five of a kind", (5,)),
        GroupType("four of a kind", (4, 1)),
        GroupType("full house", (3, 2)),
        GroupType("two pair", (2, 2, 1)),
        GroupType("three of a kind", (3, 1, 1)),
        GroupType("one pair", (2, 1, 1, 1)),
        GroupType("high card", (1, 1, 1, 1, 1)),
    ])


def evaluate(hand1: str, hand2: str, rules: Optional[Ruleset] = None) -> str:
    """Return HAND_1, HAND_2 or TIE for two complete hands (four-card rules by default)."""
    result = (rules or four_card_rules()).compare(hand1, hand2)
    if result == 0:
        return TIE
    return HAND_1 if result > 0 else HAND_2


def best_hand(partial_hand: str, rules: Optional[Ruleset] = None) -> str:
    """Return the strongest completion of a partial hand (five-card rules by default)."""
    return (rules or five_card_rules()).complete(partial_hand, strongest=True)


def worst_hand(partial_hand: str, rules: Optional[Ruleset] = None) -> str:
    """Return the weakest completion of a partial hand (five-card rules by default)."""
    return (rules or five_card_rules()).complete(partial_hand, strongest=False)


def evaluate_partial(hand1: str, hand2: str, rules: Optional[Ruleset] = None) -> str:
    """Return the result that the known cards prove, or UNKNOWN (four-card rules by default)."""
    rules = rules or four_card_rules()
    padded1, padded2 = rules.pad(hand1), rules.pad(hand2)
    if LOST not in padded1 and LOST not in padded2:
        return evaluate(padded1, padded2, rules)

    worst1, best1 = rules.complete(padded1, strongest=False), rules.complete(padded1, strongest=True)
    worst2, best2 = rules.complete(padded2, strongest=False), rules.complete(padded2, strongest=True)
    if rules.compare(worst1, best2) >= 0:
        return HAND_1
    if rules.compare(worst2, best1) >= 0:
        return HAND_2
    return UNKNOWN


def group_sizes(cards: str) -> tuple[int, ...]:
    """Return how many times each label appears, from largest to smallest."""
    return tuple(sorted(Counter(cards).values(), reverse=True))


def partitions(total: int, largest: int) -> Iterator[tuple[int, ...]]:
    """Yield every split of total into non-increasing parts of at most largest."""
    if total == 0:
        yield ()
        return
    for first in range(min(total, largest), 0, -1):
        for rest in partitions(total - first, first):
            yield (first, *rest)


if __name__ == "__main__":
    print(evaluate("2332", "2442"))
    print(evaluate("2345", "1345"))
