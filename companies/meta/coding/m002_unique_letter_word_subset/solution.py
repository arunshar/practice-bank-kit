"""Choose words that share no letters so that they cover the most letters.

The functions follow the four reported parts: check a choice of words, solve a
short list, solve a list of a few hundred words, and solve a very long list.
A later variant counts only the characters of a given alphabet.
"""

from __future__ import annotations

from functools import reduce
from operator import or_
from typing import Optional, Sequence

ALPHABET_SIZE = 26


# ---------------------------------------------------------------- helpers


def _check_words(words: Sequence[str]) -> None:
    """Raise ValueError unless words is a list-like of lowercase a to z words."""
    if isinstance(words, str):
        raise ValueError("pass a list of words, not one string")
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"not a string: {word!r}")
        if any(not "a" <= letter <= "z" for letter in word):
            raise ValueError(f"only lowercase a to z is allowed: {word!r}")


def _letter_mask(word: str) -> int:
    """Return the 26-bit letter mask of a checked word, or -1 on a repeat."""
    mask = 0
    for letter in word:
        bit = 1 << (ord(letter) - ord("a"))
        if mask & bit:
            return -1
        mask |= bit
    return mask


def _first_index_by_mask(words: Sequence[str]) -> dict[int, int]:
    """Map each usable mask to the first word that has it.

    Words with a repeated letter and empty words are dropped. Anagrams share
    one mask, so one of them is enough.
    """
    _check_words(words)
    first: dict[int, int] = {}
    for index, word in enumerate(words):
        mask = _letter_mask(word)
        if mask > 0:
            first.setdefault(mask, index)
    return first


def _longest_first(masks: Sequence[int]) -> list[int]:
    return sorted(masks, key=lambda mask: (-mask.bit_count(), mask))


def _to_words(
    words: Sequence[str], first: dict[int, int], chosen: Sequence[int]
) -> list[str]:
    """Turn chosen masks back into words, in input order."""
    return [words[index] for index in sorted(first[mask] for mask in chosen)]


# ------------------------------------------------- part 1: the checker


def covered_letters(chosen: Sequence[str]) -> int:
    """Return how many letters the chosen words cover together.

    Return 0 for an empty choice. Return -1 if any letter appears twice,
    inside one word or across two words. Raise ValueError if the input is a
    bare string or holds anything other than lowercase a to z words.
    """
    _check_words(chosen)
    # Joining the words turns "twice inside" and "twice across" into one test.
    mask = _letter_mask("".join(chosen))
    return -1 if mask < 0 else mask.bit_count()


# ---------------------------------------------- part 2: about 12 words


def best_subset_small(words: Sequence[str]) -> list[str]:
    """Return a valid subset with the largest total length, for short lists.

    No letter may appear twice in the result. The words come back in input
    order, any best subset is accepted, and [] means that no word is usable.
    Raise ValueError on input that is not a list of lowercase a to z words.
    """
    _check_words(words)
    usable = [(i, _letter_mask(word)) for i, word in enumerate(words)]
    usable = [(i, mask) for i, mask in usable if mask > 0]
    best: list[int] = []
    best_size = 0
    chosen: list[int] = []

    def extend(start: int, used: int) -> None:
        nonlocal best, best_size
        if used.bit_count() > best_size:
            best_size = used.bit_count()
            best = chosen.copy()
        for position in range(start, len(usable)):
            index, mask = usable[position]
            if mask & used == 0:
                chosen.append(index)
                extend(position + 1, used | mask)
                chosen.pop()

    extend(0, 0)  # The depth is at most 26, one new letter or more per level.
    return [words[index] for index in best]


# ------------------------------------------ part 3: 100 to 200 words


def best_subset_medium(words: Sequence[str]) -> list[str]:
    """Return a valid subset with the largest total length, for 100 to 200 words.

    The contract is the same as for best_subset_small.
    """
    return best_subset_with_limit(words)[0]


