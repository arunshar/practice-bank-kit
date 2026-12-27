"""Remove Duplicate Letters, with three practice variants."""

from collections import Counter

LOWERCASE = "abcdefghijklmnopqrstuvwxyz"


def remove_duplicate_letters(text: str) -> str:
    """Return the smallest string that keeps each distinct letter of text once.

    The kept letters stay in their original order. Raise ValueError when text
    holds anything other than the ASCII letters a to z.
    """
    if any(char not in LOWERCASE for char in text):
        raise ValueError("text must hold only the letters a to z")
    return smallest_distinct_subsequence(text)


def smallest_distinct_subsequence(text: str) -> str:
    """Return the smallest string that keeps each distinct character once.

    Any character is allowed, and order is by Unicode code point.
    """
    last_index = {char: i for i, char in enumerate(text)}
    kept: list[str] = []      # the best result so far, used as a stack
    in_kept: set[str] = set()

    for i, char in enumerate(text):
        if char in in_kept:
            continue  # the copy we already hold sits at least as well
        # Drop a larger character when another copy of it is still to come.
        while kept and kept[-1] > char and last_index[kept[-1]] > i:
            in_kept.remove(kept.pop())
        kept.append(char)
        in_kept.add(char)
    return "".join(kept)


def largest_distinct_subsequence(text: str) -> str:
    """Return the largest string that keeps each distinct character once.

    Any character is allowed, and order is by Unicode code point.
    """
    last_index = {char: i for i, char in enumerate(text)}
    kept: list[str] = []
    in_kept: set[str] = set()

    for i, char in enumerate(text):
        if char in in_kept:
            continue
        # The only change from the smallest version is this comparison.
        while kept and kept[-1] < char and last_index[kept[-1]] > i:
            in_kept.remove(kept.pop())
        kept.append(char)
        in_kept.add(char)
    return "".join(kept)


def smallest_with_limit(text: str, limit: int) -> str:
    """Return the smallest string with min(limit, count) copies per character.

    Here count is how often the character appears in text. The kept characters
    stay in their original order. Raise ValueError unless limit is an integer
    of at least 1.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be an integer of at least 1")

    remaining = Counter(text)  # copies at positions not processed yet
    need = {char: min(limit, count) for char, count in remaining.items()}
    kept: list[str] = []
    held: Counter[str] = Counter()

    for char in text:
        remaining[char] -= 1
        if held[char] == need[char]:
            continue
        # Drop the top only if the copies left can still fill its quota.
        while kept and kept[-1] > char:
            top = kept[-1]
            if held[top] - 1 + remaining[top] < need[top]:
                break
            kept.pop()
            held[top] -= 1
        kept.append(char)
        held[char] += 1
    return "".join(kept)
