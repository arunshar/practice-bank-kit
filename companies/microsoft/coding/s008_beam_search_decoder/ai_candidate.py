"""Greedy decoding and beam search for a next-token language model.

The module offers plain greedy and beam decoding over log probabilities, the
same two decoders over plain probabilities, a length-normalized beam search,
and a wrapper that avoids repeated model calls.
"""

from __future__ import annotations

import heapq
import math
from typing import Callable, Dict, Iterator, List, NamedTuple, Optional, Sequence, Tuple

Tokens = Tuple[int, ...]
NextTokenScores = Callable[[List[int]], Sequence[float]]

_ROW_CACHE: Dict[Tokens, Tuple[float, ...]] = {}


class Beam(NamedTuple):
    """One generated sequence.

    tokens: the generated token ids, without the prompt. A finished sequence
        includes the end token as its last entry.
    log_prob: the sum of the log probabilities of those tokens.
    score: the number used to rank beams. It equals log_prob unless the
        function that made the beam says otherwise.
    finished: True when the last token is the end token.
    """

    tokens: Tokens
    log_prob: float
    score: float
    finished: bool


class Sentence(NamedTuple):
    """One generated sequence with its probability.

    tokens, log_prob and finished mean the same as in Beam.
    probability: the probability of the whole sequence as a plain number. It
        can round to 0.0 for a long sequence, while log_prob stays finite.
    """

    tokens: Tokens
    probability: float
    log_prob: float
    finished: bool


def greedy_decode(
    next_token_logits: NextTokenScores,
    eos_token: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> List[int]:
    """Return the tokens chosen by taking the most likely token at each step."""
    return list(_run_greedy(next_token_logits, eos_token, max_length, prompt).tokens)


def beam_search(
    next_token_logits: NextTokenScores,
    eos_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> List[Beam]:
    """Return at most beam_width beams ranked by total log probability."""
    return beam_search_normalized(
        next_token_logits, eos_token, beam_width, max_length, alpha=0.0, prompt=prompt
    )


def beam_search_normalized(
    next_token_logits: NextTokenScores,
    eos_token: int,
    beam_width: int,
    max_length: int,
    alpha: float = 0.7,
    prompt: Sequence[int] = (),
) -> List[Beam]:
    """Return at most beam_width beams ranked by log_prob / len(tokens) ** alpha."""
    _require_positive_int("beam_width", beam_width)
    _require_positive_int("max_length", max_length)
    context = _validated_prompt(eos_token, prompt)
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise ValueError("alpha must be a number")
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must lie in [0, 1]")

    beams: List[Beam] = [Beam((), 0.0, 0.0, False)]
    vocab_size: Optional[int] = None

    for step in range(1, max_length + 1):
        rows: Dict[int, Sequence[float]] = {}
        for index, beam in enumerate(beams):
            if beam.finished:
                continue
            row = next_token_logits([*context, *beam.tokens])
            vocab_size = _validated_row(row, vocab_size, eos_token, context)
            rows[index] = row
        if not rows:
            break

        penalty = step ** alpha

        def candidates() -> Iterator[Tuple[float, float, int, int]]:
            """Yield (score, log_prob, parent index, token) for this step."""
            for index, beam in enumerate(beams):
                if beam.finished:
                    yield beam.log_prob / penalty, beam.log_prob, index, eos_token
                    continue
                for token, value in enumerate(rows[index]):
                    if value != -math.inf:
                        total = beam.log_prob + value
                        yield total / penalty, total, index, token

        best = heapq.nlargest(beam_width, candidates(), key=lambda item: item[0])

        survivors: List[Beam] = []
        for score, total, index, token in best:
            parent = beams[index]
            tokens = parent.tokens if parent.finished else parent.tokens + (token,)
            survivors.append(Beam(tokens, total, score, token == eos_token))
        beams = survivors

    return beams


def greedy_decode_with_probability(
    next_token_probs: NextTokenScores,
    eos_token: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> Sentence:
    """Run greedy decoding on plain probabilities and report the sentence probability."""
    beam = _run_greedy(_to_log_scores(next_token_probs), eos_token, max_length, prompt)
    return _to_sentence(beam)


def beam_search_with_probability(
    next_token_probs: NextTokenScores,
    eos_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> List[Sentence]:
    """Run beam search on plain probabilities and report each sentence probability."""
    beams = beam_search(
        _to_log_scores(next_token_probs), eos_token, beam_width, max_length, prompt
    )
    return [_to_sentence(beam) for beam in beams]


def call_once_per_prefix(next_token_logits: NextTokenScores) -> NextTokenScores:
    """Wrap the model so that each distinct prefix is evaluated at most once.

    Every call returns a fresh list, so callers may modify the result safely.
    """

    def cached(prefix: List[int]) -> List[float]:
        key = tuple(prefix)
        if key not in _ROW_CACHE:
            _ROW_CACHE[key] = tuple(next_token_logits(prefix))
        return list(_ROW_CACHE[key])

    return cached


def _run_greedy(
    score_next: NextTokenScores, eos_token: int, max_length: int, prompt: Sequence[int]
) -> Beam:
    _require_positive_int("max_length", max_length)
    context = _validated_prompt(eos_token, prompt)
    tokens: List[int] = []
    log_prob = 0.0
    finished = False
    vocab_size: Optional[int] = None
    while len(tokens) < max_length and not finished:
        row = score_next([*context, *tokens])
        vocab_size = _validated_row(row, vocab_size, eos_token, context)
        token = max(range(vocab_size), key=lambda t: row[t])
        if row[token] == -math.inf:
            break
        tokens.append(token)
        log_prob += row[token]
        finished = token == eos_token
    return Beam(tuple(tokens), log_prob, log_prob, finished)


def _to_sentence(beam: Beam) -> Sentence:
    return Sentence(beam.tokens, math.exp(beam.log_prob), beam.log_prob, beam.finished)


def _to_log_scores(next_token_probs: NextTokenScores) -> NextTokenScores:
    """Adapt a model that returns probabilities to one that returns their logs."""

    def score_next(prefix: List[int]) -> List[float]:
        row = next_token_probs(prefix)
        if any(not 0.0 <= p <= 1.0 for p in row):
            raise ValueError("probabilities must lie in [0, 1]")
        return [math.log(p) if p > 0.0 else -math.inf for p in row]

    return score_next


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_positive_int(name: str, value: object) -> None:
    if not _is_plain_int(value) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _validated_prompt(eos_token: int, prompt: Sequence[int]) -> Tokens:
    context = tuple(prompt)
    if any(not _is_plain_int(token) or token < 0 for token in (eos_token, *context)):
        raise ValueError("token ids must be non-negative integers")
    return context


def _validated_row(
    row: Sequence[float], vocab_size: Optional[int], eos_token: int, context: Tokens
) -> int:
    """Check one row of log probabilities and return the vocabulary size."""
    if vocab_size is None:
        vocab_size = len(row)
        if any(token >= vocab_size for token in (eos_token, *context)):
            raise ValueError("a token id is outside the vocabulary")
    if len(row) != vocab_size:
        raise ValueError("every row must have the same length")
    if any(not value <= 0.0 for value in row):
        raise ValueError("log probabilities must be <= 0 and not NaN")
    return vocab_size