# ------------------------------------ part 4: tens of thousands of words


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

    The contract is the same as for best_subset_small.
    """
    first = _first_index_by_mask(words)
    chosen = _best_masks(list(first), (1 << ALPHABET_SIZE) - 1)
    return _to_words(words, first, chosen)


def _best_masks(masks: Sequence[int], counted: int) -> list[int]:
    """Return disjoint masks that cover the most bits of counted.

    Every mask must have at least one bit in counted, and counted may have at
    most 26 bits. Bits outside counted cause conflicts but add no value.
    """
    if not masks:
        return []
    masks = sorted(masks, key=lambda mask: (-(mask & counted).bit_count(), mask))
    bits = [1 << i for i in range(counted.bit_length()) if counted >> i & 1]

    # Rare letters come first, because few words can cover them.
    rare_first = sorted(bits, key=lambda bit: sum(1 for m in masks if m & bit))

    # Bound 1: totals must be sums of real word values (5-letter words: 25).
    round_down = _reachable_totals({(mask & counted).bit_count() for mask in masks})

    # Bound 2: if every word uses at least `share` letters of a scarce set,
    # then the free scarce letters limit how many more words can fit.
    # The set of all counted letters has share >= 1, so the loop finds some set.
    longest = (masks[0] & counted).bit_count()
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
        free = (letters & counted).bit_count()
        return round_down[min(free, longest * most_words)]

    # too_much[letters] is the smallest target known to fail on those letters.
    too_much: dict[int, int] = {}

    def cover(candidates: list[int], target: int) -> Optional[list[int]]:
        """Return disjoint candidates worth at least target, or None."""
        if target <= 0:
            return []
        if not candidates:
            return None
        letters = reduce(or_, candidates)
        if upper_bound(letters) < target:
            return None
        if letters in too_much and too_much[letters] <= target:
            return None
        # The pivot is a counted letter, so the depth stays at most 27.
        pivot = next(bit for bit in rare_first if letters & bit)
        without_pivot = [mask for mask in candidates if not mask & pivot]
        # Case 1: one chosen word holds the pivot letter.
        for mask in candidates:
            if mask & pivot:
                compatible = [other for other in without_pivot if not other & mask]
                found = cover(compatible, target - (mask & counted).bit_count())
                if found is not None:
                    found.append(mask)
                    return found
        # Case 2: the pivot letter stays uncovered.
        found = cover(without_pivot, target)
        if found is None:
            too_much[letters] = target
        return found

    # The first target that works, counting down from the bound, is optimal.
    for target in range(upper_bound(reduce(or_, masks)), 0, -1):
        found = cover(masks, target)
        if found is not None:
            return found
    raise AssertionError("one usable word already covers a letter")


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


# --------------------------------------------- variants: only the size


def max_total_length(words: Sequence[str]) -> int:
    """Return only the largest total length, or 0 if no word is usable.

    Raise ValueError on input that is not a list of lowercase a to z words.
    """
    return sum(len(word) for word in best_subset_large(words))


def answer_from_text(text: str) -> str:
    """Return the largest total length, as text, for the two-line input form.

    The first item is n, written with the digits 0 to 9, and n lowercase words
    follow. Raise ValueError if n is missing or malformed, if n differs from
    the number of words, or if a word is not lowercase a to z.
    """
    items = text.split()
    if not items or any(digit not in "0123456789" for digit in items[0]):
        raise ValueError("the input must start with a count")
    words = items[1:]
    if int(items[0]) != len(words):
        raise ValueError("the count does not match the number of words")
    return str(max_total_length(words))


# ---------------------------------------------- search with a step limit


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
        raise ValueError("max_steps must be None or an integer of at least 0")
    first = _first_index_by_mask(words)
    masks = _longest_first(list(first))
    count = len(masks)

    # reach[i] holds every letter that words i, i+1, ... could still add.
    reach = [0] * (count + 1)
    for position in range(count - 1, -1, -1):
        reach[position] = reach[position + 1] | masks[position]

    best: list[int] = []
    best_size = 0
    chosen: list[int] = []
    steps = 0

    def extend(start: int, used: int) -> bool:
        """Explore below this choice. Return False when the limit is hit."""
        nonlocal best, best_size, steps
        size = used.bit_count()
        if size > best_size:
            best_size = size
            best = chosen.copy()
        for position in range(start, count):
            # Later positions can only reach fewer letters, so stop here.
            if size + (reach[position] & ~used).bit_count() <= best_size:
                return True
            if max_steps is not None and steps >= max_steps:
                return False
            steps += 1
            if masks[position] & used == 0:
                chosen.append(masks[position])
                finished = extend(position + 1, used | masks[position])
                chosen.pop()
                if not finished:
                    return False
        return True

    proven = extend(0, 0)
    return _to_words(words, first, best), proven
