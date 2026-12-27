"""Beam search over a supplied next-token function, plus its variants."""

from __future__ import annotations

import heapq
import math
from typing import Callable, Iterable, List, NamedTuple, Sequence, Set, Tuple

Tokens = Tuple[int, ...]
TokenScores = Iterable[Tuple[int, float]]
NextTokenFn = Callable[[List[int]], TokenScores]


class Hypothesis(NamedTuple):
    """One generated sequence.

    tokens: the generated token ids, without the start tokens. A finished
        sequence includes the stop token as its last entry.
    log_prob: the sum of the log probabilities of those tokens.
    score: the number used to rank results. It equals log_prob unless the
        function that made the result says otherwise.
    finished: True when the last token is the stop token.
    """

    tokens: Tokens
    log_prob: float
    score: float
    finished: bool


def beam_search(
    next_token_fn: NextTokenFn,
    start_tokens: Sequence[int],
    beam_size: int,
    max_tokens: int,
    stop_token: int,
) -> List[Hypothesis]:
    """Return at most beam_size sequences, best score first.

    next_token_fn(sequence) receives a list with the start tokens plus the
    generated tokens, and returns (token, log probability) pairs. A finished
    sequence is never extended, keeps its score, and competes with the longer
    sequences for the beam_size places at every step. Equal scores go to the
    lexicographically smaller token tuple. Return an empty list if no sequence
    survives. Raise ValueError on invalid input.
    """
    return beam_search_normalized(
        next_token_fn, start_tokens, beam_size, max_tokens, stop_token, 0.0
    )


def beam_search_normalized(
    next_token_fn: NextTokenFn,
    start_tokens: Sequence[int],
    beam_size: int,
    max_tokens: int,
    stop_token: int,
    alpha: float,
) -> List[Hypothesis]:
    """Return the ranked sequences for score = log_prob / len(tokens) ** alpha.

    The score decides both which sequences keep a place at each step and the
    final order. alpha must lie in [0, 1]. The other rules match beam_search.
    """
    start = _check_arguments(start_tokens, beam_size, max_tokens, stop_token)
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise ValueError("alpha must be a number")
    if not 0.0 <= alpha <= 1.0:  # also rejects NaN
        raise ValueError("alpha must lie in [0, 1]")

    # The beam stays in lexicographic token order, and no entry is a prefix of
    # another one: live entries share one length and hold no stop token, and a
    # finished entry holds it only at the end. So (parent index, token) sorts
    # exactly like the full token tuple, and ties need no tuple per candidate.
    beam: List[Hypothesis] = [Hypothesis((), 0.0, 0.0, False)]

    for length in range(1, max_tokens + 1):
        if all(entry.finished for entry in beam):  # also true for an empty beam
            break
        divisor = length ** alpha
        best = _BestCandidates(beam_size)
        for index, entry in enumerate(beam):
            if entry.finished:
                best.offer(entry.score, index, -1, entry.log_prob)  # unchanged
                continue
            for token, value in _read_pairs(next_token_fn, start, entry.tokens):
                total = entry.log_prob + value
                best.offer(total / divisor, index, token, total)

        next_beam: List[Hypothesis] = []
        for score, index, token, total in best.in_token_order():
            entry = beam[index]
            if not entry.finished:
                entry = Hypothesis(
                    entry.tokens + (token,), total, score, token == stop_token
                )
            next_beam.append(entry)
        beam = next_beam

    return sorted(beam, key=_rank)


def beam_search_separate_finished(
    next_token_fn: NextTokenFn,
    start_tokens: Sequence[int],
    beam_size: int,
    max_tokens: int,
    stop_token: int,
    num_results: int,
) -> List[Hypothesis]:
    """Return up to num_results finished sequences, best score first.

    At each step the beam_size best one-token extensions are kept. A sequence
    that finishes uses a place only in the step where it finishes, and after
    that no longer sequence can push it out except by ranking above it in the
    result. If nothing finished, return up to num_results of the unfinished
    sequences of max_tokens tokens. Ties and errors match beam_search.
    """
    start = _check_arguments(start_tokens, beam_size, max_tokens, stop_token)
    _check_positive("num_results", num_results)

    finished: List[Hypothesis] = []  # at most num_results entries, ranked
    live: List[Hypothesis] = [Hypothesis((), 0.0, 0.0, False)]  # token order

    for _ in range(max_tokens):
        best = _BestCandidates(beam_size)
        for index, entry in enumerate(live):
            for token, value in _read_pairs(next_token_fn, start, entry.tokens):
                total = entry.log_prob + value
                best.offer(total, index, token, total)

        next_live: List[Hypothesis] = []
        for score, index, token, total in best.in_token_order():
            is_finished = token == stop_token
            grown = Hypothesis(live[index].tokens + (token,), total, score, is_finished)
            (finished if is_finished else next_live).append(grown)
        finished.sort(key=_rank)
        del finished[num_results:]
        live = next_live

        if not live:
            break
        # A total never rises, so no descendant can score above its live
        # parent. An equal score could still win on the tie rule, so the
        # comparison is strict.
        if len(finished) == num_results and finished[-1].score > max(
            entry.score for entry in live
        ):
            break

    return finished or sorted(live, key=_rank)[:num_results]


