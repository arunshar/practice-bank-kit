"""b078: reverse the order of the words in a string, and control the spacing.

Base problem:  reverse_words(text)                 one space between words
Follow-up 1:   reverse_words_keep_gaps(text)       gap i keeps its length and its place
Variant:       reverse_words_mirror_gaps(text)     the gaps are reversed with the words
In place, on a list of single characters:
               reverse_words_in_place(chars)       base rule, O(1) extra space
               mirror_gaps_in_place(chars)         mirrored gaps, O(1) extra space
               keep_gaps_in_place(chars)           fixed gaps, O(1) extra space, slower
               keep_gaps_in_place_linear(chars)    fixed gaps, O(n) time, O(k) extra space

A word is a maximal run of characters other than the ASCII space. Tabs and
newlines are therefore word characters. Here n is the length and k is the
number of words. Nothing in this file is recursive.
"""

from typing import List

SPACE = " "


# ---------------------------------------------------------------------------
# Versions that read a string and build a new one
# ---------------------------------------------------------------------------

def reverse_words(text: str) -> str:
    """Return the words in reverse order, joined by single spaces."""
    words: List[str] = []
    end = len(text)
    while True:
        while end > 0 and text[end - 1] == SPACE:
            end -= 1
        if end == 0:
            return SPACE.join(words)
        start = end
        while start > 0 and text[start - 1] != SPACE:
            start -= 1
        words.append(text[start:end])
        end = start


def reverse_words_keep_gaps(text: str) -> str:
    """Reverse the words while the i-th gap from the left keeps its length.

    `scan` walks forward and supplies the gaps. `end` walks backward and
    supplies the words. Both meet the same number of words, so they stay in step.
    """
    n = len(text)
    pieces: List[str] = []
    scan = 0
    end = n
    while scan < n:
        if text[scan] == SPACE:
            pieces.append(SPACE)
            scan += 1
            continue

        # A word starts at `scan`, so the output needs its next word here.
        while text[end - 1] == SPACE:
            end -= 1
        start = end
        while start > 0 and text[start - 1] != SPACE:
            start -= 1
        pieces.append(text[start:end])
        end = start

        # Skip the word that used to be in this slot.
        while scan < n and text[scan] != SPACE:
            scan += 1
    return "".join(pieces)


def reverse_words_mirror_gaps(text: str) -> str:
    """Reverse the whole sequence of words and gaps."""
    chars = list(text)
    mirror_gaps_in_place(chars)
    return "".join(chars)


# ---------------------------------------------------------------------------
# Versions that change a list of single characters
# ---------------------------------------------------------------------------

def reverse_words_in_place(chars: List[str]) -> None:
    """Apply the base rule in place. The list becomes shorter if spaces go away."""
    mirror_gaps_in_place(chars)
    length = _compact(chars)
    # `del chars[length:]` is shorter, but CPython first copies the removed
    # references to a temporary buffer, which can cost O(n) extra space.
    while len(chars) > length:
        chars.pop()


def mirror_gaps_in_place(chars: List[str]) -> None:
    """Reverse everything, then reverse each word again to repair its letters."""
    _check_characters(chars)
    n = len(chars)
    _reverse(chars, 0, n)
    start = 0
    while start < n:
        if chars[start] == SPACE:
            start += 1
            continue
        end = _word_end(chars, start)
        _reverse(chars, start, end)
        start = end


def keep_gaps_in_place(chars: List[str]) -> None:
    """Swap the outermost pair of words, then move inward.

    O(1) extra space. The time is O(n * k), because a pair with different
    lengths forces everything between the two words to shift.
    """
    _check_characters(chars)
    left, right = 0, len(chars)     # the part that is not finished is [left, right)
    while True:
        while left < right and chars[left] == SPACE:
            left += 1
        while left < right and chars[right - 1] == SPACE:
            right -= 1
        if left == right:
            return                  # no word is left
        left_end = _word_end(chars, left)
        if left_end == right:
            return                  # one word is left, and it is already in place
        right_start = right
        while chars[right_start - 1] != SPACE:
            right_start -= 1

        left_length = left_end - left
        right_length = right - right_start
        if left_length == right_length:
            for offset in range(left_length):
                i, j = left + offset, right_start + offset
                chars[i], chars[j] = chars[j], chars[i]
        else:
            # A M B becomes B M A: reverse the block, then repair each part.
            _reverse(chars, left, right)
            _reverse(chars, left, left + right_length)
            _reverse(chars, left + right_length, right - left_length)
            _reverse(chars, right - left_length, right)
        left += right_length
        right -= left_length


def keep_gaps_in_place_linear(chars: List[str]) -> None:
    """Store only the gap lengths, then rebuild the spacing from the right end."""
    _check_characters(chars)
    gaps = _gap_lengths(chars)
    if len(gaps) == 1:
        return                      # there is no word

    mirror_gaps_in_place(chars)
    read = _compact(chars)          # chars[0:read] holds the words with single spaces
    write = len(chars)
    for index in range(len(gaps) - 1, 0, -1):
        for _ in range(gaps[index]):
            write -= 1
            chars[write] = SPACE
        # The word before this gap moves right, last letter first. Every inner
        # gap has at least one space, so write >= read holds and no unread
        # letter is overwritten.
        while read > 0 and chars[read - 1] != SPACE:
            read -= 1
            write -= 1
            chars[write] = chars[read]
        read -= 1                   # skip the single separator
    for index in range(gaps[0]):
        chars[index] = SPACE


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _check_characters(chars: List[str]) -> None:
    """Raise ValueError before any change if an element is not one character."""
    for index, item in enumerate(chars):
        if not isinstance(item, str) or len(item) != 1:
            raise ValueError(f"element {index} is not a single character: {item!r}")


def _reverse(chars: List[str], start: int, end: int) -> None:
    """Reverse chars[start:end] with swaps, so no slice is copied."""
    end -= 1
    while start < end:
        chars[start], chars[end] = chars[end], chars[start]
        start += 1
        end -= 1


def _word_end(chars: List[str], start: int) -> int:
    """Return the index just after the word that contains `start`."""
    end = start
    while end < len(chars) and chars[end] != SPACE:
        end += 1
    return end


def _compact(chars: List[str]) -> int:
    """Move the words left with single spaces between them. Return the new length."""
    write = 0
    read = 0
    n = len(chars)
    while read < n:
        if chars[read] == SPACE:
            read += 1
            continue
        if write > 0:
            chars[write] = SPACE
            write += 1
        while read < n and chars[read] != SPACE:
            chars[write] = chars[read]
            write += 1
            read += 1
    return write


def _gap_lengths(chars: List[str]) -> List[int]:
    """Return k + 1 lengths. The first and the last one can be zero."""
    gaps = [0]
    in_word = False
    for ch in chars:
        if ch != SPACE:
            in_word = True
            continue
        if in_word:
            gaps.append(0)
            in_word = False
        gaps[-1] += 1
    if in_word:
        gaps.append(0)
    return gaps


if __name__ == "__main__":
    sample = "  hi   big world "
    print(repr(reverse_words(sample)))
    print(repr(reverse_words_keep_gaps(sample)))
    print(repr(reverse_words_mirror_gaps(sample)))
