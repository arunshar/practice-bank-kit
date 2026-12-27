"""Greedy and beam search decoding over a next-token scoring function."""

from __future__ import annotations

import heapq
import math
from typing import Callable, Dict, Iterable, List, NamedTuple, Optional, Sequence, Tuple

Tokens = Tuple[int, ...]
NextTokenScores = Callable[[List[int]], Sequence[float]]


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
    """Return the generated token ids, without the prompt.

    next_token_logits(prefix) receives a list with the prompt plus the
    generated tokens, and returns one log probability per token id. Append the
    most likely token until it is eos_token, which is included, or until
    max_length tokens exist. Equal values go to the smaller id. If no token
    is possible, return what exists so far. Raise ValueError on invalid input.
    """
    return list(_greedy(next_token_logits, eos_token, max_length, prompt).tokens)


def beam_search(
    next_token_logits: NextTokenScores,
    eos_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> List[Beam]:
    """Return the surviving beams, best first, at most beam_width of them.

    A finished beam is never extended, keeps its score, and competes with the
    longer beams for the beam_width places at every step. Equal scores go to
    the lexicographically smaller token tuple. Return an empty list if no beam
    survives. Raise ValueError on invalid input.
    """
    return beam_search_normalized(
        next_token_logits, eos_token, beam_width, max_length, 0.0, prompt
    )


def beam_search_normalized(
    next_token_logits: NextTokenScores,
    eos_token: int,
    beam_width: int,
    max_length: int,
    alpha: float = 0.7,
    prompt: Sequence[int] = (),
) -> List[Beam]:
    """Return the surviving beams when score = log_prob / len(tokens) ** alpha.

    The score decides both which beams keep a place at each step and the final
    order. alpha must lie in [0, 1]. The other rules match beam_search.
    """
    _check_positive("beam_width", beam_width)
    _check_positive("max_length", max_length)
    prompt = _check_tokens(eos_token, prompt)
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise ValueError("alpha must be a number")
    if not 0.0 <= alpha <= 1.0:  # also rejects NaN
        raise ValueError("alpha must lie in [0, 1]")

    # The pool stays in lexicographic token order. No entry is a prefix of
    # another one: live entries share one length and hold no end token, and a
    # finished entry holds it only at the end. So (parent index, token) sorts
    # exactly like the full token tuple, and ties need no tuple per candidate.
    pool: List[Beam] = [Beam((), 0.0, 0.0, False)]
    vocab_size: Optional[int] = None

    for length in range(1, max_length + 1):
        rows: Dict[int, Sequence[float]] = {}  # one model call per live beam
        for index, beam in enumerate(pool):
            if not beam.finished:
                row = next_token_logits([*prompt, *beam.tokens])
                vocab_size = _check_row(row, vocab_size, eos_token, prompt)
                rows[index] = row
        if not rows:  # every beam has finished, or none is left
            break

        divisor = length ** alpha

        def candidates() -> Iterable[Tuple[float, int, int]]:
            for index, beam in enumerate(pool):
                if beam.finished:
                    yield beam.score, index, -1  # unchanged, still competing
                    continue
                for token, value in enumerate(rows[index]):
                    if value != -math.inf:
                        yield (beam.log_prob + value) / divisor, index, token

        next_pool: List[Beam] = []
        for score, index, token in _best(candidates(), beam_width):
            beam = pool[index]
            if not beam.finished:
                total = beam.log_prob + rows[index][token]
                beam = Beam(beam.tokens + (token,), total, score, token == eos_token)
            next_pool.append(beam)
        pool = next_pool

    return sorted(pool, key=lambda beam: (-beam.score, beam.tokens))


def greedy_decode_with_probability(
    next_token_probs: NextTokenScores,
    eos_token: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> Sentence:
    """Return the result of greedy_decode together with its probability.

    next_token_probs(prefix) returns plain probabilities in [0, 1].
    """
    return _sentence(_greedy(_as_logs(next_token_probs), eos_token, max_length, prompt))


def beam_search_with_probability(
    next_token_probs: NextTokenScores,
    eos_token: int,
    beam_width: int,
    max_length: int,
    prompt: Sequence[int] = (),
) -> List[Sentence]:
    """Return the result of beam_search with the probability of each sequence.

    next_token_probs(prefix) returns plain probabilities in [0, 1].
    """
    beams = beam_search(
        _as_logs(next_token_probs), eos_token, beam_width, max_length, prompt
    )
    return [_sentence(beam) for beam in beams]


def call_once_per_prefix(next_token_logits: NextTokenScores) -> NextTokenScores:
    """Return a function with the same results as next_token_logits.

    It calls next_token_logits at most once for each distinct prefix, even
    across several decoding runs. Changing a returned list has no effect on
    later results.
    """
    seen: Dict[Tokens, Tuple[float, ...]] = {}

    def wrapped(prefix: List[int]) -> List[float]:
        key = tuple(prefix)  # a list cannot be a dictionary key
        if key not in seen:
            seen[key] = tuple(next_token_logits(prefix))
        return list(seen[key])

    return wrapped


def _greedy(
    score: NextTokenScores, eos_token: int, max_length: int, prompt: Sequence[int]
) -> Beam:
    _check_positive("max_length", max_length)
    prompt = _check_tokens(eos_token, prompt)
    tokens: List[int] = []
    total, vocab_size = 0.0, None
    while len(tokens) < max_length:
        row = score([*prompt, *tokens])
        vocab_size = _check_row(row, vocab_size, eos_token, prompt)
        token = max(range(vocab_size), key=row.__getitem__)  # first maximum wins
        if row[token] == -math.inf:
            break
        tokens.append(token)
        total += row[token]
        if token == eos_token:
            return Beam(tuple(tokens), total, total, True)
    return Beam(tuple(tokens), total, total, False)


def _best(
    candidates: Iterable[Tuple[float, int, int]], k: int
) -> List[Tuple[float, int, int]]:
    """Return the k best (score, index, token) in (index, token) order."""
    heap: List[Tuple[float, int, int]] = []
    for score, index, token in candidates:
        # The root is the worst kept entry: the lowest score, and among equal
        # scores the largest (index, token). Negation gives that order.
        entry = (score, -index, -token)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        else:
            heapq.heappushpop(heap, entry)
    kept = [(score, -index, -token) for score, index, token in heap]
    return sorted(kept, key=lambda item: item[1:])


def _sentence(beam: Beam) -> Sentence:
    return Sentence(beam.tokens, math.exp(beam.log_prob), beam.log_prob, beam.finished)


def _as_logs(next_token_probs: NextTokenScores) -> NextTokenScores:
    def score(prefix: List[int]) -> List[float]:
        row = next_token_probs(prefix)
        if any(not 0.0 <= p <= 1.0 for p in row):  # also rejects NaN
            raise ValueError("probabilities must lie in [0, 1]")
        return [math.log(p) if p > 0.0 else -math.inf for p in row]

    return score


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_positive(name: str, value: object) -> None:
    if not _is_int(value) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _check_tokens(eos_token: int, prompt: Sequence[int]) -> Tokens:
    """Reject ids that would index from the end of a Python list."""
    prompt = tuple(prompt)
    if any(not _is_int(token) or token < 0 for token in (eos_token, *prompt)):
        raise ValueError("token ids must be non-negative integers")
    return prompt


def _check_row(
    row: Sequence[float], vocab_size: Optional[int], eos_token: int, prompt: Tokens
) -> int:
    """Validate one row of log probabilities and return the vocabulary size."""
    if vocab_size is None:
        vocab_size = len(row)
        if any(token >= vocab_size for token in (eos_token, *prompt)):
            raise ValueError("a token id is outside the vocabulary")
    if len(row) != vocab_size:
        raise ValueError("every row must have the same length")
    if any(not value <= 0.0 for value in row):  # also rejects NaN
        raise ValueError("log probabilities must be <= 0 and not NaN")
    return vocab_size