def from_probabilities(probability_fn: NextTokenFn) -> NextTokenFn:
    """Return a next_token_fn for a model that gives plain probabilities.

    probability_fn(sequence) returns (token, probability) pairs with each
    probability in [0, 1]. The returned function gives (token, log probability)
    pairs, and probability 0 becomes -inf. Raise ValueError for other values.
    """

    def next_token_fn(sequence: List[int]) -> List[Tuple[int, float]]:
        pairs = list(probability_fn(sequence))
        if any(not 0.0 <= p <= 1.0 for _, p in pairs):  # also rejects NaN
            raise ValueError("probabilities must lie in [0, 1]")
        return [(token, math.log(p) if p > 0.0 else -math.inf) for token, p in pairs]

    return next_token_fn


def from_logits(logits_fn: Callable[[List[int]], Sequence[float]]) -> NextTokenFn:
    """Return a next_token_fn for a model that gives one raw logit per token id.

    logits_fn(sequence) returns a list, and entry t is the logit of token t.
    The returned function gives (token, log of the softmax probability) pairs.
    A logit of -inf marks a token that cannot come next. Raise ValueError for
    NaN or +inf.
    """

    def next_token_fn(sequence: List[int]) -> List[Tuple[int, float]]:
        logits = list(logits_fn(sequence))
        if any(not value < math.inf for value in logits):  # also rejects NaN
            raise ValueError("logits must be below +inf and not NaN")
        largest = max(logits, default=-math.inf)
        if largest == -math.inf:
            return []  # no token is possible
        # Subtracting the largest logit first keeps exp() from overflowing.
        # The sum is then at least 1, so every result is at most 0.
        log_sum = math.log(math.fsum(math.exp(v - largest) for v in logits))
        return [(token, v - largest - log_sum) for token, v in enumerate(logits)]

    return next_token_fn


class _BestCandidates:
    """Keep the k best (score, parent index, token, total) candidates."""

    def __init__(self, k: int) -> None:
        self._k = k
        self._heap: List[Tuple[float, int, int, float]] = []

    def offer(self, score: float, index: int, token: int, total: float) -> None:
        # The heap root is the worst kept entry: the lowest score, and among
        # equal scores the largest (index, token). Negation gives that order.
        entry = (score, -index, -token, total)
        if len(self._heap) < self._k:
            heapq.heappush(self._heap, entry)
        elif entry > self._heap[0]:
            heapq.heapreplace(self._heap, entry)

    def in_token_order(self) -> List[Tuple[float, int, int, float]]:
        kept = [(s, -index, -token, total) for s, index, token, total in self._heap]
        return sorted(kept, key=lambda item: (item[1], item[2]))


def _rank(entry: Hypothesis) -> Tuple[float, Tokens]:
    return (-entry.score, entry.tokens)


def _read_pairs(
    next_token_fn: NextTokenFn, start: Tokens, tokens: Tokens
) -> Iterable[Tuple[int, float]]:
    """Call the model once and yield the possible pairs after checking them."""
    seen: Set[int] = set()
    for token, value in next_token_fn([*start, *tokens]):
        if not _is_token(token):
            raise ValueError("token ids must be non-negative integers")
        if token in seen:
            raise ValueError("next_token_fn returned the same token twice")
        seen.add(token)
        if not value <= 0.0:  # also rejects NaN
            raise ValueError("log probabilities must be <= 0 and not NaN")
        if value != -math.inf:
            yield token, value


def _is_token(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _check_positive(name: str, value: object) -> None:
    if not _is_token(value) or value == 0:
        raise ValueError(f"{name} must be a positive integer")


def _check_arguments(
    start_tokens: Sequence[int], beam_size: int, max_tokens: int, stop_token: int
) -> Tokens:
    _check_positive("beam_size", beam_size)
    _check_positive("max_tokens", max_tokens)
    start = tuple(start_tokens)
    if not all(_is_token(token) for token in (stop_token, *start)):
        raise ValueError("token ids must be non-negative integers")
    return start
