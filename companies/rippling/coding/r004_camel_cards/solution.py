"""r004: Camel Cards hand comparison with extensible hand types.

The design has three parts:
- A HandType answers one question: does this hand belong to me?
- A Ruleset holds the hand size and the types from strongest to weakest.
- Every comparison uses one strength value, which is (type strength, cards from last to first).

A new type is a new class plus one position in the list. No comparison code changes.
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
LABELS = "123456789"  # weakest to strongest
LOST = "?"  # marks a card that did not arrive


class HandType(ABC):
    """One category of hand, such as two pair."""

    name: str = ""

    @abstractmethod
    def matches(self, cards: str) -> bool:
        """Return True when the complete hand belongs to this type."""


class _GroupSizes(HandType):
    """A type defined only by how many times each label repeats.

    Two pair in a five-card hand has the sizes (2, 2, 1)."""

    def __init__(self, name: str, *sizes: int) -> None:
        self.name = name
        self.sizes = tuple(sorted(sizes, reverse=True))

    def matches(self, cards: str) -> bool:
        return _group_sizes(cards) == self.sizes

    def reachable(self, masked: str) -> bool:
        """Can the lost cards be filled in so that the hand has exactly these sizes?

        Every known group must fit inside its own target group. Pairing the largest known
        group with the largest target is enough, because swapping any other pairing into
        this one never breaks a fit."""
        known = _group_sizes(masked.replace(LOST, ""))
        return len(known) <= len(self.sizes) and all(
            have <= want for have, want in zip(known, self.sizes))


class Ruleset:
    """A hand size plus the hand types, listed from strongest to weakest."""

    def __init__(self, hand_size: int, hand_types: Sequence[HandType]) -> None:
        if type(hand_size) is not int or not 1 <= hand_size <= len(LABELS):
            raise ValueError(f"hand_size must be an integer from 1 to {len(LABELS)}")
        names = [t.name for t in hand_types]
        if not names or len(set(names)) != len(names) or "" in names:
            raise ValueError("hand types need distinct, non-empty names")
        self.hand_size = hand_size
        self.hand_types = tuple(hand_types)
        # The quick completion is valid only when the listed types split all hands by
        # group sizes, with no overlap and no gap.
        self._only_groups = (
            all(isinstance(t, _GroupSizes) for t in self.hand_types)
            and sorted(t.sizes for t in self.hand_types) == sorted(_partitions(hand_size)))

    def type_names(self) -> list[str]:
        """Return the names of the hand types from strongest to weakest."""
        return [t.name for t in self.hand_types]

    def with_type(self, new_type: HandType, above: str) -> Ruleset:
        """Return a new ruleset in which new_type ranks directly above the named type."""
        names = self.type_names()
        if above not in names:
            raise ValueError(f"unknown hand type {above!r}")
        at = names.index(above)
        return Ruleset(self.hand_size, self.hand_types[:at] + (new_type,) + self.hand_types[at:])

    def hand_type(self, cards: str) -> str:
        """Return the name of the strongest type that a complete hand belongs to."""
        self._check_complete(cards)
        return self.hand_types[self._type_index(cards)].name

    def compare(self, hand1: str, hand2: str) -> int:
        """Return 1 if hand1 wins, -1 if hand2 wins and 0 if they are equal."""
        self._check_complete(hand1)
        self._check_complete(hand2)
        a, b = self._strength(hand1), self._strength(hand2)
        return (a > b) - (a < b)

    def _best_hand(self, partial_hand: str) -> str:
        """Return the strongest complete hand that agrees with the known cards."""
        return self._extreme(self._mask(partial_hand), strongest=True)

    def _worst_hand(self, partial_hand: str) -> str:
        """Return the weakest complete hand that agrees with the known cards."""
        return self._extreme(self._mask(partial_hand), strongest=False)

    def _evaluate_partial(self, hand1: str, hand2: str) -> str:
        """Return the result that the known cards prove, or UNKNOWN."""
        masked1, masked2 = self._mask(hand1), self._mask(hand2)
        if LOST not in masked1 + masked2:
            return _verdict(self.compare(masked1, masked2))
        # A tie needs identical hands. A lost card has nine possible labels, so a tie
        # cannot be certain here, and only the two strict wins remain.
        if self.compare(self._worst_hand(masked1), self._best_hand(masked2)) > 0:
            return HAND_1
        if self.compare(self._worst_hand(masked2), self._best_hand(masked1)) > 0:
            return HAND_2
        return UNKNOWN

    # ----- internals -----

    def _check_complete(self, cards: str) -> None:
        if not isinstance(cards, str) or len(cards) != self.hand_size:
            raise ValueError(f"a hand must be a string of {self.hand_size} cards, got {cards!r}")
        if any(c not in LABELS for c in cards):
            raise ValueError(f"cards must be digits 1 to 9, got {cards!r}")

    def _mask(self, partial: str) -> str:
        """Validate a partial hand and mark its missing trailing cards as lost."""
        if not isinstance(partial, str) or len(partial) > self.hand_size:
            raise ValueError(f"a partial hand has at most {self.hand_size} cards, got {partial!r}")
        if any(c not in LABELS and c != LOST for c in partial):
            raise ValueError(f"cards must be digits 1 to 9 or {LOST!r}, got {partial!r}")
        return partial.ljust(self.hand_size, LOST)

    def _type_index(self, cards: str) -> int:
        for index, hand_type in enumerate(self.hand_types):
            if hand_type.matches(cards):
                return index
        raise ValueError(f"no hand type matches {cards!r}")

    def _strength(self, cards: str) -> tuple[int, str]:
        """A larger value is a stronger hand. The reversed string puts the last card first."""
        return -self._type_index(cards), cards[::-1]

    def _extreme(self, masked: str, strongest: bool) -> str:
        if LOST not in masked:
            return masked
        if self._only_groups:
            return self._extreme_by_groups(masked, strongest)
        # An added type may use any rule, so check every completion.
        pick = max if strongest else min
        return pick(_completions(masked), key=self._strength)

    def _extreme_by_groups(self, masked: str, strongest: bool) -> str:
        types = self.hand_types if strongest else self.hand_types[::-1]
        labels = LABELS[::-1] if strongest else LABELS
        target = next(t for t in types if t.reachable(masked))
        cards = list(masked)
        # The last card matters most in a tie-break, so settle the lost cards from the right.
        for i in range(self.hand_size - 1, -1, -1):
            if cards[i] != LOST:
                continue
            for label in labels:
                cards[i] = label
                if target.reachable("".join(cards)):
                    break
        return "".join(cards)


class Hand:
    """The cards of one player in dealt sequence, under one ruleset."""

    def __init__(self, cards: str, rules: Ruleset) -> None:
        rules._check_complete(cards)
        self.cards = cards
        self.rules = rules

    def hand_type(self) -> str:
        """Return the name of this hand's type."""
        return self.rules.hand_type(self.cards)

    def compare(self, other: Hand) -> int:
        """Return 1 if this hand wins, -1 if the other hand wins and 0 if they are equal."""
        if self.rules.type_names() != other.rules.type_names():
            raise ValueError("the hands use different rules")
        return self.rules.compare(self.cards, other.cards)


