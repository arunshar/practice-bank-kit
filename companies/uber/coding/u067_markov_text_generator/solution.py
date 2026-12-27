"""u067: learn which token follows which, then generate new text."""

from __future__ import annotations

import math
import random
from bisect import bisect_right
from collections import deque
from itertools import accumulate
from typing import Hashable, Iterable, Optional, Sequence

Token = Hashable


def _check_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a real integer >= minimum."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}: {value!r}")


def _check_float(name: str, value: float, allow_zero: bool) -> None:
    """Raise ValueError unless value is finite and positive (or zero)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number: {value!r}")
    try:
        finite = math.isfinite(value)
    except OverflowError:  # an int that does not fit in a float
        finite = False
    if not finite or value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"{name} is out of range: {value!r}")


class _Row:
    """The followers of one state, with a sampling index built on demand."""

    __slots__ = ("counts", "total", "_tokens", "_ends")

    def __init__(self) -> None:
        self.counts: dict[Token, int] = {}  # keeps first-seen order
        self.total = 0
        self._tokens: list[Token] = []
        self._ends: Optional[list[int]] = None

    def add(self, token: Token) -> None:
        self.counts[token] = self.counts.get(token, 0) + 1
        self.total += 1
        self._ends = None  # the sampling index is now out of date

    def token_for_ticket(self, ticket: int) -> Token:
        if self._ends is None:
            self._tokens = list(self.counts)
            # _ends[i] is the exclusive right end of the interval of token i.
            self._ends = list(accumulate(self.counts.values()))
        # The owner is the first interval whose exclusive end is > ticket.
        return self._tokens[bisect_right(self._ends, ticket)]

    def probabilities(self, temperature: float) -> dict[Token, float]:
        # Work with logs relative to the largest count, so that a small
        # temperature cannot overflow. The largest weight is exactly 1.
        top = math.log(max(self.counts.values()))
        weights = {
            token: math.exp((math.log(count) - top) / temperature)
            for token, count in self.counts.items()
        }
        scale = math.fsum(weights.values())
        return {token: weight / scale for token, weight in weights.items()}

    def draw(self, rng: random.Random, temperature: float) -> Token:
        if temperature == 1:
            # Integer arithmetic: the draw follows the counts exactly.
            return self.token_for_ticket(rng.randrange(self.total))
        likely = {t: p for t, p in self.probabilities(temperature).items() if p > 0}
        return rng.choices(list(likely), weights=list(likely.values()))[0]


class MarkovModel:
    """Predicts the next token from the last `order` tokens.

    Raise ValueError unless order is an integer of at least 1. A token may be
    any hashable value, such as a word or a character.
    """

    def __init__(self, order: int) -> None:
        """Create a model that has seen no data."""
        _check_int("order", order, 1)
        self._order = order
        self._rows: dict[tuple[Token, ...], _Row] = {}
        self._vocabulary: set[Token] = set()

    def train(self, tokens: Iterable[Token]) -> None:
        """Learn from one sequence, in addition to all earlier sequences.

        tokens may be any iterable, and it is read once from start to end. No
        state spans two calls. A sequence of `order` tokens or fewer adds no
        follower.
        """
        window: deque[Token] = deque(maxlen=self._order)
        for token in tokens:
            self._vocabulary.add(token)
            if len(window) == self._order:
                self._rows.setdefault(tuple(window), _Row()).add(token)
            window.append(token)  # the oldest token drops out by itself

    def _row(self, state: Sequence[Token]) -> Optional[_Row]:
        key = tuple(state)
        if len(key) != self._order:
            raise ValueError(f"a state must hold exactly {self._order} tokens")
        return self._rows.get(key)

    def next_counts(self, state: Sequence[Token]) -> dict[Token, int]:
        """Return how often each token followed state in the training data.

        Return an empty dict for a state without a follower. Changes to the
        result do not affect the model. Raise ValueError unless state holds
        exactly `order` tokens.
        """
        row = self._row(state)
        return dict(row.counts) if row else {}

    def token_for_ticket(self, state: Sequence[Token], ticket: int) -> Token:
        """Return the follower of state that owns ticket.

        The followers are taken in the order in which training first showed
        them after this state. The first one owns as many integers from 0 as
        its count, the second one owns the next integers, and so on. Raise
        ValueError if state does not hold exactly `order` tokens, or unless
        ticket is an integer with 0 <= ticket < the sum of the counts.
        """
        row = self._row(state)
        _check_int("ticket", ticket, 0)
        if row is None or ticket >= row.total:
            raise ValueError(f"ticket {ticket} has no owner")
        return row.token_for_ticket(ticket)

    def next_probabilities(
        self, state: Sequence[Token], temperature: float = 1.0
    ) -> dict[Token, float]:
        """Return the probability of each follower of state.

        A follower with count c gets a share proportional to
        c ** (1 / temperature). Return an empty dict for a state without a
        follower. Raise ValueError if state does not hold exactly `order`
        tokens, or unless temperature is finite and positive.
        """
        _check_float("temperature", temperature, allow_zero=False)
        row = self._row(state)
        return row.probabilities(temperature) if row else {}

    def generate(
        self,
        seed: Sequence[Token],
        max_new_tokens: int,
        rng: Optional[random.Random] = None,
        temperature: float = 1.0,
    ) -> list[Token]:
        """Return the seed followed by at most max_new_tokens random tokens.

        Each new token is drawn with the probability that next_probabilities
        gives for the last `order` tokens. Stop early at a state without a
        follower. Use rng for all randomness, or a new generator when it is
        None. Raise ValueError if seed has fewer than `order` tokens, unless
        max_new_tokens is an integer of at least 0, or unless temperature is
        finite and positive.
        """
        _check_int("max_new_tokens", max_new_tokens, 0)
        _check_float("temperature", temperature, allow_zero=False)
        output = list(seed)
        if len(output) < self._order:
            raise ValueError(f"the seed needs at least {self._order} tokens")
        rng = rng if rng is not None else random.Random()
        window = deque(output, maxlen=self._order)
        for _ in range(max_new_tokens):
            row = self._rows.get(tuple(window))
            if row is None:
                break  # dead end: training never showed a follower
            token = row.draw(rng, temperature)
            output.append(token)
            window.append(token)
        return output

    def perplexity(self, tokens: Iterable[Token], alpha: float = 1.0) -> float:
        """Return the perplexity of the model on one held-out sequence.

        Let V be the number of different tokens seen in training. A token t
        after a state s has probability
        (count(s, t) + alpha) / (count(s) + alpha * (V + 1)). The result is
        exp of the mean of -ln(probability) over every token that has `order`
        tokens before it. Return math.inf if any probability is zero or
        undefined. Raise ValueError if tokens has `order` tokens or fewer, or
        unless alpha is finite and at least 0.
        """
        _check_float("alpha", alpha, allow_zero=True)
        slots = len(self._vocabulary) + 1  # one extra slot for unseen tokens
        window: deque[Token] = deque(maxlen=self._order)
        costs: list[float] = []
        for token in tokens:
            if len(window) == self._order:
                row = self._rows.get(tuple(window))
                hits = (row.counts.get(token, 0) if row else 0) + alpha
                total = (row.total if row else 0) + alpha * slots
                # hits > 0 implies total > 0, so both logs are defined.
                costs.append(math.log(total) - math.log(hits) if hits else math.inf)
            window.append(token)
        if not costs:
            raise ValueError(f"need more than {self._order} tokens")
        try:
            return math.exp(math.fsum(costs) / len(costs))
        except OverflowError:
            return math.inf


class FallbackMarkovModel:
    """Predicts the next token from as many recent tokens as it can use.

    The prediction uses the longest ending of the given context that has at
    most `order` tokens and at least one follower in the training data. The
    empty ending counts too, and every training token is a follower of it.
    Raise ValueError unless order is an integer of at least 1.
    """

    def __init__(self, order: int) -> None:
        """Create a model that has seen no data."""
        _check_int("order", order, 1)
        self._order = order
        # Keys of every length from 0 to order share one dict.
        self._rows: dict[tuple[Token, ...], _Row] = {}

    def train(self, tokens: Iterable[Token]) -> None:
        """Learn from one sequence, in addition to all earlier sequences.

        tokens may be any iterable, and it is read once from start to end. No
        context spans two calls.
        """
        window: deque[Token] = deque(maxlen=self._order)
        for token in tokens:
            recent = tuple(window)
            # start == len(recent) gives the empty context.
            for start in range(len(recent) + 1):
                self._rows.setdefault(recent[start:], _Row()).add(token)
            window.append(token)

    def _row(self, context: Sequence[Token]) -> Optional[_Row]:
        recent = tuple(context)
        for start in range(max(0, len(recent) - self._order), len(recent) + 1):
            row = self._rows.get(recent[start:])
            if row is not None:
                return row
        return None

    def next_counts(self, context: Sequence[Token]) -> dict[Token, int]:
        """Return the follower counts of the ending that the model uses.

        context may have any length. Return an empty dict only when the model
        has seen no token at all.
        """
        row = self._row(context)
        return dict(row.counts) if row else {}

    def generate(
        self,
        seed: Sequence[Token],
        max_new_tokens: int,
        rng: Optional[random.Random] = None,
    ) -> list[Token]:
        """Return the seed followed by max_new_tokens random tokens.

        Each new token is drawn in proportion to next_counts of the output so
        far. The seed may have any length. Return only the seed when the model
        has seen no token. Use rng for all randomness, or a new generator when
        it is None. Raise ValueError unless max_new_tokens is an integer of at
        least 0.
        """
        _check_int("max_new_tokens", max_new_tokens, 0)
        rng = rng if rng is not None else random.Random()
        output = list(seed)
        window = deque(output, maxlen=self._order)
        for _ in range(max_new_tokens):
            row = self._row(window)
            if row is None:
                break
            token = row.draw(rng, 1)
            output.append(token)
            window.append(token)
        return output
