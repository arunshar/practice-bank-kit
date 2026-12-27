"""Beam search over a next-token scoring function, plus three variants."""

from __future__ import annotations

import heapq
import math
from typing import Callable, List, NamedTuple, Optional, Sequence, Tuple

Tokens = Tuple[int, ...]
NextLogProbs = Callable[[Tokens], Sequence[float]]
NextLogProbsBatch = Callable[[List[Tokens]], Sequence[Sequence[float]]]


class Hypothesis(NamedTuple):
    """One generated sequence.

    tokens: the generated token ids, without the prompt. A finished sequence
        includes the end token as its last entry.
    log_prob: the sum of the log probabilities of those tokens.
    score: the number used to rank results. It equals log_prob unless the
        function that made the result says otherwise.
    finished: True when the last token is the end token.
    """

    tokens: Tokens
    log_prob: float
    score: float
    finished: bool


def beam_search(
    next_log_probs: NextLogProbs,
    end_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> Optional[Hypothesis]:
    """Return the best finished sequence that the beam finds.

    next_log_probs(prefix) receives the prompt plus the generated tokens and
    returns one log probability per token id. If nothing finished, return the
    best kept sequence of max_length tokens with finished=False. Return None
    if no sequence survives. Raise ValueError on invalid input.
    """
    return beam_search_normalized(
        next_log_probs, end_token, beam_width, max_length, 0.0, prompt
    )


def beam_search_batched(
    next_log_probs_batch: NextLogProbsBatch,
    end_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> Optional[Hypothesis]:
    """Return the same result as beam_search, with a scorer that takes a list.

    next_log_probs_batch(prefixes) returns one row per prefix, in order. Call
    it at most once per generated position, and never with an empty list.
    """
    finished, unfinished = _search(
        next_log_probs_batch, end_token, beam_width, max_length, prompt, 0.0, 1
    )
    return (finished or unfinished or [None])[0]


def beam_search_normalized(
    next_log_probs: NextLogProbs,
    end_token: int,
    beam_width: int,
    max_length: int,
    alpha: float,
    prompt: Sequence[int] = (),
) -> Optional[Hypothesis]:
    """Return the best result when score = log_prob / len(tokens) ** alpha.

    alpha must lie in [0, 1]. The other rules match beam_search.
    """
    finished, unfinished = _search(
        _one_at_a_time(next_log_probs),
        end_token, beam_width, max_length, prompt, alpha, 1,
    )
    return (finished or unfinished or [None])[0]


def beam_search_top_n(
    next_log_probs: NextLogProbs,
    end_token: int,
    beam_width: int,
    max_length: int,
    n: int,
    prompt: Sequence[int] = (),
) -> List[Hypothesis]:
    """Return up to n finished sequences found by the beam, best first.

    Return fewer when fewer finished, and an empty list when none finished.
    """
    finished, _ = _search(
        _one_at_a_time(next_log_probs),
        end_token, beam_width, max_length, prompt, 0.0, n,
    )
    return finished


def _one_at_a_time(next_log_probs: NextLogProbs) -> NextLogProbsBatch:
    return lambda prefixes: [next_log_probs(prefix) for prefix in prefixes]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _rank(hyp: Hypothesis) -> Tuple[float, Tokens]:
    """Sort key: higher score first, then the lexicographically smaller ids."""
    return (-hyp.score, hyp.tokens)


def _search(
    score_batch: NextLogProbsBatch,
    end_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int],
    alpha: float,
    n: int,
) -> Tuple[List[Hypothesis], List[Hypothesis]]:
    """Return (best n finished, kept sequences of max_length), both ranked."""
    for name, value in (("beam_width", beam_width), ("max_length", max_length), ("n", n)):
        if not _is_int(value) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not _is_int(end_token) or end_token < 0:
        raise ValueError("end_token must be a non-negative integer")
    prompt = tuple(prompt)
    if any(not _is_int(token) or token < 0 for token in prompt):
        raise ValueError("prompt tokens must be non-negative integers")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise ValueError("alpha must be a number")
    if not 0.0 <= alpha <= 1.0:  # also rejects NaN
        raise ValueError("alpha must lie in [0, 1]")

    vocab_size: Optional[int] = None
    finished: List[Hypothesis] = []  # at most n entries, ranked
    # Live partial sequences, all of one length, in lexicographic token order.
    live: List[Tuple[Tokens, float]] = [((), 0.0)]

    for length in range(1, max_length + 1):
        rows = score_batch([prompt + tokens for tokens, _ in live])
        if len(rows) != len(live):
            raise ValueError("the scorer must return one row per prefix")
        for row in rows:
            if vocab_size is None:
                vocab_size = len(row)
                if any(token >= vocab_size for token in (end_token, *prompt)):
                    raise ValueError("a token id is outside the vocabulary")
            if len(row) != vocab_size:
                raise ValueError("every row must have the same length")
            if any(not value <= 0.0 for value in row):  # also rejects NaN
                raise ValueError("log probabilities must be <= 0 and not NaN")

        # (index into live, token) sorts like the full token tuple, because
        # live is in lexicographic order and all its entries have one length.
        # So ties are resolved without building a tuple per candidate.
        candidates = (
            (-(total + value), index, token)
            for index, ((_, total), row) in enumerate(zip(live, rows))
            for token, value in enumerate(row)
            if value != -math.inf
        )
        kept = heapq.nsmallest(beam_width, candidates)
        kept.sort(key=lambda item: item[1:])  # restore lexicographic order

        next_live: List[Tuple[Tokens, float]] = []
        for negative_total, index, token in kept:
            tokens, total = live[index][0] + (token,), -negative_total
            if token == end_token:
                finished.append(
                    Hypothesis(tokens, total, total / length ** alpha, True)
                )
            else:
                next_live.append((tokens, total))
        finished.sort(key=_rank)
        del finished[n:]
        live = next_live

        if not live:
            break
        # Totals never rise and the divisor is at most max_length ** alpha, so
        # no descendant of a live entry can score above this bound. An equal
        # score could still win on the tie rule, hence the strict comparison.
        bound = max(total for _, total in live) / max_length ** alpha
        if len(finished) == n and finished[-1].score > bound:
            break

    unfinished = [
        Hypothesis(tokens, total, total / max_length ** alpha, False)
        for tokens, total in live
    ]
    return finished, sorted(unfinished, key=_rank)
