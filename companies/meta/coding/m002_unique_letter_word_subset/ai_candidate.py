"""Select words that share no letters so that they cover as many letters as possible.

Every word becomes a 26-bit letter mask, so a conflict test is a single AND.
Short lists use plain backtracking, medium lists use branch and bound, and long
lists use a search that branches on the rarest remaining letter.
"""

from __future__ import annotations

from functools import reduce
from operator import or_
from typing import Optional, Sequence

ALPHABET_SIZE = 26
SEARCH_BUDGET = 1_000_000


def _check_words(words: Sequence[str]) -> None:
    """Raise ValueError unless words is a list-like of lowercase a to z words."""
    if isinstance(words, str):
        raise ValueError("expected a list of words, got a single string")
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"not a string: {word!r}")
        if any(not "a" <= letter <= "z" for letter in word):
            raise ValueError(f"only lowercase a to z is allowed: {word!r}")


def _letter_mask(word: str) -> int:
    """Return the 26-bit mask of a word, or -1 if the word repeats a letter."""
    mask = 0
    for letter in word:
        bit = 1 << (ord(letter) - ord("a"))
        if mask & bit:
            return -1
        mask |= bit
    return mask


def _unique_masks(words: Sequence[str]) -> dict[int, int]:
    """Map each usable mask to the index of the first word that produces it."""
    _check_words(words)
    first: dict[int, int] = {}
    for index, word in enumerate(words):
        mask = _letter_mask(word)
        if mask > 0:
            first.setdefault(mask, index)
    return first


def _sort_masks(masks: Sequence[int]) -> list[int]:
    """Order masks by descending letter count, with a deterministic tie-break."""
    return sorted(masks, key=lambda mask: (-mask.bit_count(), mask))


def _restore_words(
    words: Sequence[str], first: dict[int, int], chosen: Sequence[int]
) -> list[str]:
    """Convert chosen masks back to words, in input order."""
    return [words[index] for index in sorted(first[mask] for mask in chosen)]


def covered_letters(chosen: Sequence[str]) -> int:
    """Return how many letters the chosen words cover together.

    Return 0 for an empty choice and -1 if any letter appears twice, inside
    one word or across two words. Raise ValueError on malformed input.
    """
    _check_words(chosen)
    used = 0
    for word in chosen:
        mask = _letter_mask(word)
        if mask < 0 or mask & used:
            return -1
        used |= mask
    return used.bit_count()


def best_subset_small(words: Sequence[str]) -> list[str]:
    """Return a valid subset with the largest total length, for short lists.

    The words come back in input order, and [] means that no word is usable.
    Raise ValueError on input that is not a list of lowercase a to z words.
    """
    _check_words(words)
    masks = [_letter_mask(word) for word in words]
    best: list[int] = []
    best_size = 0

    def explore(index: int, used: int, chosen: list[int]) -> None:
        nonlocal best, best_size
        if index == len(words):
            if used.bit_count() > best_size:
                best_size = used.bit_count()
                best = chosen
            return
        mask = masks[index]
        if mask > 0 and mask & used == 0:
            explore(index + 1, used | mask, chosen + [index])
        explore(index + 1, used, chosen)

    explore(0, 0, [])
    return [words[index] for index in best]


def best_subset_medium(words: Sequence[str]) -> list[str]:
    """Return a valid subset with the largest total length, for 100 to 200 words.

    The contract is the same as for best_subset_small.
    """
    subset, _ = best_subset_with_limit(words)
    return subset


def _reachable_totals(lengths: set[int]) -> list[int]:
    """For each k from 0 to 26, return the largest sum of lengths up to k."""
    possible = [True] + [False] * ALPHABET_SIZE
    largest = [0] * (ALPHABET_SIZE + 1)
    for total in range(1, ALPHABET_SIZE + 1):
        possible[total] = any(
            length <= total and possible[total - length] for length in lengths
        )
        largest[total] = total if possible[total] else largest[total - 1]
    return largest


