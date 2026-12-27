"""s042: Count substrings with equal grouped zeros and ones."""

from typing import Iterable


def _check_binary(text: str) -> None:
    """Raise ValueError when text holds anything other than ASCII 0 and 1."""
    for char in text:
        if char != "0" and char != "1":
            raise ValueError(f"expected only '0' and '1', got {char!r}")


def count_grouped_substrings(s: str) -> int:
    """Return how many substrings have equally many 0s and 1s, each grouped.

    Each occurrence counts separately. The empty string returns 0.
    Raise ValueError if s holds a character other than '0' or '1'.
    """
    _check_binary(s)
    if not s:
        return 0

    total = 0
    previous_run = 0  # Length of the finished run just before the current one.
    current_run = 1  # Length of the run that ends at the current index.
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            current_run += 1
        else:
            # The current run is complete, so its pair with the run before it
            # is final. The first run pairs with length 0 and adds nothing.
            total += min(previous_run, current_run)
            previous_run, current_run = current_run, 1

    # No character change follows the last run, so add its pair here.
    return total + min(previous_run, current_run)


def count_grouped_substrings_in_chunks(chunks: Iterable[str]) -> int:
    """Return the same count for the string formed by joining the chunks.

    A counted substring may cross chunk borders. Empty chunks change nothing.
    Raise ValueError if a chunk holds a character other than '0' or '1'.
    """
    total = 0
    previous_run = 0
    current_run = 0
    last_char = ""  # No character has been read yet.
    for chunk in chunks:
        _check_binary(chunk)
        for char in chunk:
            if char == last_char:
                current_run += 1
            else:
                previous_run, current_run = current_run, 1
                last_char = char
            # One valid substring ends here exactly when the previous run is
            # at least as long as the current run is so far.
            if current_run <= previous_run:
                total += 1
    return total


def count_distinct_grouped_substrings(s: str) -> int:
    """Return how many different texts occur among the counted substrings.

    Raise ValueError if s holds a character other than '0' or '1'.
    """
    _check_binary(s)
    # longest[c] is the largest half-length of a valid text that ends in c.
    longest = {"0": 0, "1": 0}
    previous_run = 0
    current_run = 0
    last_char = ""
    for char in s:
        if char == last_char:
            current_run += 1
        else:
            previous_run, current_run = current_run, 1
            last_char = char
        longest[char] = max(longest[char], min(previous_run, current_run))
    # Half-lengths 1 up to the largest one all occur, once per order.
    return longest["0"] + longest["1"]
