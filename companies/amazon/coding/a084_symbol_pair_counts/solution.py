"""Pair statistics for byte pair encoding (BPE), plus the steps around them."""

from __future__ import annotations

import heapq
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Optional

END_OF_WORD = "</w>"

Pair = tuple[str, str]
Vocabulary = dict[tuple[str, ...], int]


def _check_count(value: object, name: str, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an int of at least {minimum}, got {value!r}")


def _check_symbols(symbols: Sequence[str]) -> None:
    # A set has no order, so it cannot say which symbols are neighbors.
    if isinstance(symbols, str) or not isinstance(symbols, Sequence):
        raise ValueError(f"expected a list or tuple of symbols, got {symbols!r}")
    for symbol in symbols:
        if not isinstance(symbol, str) or symbol == "":
            raise ValueError(f"a symbol must be a non-empty string, got {symbol!r}")


def _check_pair(pair: Sequence[str]) -> None:
    _check_symbols(pair)
    if len(pair) != 2:
        raise ValueError(f"a pair must hold two symbols, got {pair!r}")


def count_pairs(vocabulary: Mapping[tuple[str, ...], int]) -> dict[Pair, int]:
    """Return how often each ordered pair of neighboring symbols occurs.

    The vocabulary maps a tuple of symbols to the frequency of that word.
    Pairs that never occur are absent from the result.
    Raise ValueError for an invalid symbol, word or frequency.
    """
    return count_pairs_from_records(vocabulary.items())


def count_pairs_from_records(
    records: Iterable[tuple[Sequence[str], int]],
) -> dict[Pair, int]:
    """Return the pair counts for (symbols, frequency) records.

    The records may come from a one-pass iterable, and a word may repeat.
    Raise ValueError for an invalid symbol, word or frequency.
    """
    counts: defaultdict[Pair, int] = defaultdict(int)
    for symbols, frequency in records:
        _check_symbols(symbols)
        _check_count(frequency, "frequency", 1)
        # The last symbol has no right neighbor, so the range stops before it.
        for i in range(len(symbols) - 1):
            counts[(symbols[i], symbols[i + 1])] += frequency
    return dict(counts)


def combine_counts(parts: Iterable[Mapping[Pair, int]]) -> dict[Pair, int]:
    """Return one dictionary that holds the sum of all partial pair counts."""
    total: defaultdict[Pair, int] = defaultdict(int)
    for part in parts:
        for pair, count in part.items():
            total[pair] += count
    return dict(total)


def build_vocabulary(word_counts: Mapping[str, int]) -> Vocabulary:
    """Return the starting vocabulary: single characters, then END_OF_WORD.

    Raise ValueError for an empty word, a word that contains END_OF_WORD,
    or a frequency that is not an int of at least 1.
    """
    vocabulary: Vocabulary = {}
    for word, frequency in word_counts.items():
        _check_count(frequency, "frequency", 1)
        vocabulary[_split_word(word)] = frequency
    return vocabulary


def _split_word(word: str) -> tuple[str, ...]:
    if not isinstance(word, str) or word == "":
        raise ValueError(f"a word must be a non-empty string, got {word!r}")
    if END_OF_WORD in word:
        raise ValueError(f"a word must not contain the reserved text {END_OF_WORD}")
    return tuple(word) + (END_OF_WORD,)


def most_frequent_pair(pair_counts: Mapping[Pair, int]) -> Optional[Pair]:
    """Return the pair with the highest count, or None if there is no pair.

    When several pairs share the highest count, return the smallest pair in
    tuple order.
    """
    if not pair_counts:
        return None
    return min(pair_counts, key=lambda pair: (-pair_counts[pair], pair))


def merge_pair(vocabulary: Mapping[tuple[str, ...], int], pair: Pair) -> Vocabulary:
    """Return a new vocabulary in which the pair is joined into one symbol.

    Each word is read from left to right, and a symbol is used at most once.
    Words that become equal have their frequencies added.
    Raise ValueError for an invalid pair, symbol, word or frequency.
    """
    _check_pair(pair)
    merged: Vocabulary = {}
    for symbols, frequency in vocabulary.items():
        _check_symbols(symbols)
        _check_count(frequency, "frequency", 1)
        key = tuple(_merge_symbols(symbols, pair))
        merged[key] = merged.get(key, 0) + frequency
    return merged


def _merge_symbols(symbols: Sequence[str], pair: Pair) -> list[str]:
    left, right = pair
    result: list[str] = []
    i = 0
    while i < len(symbols):
        if i + 1 < len(symbols) and symbols[i] == left and symbols[i + 1] == right:
            result.append(left + right)
            i += 2  # Both symbols are used up.
        else:
            result.append(symbols[i])
            i += 1
    return result


def learn_merges(word_counts: Mapping[str, int], num_merges: int) -> list[Pair]:
    """Return the merged pairs in the order in which training picks them.

    Each step picks most_frequent_pair of the current vocabulary and merges it.
    The list is shorter than num_merges when no pair is left.
    Raise ValueError for invalid words, frequencies or num_merges.
    """
    _check_count(num_merges, "num_merges", 0)
    vocabulary = build_vocabulary(word_counts)
    merges: list[Pair] = []
    for _ in range(num_merges):
        best = most_frequent_pair(count_pairs(vocabulary))
        if best is None:
            break
        merges.append(best)
        vocabulary = merge_pair(vocabulary, best)
    return merges


def learn_merges_large(word_counts: Mapping[str, int], num_merges: int) -> list[Pair]:
    """Return exactly the same list as learn_merges.

    This version must stay practical for a large vocabulary and many merges.
    Raise ValueError for invalid words, frequencies or num_merges.
    """
    _check_count(num_merges, "num_merges", 0)
    vocabulary = build_vocabulary(word_counts)
    words = [list(symbols) for symbols in vocabulary]
    frequencies = list(vocabulary.values())

    counts: defaultdict[Pair, int] = defaultdict(int)
    where: defaultdict[Pair, set[int]] = defaultdict(set)  # pair -> word ids
    for word_id, symbols in enumerate(words):
        for pair in zip(symbols, symbols[1:]):
            counts[pair] += frequencies[word_id]
            where[pair].add(word_id)

    # The heap may hold outdated entries. An entry is current only when its
    # count equals the count in the dictionary.
    heap = [(-count, pair) for pair, count in counts.items()]
    heapq.heapify(heap)

    merges: list[Pair] = []
    while heap and len(merges) < num_merges:
        negative_count, best = heapq.heappop(heap)
        if counts.get(best, 0) != -negative_count:
            continue
        merges.append(best)

        changed: set[Pair] = set()
        for word_id in list(where[best]):  # Copy, because the set shrinks below.
            frequency = frequencies[word_id]
            old = words[word_id]
            new = _merge_symbols(old, best)
            for pair in zip(old, old[1:]):
                counts[pair] -= frequency
                where[pair].discard(word_id)
                changed.add(pair)
            for pair in zip(new, new[1:]):
                counts[pair] += frequency
                where[pair].add(word_id)
                changed.add(pair)
            words[word_id] = new

        for pair in changed:
            if counts[pair] == 0:
                del counts[pair]
                del where[pair]
            else:
                heapq.heappush(heap, (-counts[pair], pair))
    return merges


def encode_word(word: str, merges: Iterable[Pair]) -> list[str]:
    """Return the symbols of a word after applying each merge once, in order.

    The word starts as single characters followed by END_OF_WORD.
    Raise ValueError for an invalid word or pair.
    """
    symbols = list(_split_word(word))
    for pair in merges:
        _check_pair(pair)
        symbols = _merge_symbols(symbols, pair)
    return symbols