def best_subset_large(words: Sequence[str]) -> list[str]:
    """Return a valid subset with the largest total length, for very long lists.

    The contract is the same as for best_subset_small. The search asks whether
    a target total is reachable, starting from an upper bound and counting down.
    """
    first = _unique_masks(words)
    masks = _sort_masks(list(first))
    if not masks:
        return []

    frequency = [
        sum(mask >> letter & 1 for mask in masks) for letter in range(ALPHABET_SIZE)
    ]
    rare_first = [
        1 << letter for letter in sorted(range(ALPHABET_SIZE), key=frequency.__getitem__)
    ]
    round_down = _reachable_totals({mask.bit_count() for mask in masks})
    longest = masks[0].bit_count()

    # Every word uses at least `share` letters of the `scarce` set, so the free
    # letters of that set limit how many more words can fit.
    options = []
    prefix = 0
    for bit in reversed(rare_first):
        prefix |= bit
        share = min((mask & prefix).bit_count() for mask in masks)
        if share:
            options.append((prefix.bit_count() // share, prefix, share))
    _, scarce, scarce_share = min(options)

    def upper_bound(letters: int) -> int:
        most_words = (letters & scarce).bit_count() // scarce_share
        return round_down[min(letters.bit_count(), longest * most_words)]

    # Smallest target already known to fail for a given set of usable letters.
    failed: dict[int, int] = {}

    def cover(candidates: list[int], target: int) -> Optional[list[int]]:
        """Return disjoint candidates with at least target letters, or None."""
        if target <= 0:
            return []
        if not candidates:
            return None
        letters = reduce(or_, candidates)
        if upper_bound(letters) < target:
            return None
        if letters in failed and failed[letters] <= target:
            return None

        # Branch on the rarest letter, because the fewest words contain it.
        pivot = next(bit for bit in rare_first if letters & bit)
        holders = [mask for mask in candidates if mask & pivot]
        others = [mask for mask in candidates if not mask & pivot]
        for mask in holders:
            compatible = [other for other in others if not other & mask]
            found = cover(compatible, target - mask.bit_count())
            if found is not None:
                return found + [mask]
        failed[letters] = target
        return None

    for target in range(upper_bound(reduce(or_, masks)), 0, -1):
        found = cover(masks, target)
        if found is not None:
            return _restore_words(words, first, found)
    return []


def max_total_length(words: Sequence[str]) -> int:
    """Return only the largest total length, or 0 if no word is usable.

    Raise ValueError on input that is not a list of lowercase a to z words.
    """
    subset, _ = best_subset_with_limit(words, SEARCH_BUDGET)
    return sum(len(word) for word in subset)


def answer_from_text(text: str) -> str:
    """Return the largest total length, as text, for the two-line input form.

    The first item is n, written with the digits 0 to 9, and n lowercase words
    follow. Raise ValueError if the count or a word is malformed.
    """
    items = text.split()
    if not items or any(digit not in "0123456789" for digit in items[0]):
        raise ValueError("the input must start with a count")
    count, words = int(items[0]), items[1:]
    if count != len(words):
        raise ValueError(f"expected {count} words, got {len(words)}")
    return str(max_total_length(words))


def best_subset_with_limit(
    words: Sequence[str], max_steps: Optional[int] = None
) -> tuple[list[str], bool]:
    """Return (subset, proven) after at most max_steps units of search.

    The subset is always valid and is the best one seen so far. proven is True
    when the search finished, so the subset is known to be optimal. None means
    no limit. Raise ValueError if max_steps is negative or not an integer, or
    if the words are not lowercase a to z.
    """
    if max_steps is not None and (type(max_steps) is not int or max_steps < 0):
        raise ValueError("max_steps must be None or a non-negative integer")
    first = _unique_masks(words)
    masks = _sort_masks(list(first))
    count = len(masks)

    # reach[i] is the union of all masks from position i to the end.
    reach = [0] * (count + 1)
    for position in range(count - 1, -1, -1):
        reach[position] = reach[position + 1] | masks[position]

    best: list[int] = []
    best_size = 0
    chosen: list[int] = []
    steps = 0

    def extend(start: int, used: int) -> None:
        nonlocal best, best_size, steps
        size = used.bit_count()
        if size > best_size:
            best_size = size
            best = chosen.copy()
        for position in range(start, count):
            if size + (reach[position] & ~used).bit_count() <= best_size:
                return
            if max_steps is not None and steps >= max_steps:
                return
            steps += 1
            if masks[position] & used == 0:
                chosen.append(masks[position])
                extend(position + 1, used | masks[position])
                chosen.pop()

    extend(0, 0)
    proven = max_steps is None or steps < max_steps
    return _restore_words(words, first, best), proven


def _best_masks(masks: Sequence[int], counted: int) -> list[int]:
    """Return disjoint masks that cover the most bits of counted.

    Every mask must have at least one bit in counted. Bits outside counted
    cause conflicts but add no value.
    """
    masks = sorted(masks, key=lambda mask: (-(mask & counted).bit_count(), mask))
    count = len(masks)

    # reach[i] is the union of all masks from position i to the end.
    reach = [0] * (count + 1)
    for position in range(count - 1, -1, -1):
        reach[position] = reach[position + 1] | masks[position]

    best: list[int] = []
    best_value = 0
    chosen: list[int] = []

    def extend(start: int, used: int) -> None:
        nonlocal best, best_value
        value = (used & counted).bit_count()
        if value > best_value:
            best_value = value
            best = chosen.copy()
        for position in range(start, count):
            if value + (reach[position] & counted & ~used).bit_count() <= best_value:
                return
            if masks[position] & used == 0:
                chosen.append(masks[position])
                extend(position + 1, used | masks[position])
                chosen.pop()

    extend(0, 0)
    return best


# ------------------------------------ variant: count only a given alphabet


def max_alphabet_coverage(
    words: Sequence[str], alphabet: str, drop_repeats: bool = False
) -> int:
    """Return the most distinct alphabet characters that chosen words cover.

    Two chosen words may not share any character, inside the alphabet or not.
    A word that repeats a character counts it once, unless drop_repeats is
    true, and then that word cannot be chosen. Raise ValueError if words is a
    bare string or holds a non-string, or if alphabet is not a string with at
    most 26 distinct characters.
    """
    if isinstance(words, str) or not all(isinstance(word, str) for word in words):
        raise ValueError("words must be a list of strings")
    if not isinstance(alphabet, str) or len(set(alphabet)) > ALPHABET_SIZE:
        raise ValueError("alphabet must be a string of at most 26 distinct characters")

    bit_of: dict[str, int] = {}
    for character in alphabet:
        bit_of.setdefault(character, 1 << len(bit_of))
    counted = (1 << len(bit_of)) - 1

    masks: set[int] = set()
    for word in words:
        if drop_repeats and len(set(word)) != len(word):
            continue
        mask = 0
        for character in word:
            # Characters outside the alphabet get new bits above counted.
            mask |= bit_of.setdefault(character, 1 << len(bit_of))
        if mask & counted:  # other words add nothing and only block
            masks.add(mask)
    chosen = _best_masks(list(masks), counted)
    return sum((mask & counted).bit_count() for mask in chosen)


def max_coverage_from_text(text: str) -> str:
    """Return the best alphabet coverage, as text, for the three-line input form.

    The first item is n, written with the digits 0 to 9, then n words, then the
    alphabet, all separated by white space. Raise ValueError if n is missing or
    malformed, if the number of items is not n + 2, or if the alphabet has more
    than 26 distinct characters.
    """
    items = text.split()
    if not items or any(digit not in "0123456789" for digit in items[0]):
        raise ValueError("the input must start with a count")
    if len(items) != int(items[0]) + 2:
        raise ValueError("expected the count, that many words and an alphabet")
    return str(max_alphabet_coverage(items[1:-1], items[-1]))
