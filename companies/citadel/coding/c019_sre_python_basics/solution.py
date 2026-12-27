"""c019: five short Python tasks for an SRE screen, plus two variants."""

import heapq
import re
from typing import Dict, List, Optional, Sequence, Union

Number = Union[int, float]

# \w is "alphanumeric or underscore", so [^\W_] is one letter or digit.
_NORMALIZED_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)*")


def print_repeated(n: int, message: str) -> None:
    """Print message n times with one blank line between copies.

    Print nothing when n is 0. Raise ValueError when n is negative.
    """
    _check_count(n)
    for copy_index in range(n):
        if copy_index > 0:
            print()  # The separator belongs before every copy but the first.
        print(message)


def squares_reversed(numbers: Sequence[Number]) -> List[Number]:
    """Return a new list of the squares of numbers, last number first."""
    return [value * value for value in reversed(numbers)]


def print_fizzbuzz(n: int) -> None:
    """Print the values 1 to n, one per line, with the FizzBuzz replacements.

    Multiples of 3 print Fizz, multiples of 5 print Buzz, and multiples of
    both print FizzBuzz. Print nothing when n is 0. Raise ValueError when n
    is negative.
    """
    _check_count(n)
    for value in range(1, n + 1):
        if value % 15 == 0:  # Test "both" first, or Fizz would win.
            print("FizzBuzz")
        elif value % 3 == 0:
            print("Fizz")
        elif value % 5 == 0:
            print("Buzz")
        else:
            print(value)


def count_words(text: str) -> Dict[str, int]:
    """Return a dictionary from each word of text to its number of occurrences.

    Words are separated by whitespace. Case and punctuation are kept.
    """
    return _tally(text.split())


def second_largest(numbers: Sequence[int]) -> Optional[int]:
    """Return the second-largest distinct value in numbers.

    Return None when there are fewer than two distinct values.
    """
    # None means "not seen yet". No integer could play that part safely,
    # because every integer is also a legal input.
    largest: Optional[int] = None
    second: Optional[int] = None
    for value in numbers:
        if largest is None or value > largest:
            largest, second = value, largest
        elif value < largest and (second is None or value > second):
            second = value
    return second


def count_words_normalized(text: str) -> Dict[str, int]:
    """Return word counts that ignore letter case and punctuation.

    A word is a run of letters and digits. An apostrophe stays when it stands
    between two of them. Keys are case-folded.
    """
    # Fold after matching, because folding can add combining marks that would
    # split a word.
    return _tally([word.casefold() for word in _NORMALIZED_WORD.findall(text)])


def kth_largest_distinct(numbers: Sequence[int], k: int) -> Optional[int]:
    """Return the k-th largest distinct value in numbers.

    Return None when there are fewer than k distinct values. Raise ValueError
    when k is below 1.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    kept: List[int] = []  # Min-heap of the k largest distinct values so far.
    members = set()  # The same values, for the duplicate check.
    for value in numbers:
        if value in members:
            continue
        if len(kept) < k:
            heapq.heappush(kept, value)
            members.add(value)
        elif value > kept[0]:
            members.remove(heapq.heapreplace(kept, value))
            members.add(value)
    return kept[0] if len(kept) == k else None


def _check_count(n: int) -> None:
    if n < 0:
        raise ValueError("n must not be negative")


def _tally(words: List[str]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for word in words:
        counts[word] = counts.get(word, 0) + 1
    return counts


if __name__ == "__main__":
    print_repeated(2, "hello")
    print(squares_reversed([1, 2, 3]))
    print_fizzbuzz(5)
    print(count_words("the cat sat on the mat"))
    print(second_largest([3, 1, 4, 4, 5, 5, 2]))