def four_card_rules() -> Ruleset:
    """Return the ruleset of the base problem."""
    return Ruleset(4, [
        _GroupSizes("four of a kind", 4),
        _GroupSizes("two pair", 2, 2),  # above three of a kind, unlike normal poker
        _GroupSizes("three of a kind", 3, 1),
        _GroupSizes("one pair", 2, 1, 1),
        _GroupSizes("high card", 1, 1, 1, 1),
    ])


def five_card_rules() -> Ruleset:
    """Return the ruleset of the five-card variant."""
    return Ruleset(5, [
        _GroupSizes("five of a kind", 5),
        _GroupSizes("four of a kind", 4, 1),
        _GroupSizes("full house", 3, 2),
        _GroupSizes("two pair", 2, 2, 1),
        _GroupSizes("three of a kind", 3, 1, 1),
        _GroupSizes("one pair", 2, 1, 1, 1),
        _GroupSizes("high card", 1, 1, 1, 1, 1),
    ])


def evaluate(hand1: str, hand2: str, rules: Optional[Ruleset] = None) -> str:
    """Return HAND_1, HAND_2 or TIE. The default is the four-card ruleset."""
    return _verdict((rules or four_card_rules()).compare(hand1, hand2))


def best_hand(partial_hand: str, rules: Optional[Ruleset] = None) -> str:
    """Return the strongest completion. The default is the five-card ruleset."""
    return (rules or five_card_rules())._best_hand(partial_hand)


def worst_hand(partial_hand: str, rules: Optional[Ruleset] = None) -> str:
    """Return the weakest completion. The default is the five-card ruleset."""
    return (rules or five_card_rules())._worst_hand(partial_hand)


def evaluate_partial(hand1: str, hand2: str, rules: Optional[Ruleset] = None) -> str:
    """Return HAND_1, HAND_2, TIE or UNKNOWN. The default is the four-card ruleset."""
    return (rules or four_card_rules())._evaluate_partial(hand1, hand2)


def _verdict(sign: int) -> str:
    return HAND_1 if sign > 0 else HAND_2 if sign < 0 else TIE


def _group_sizes(cards: str) -> tuple[int, ...]:
    return tuple(sorted(Counter(cards).values(), reverse=True))


def _completions(masked: str) -> Iterator[str]:
    """Every way to replace the lost cards. There are 9 ** (number of lost cards) of them."""
    choices = [LABELS if c == LOST else c for c in masked]
    return ("".join(cards) for cards in product(*choices))


def _partitions(total: int, largest: Optional[int] = None) -> Iterator[tuple[int, ...]]:
    """Every way to split total into sizes that never increase. Total is at most 9 here."""
    if total == 0:
        yield ()
        return
    for first in range(min(total, largest or total), 0, -1):
        for rest in _partitions(total - first, first):
            yield (first,) + rest


if __name__ == "__main__":
    print(evaluate("2332", "2442"), best_hand("99"), worst_hand("99"))
