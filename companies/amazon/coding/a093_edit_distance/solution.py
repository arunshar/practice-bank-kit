"""a093: Edit Distance with a reversal follow-up."""

from __future__ import annotations

# One edit is (kind, index, letter). See edit_script for the exact meaning.
Edit = tuple[str, int, str]


def _check_words(word1: str, word2: str) -> None:
    if not isinstance(word1, str) or not isinstance(word2, str):
        raise TypeError("both words must be strings")


def _build_table(word1: str, word2: str) -> list[list[int]]:
    """dp[i][j] is the distance from the first i letters of word1 to the first j of word2."""
    rows, cols = len(word1) + 1, len(word2) + 1
    dp = [[0] * cols for _ in range(rows)]
    for i in range(rows):
        dp[i][0] = i  # Delete all i letters.
    for j in range(cols):
        dp[0][j] = j  # Insert all j letters.
    for i in range(1, rows):
        for j in range(1, cols):
            if word1[i - 1] == word2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]  # The last letters match, so keep them.
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j - 1],  # Replace word1[i - 1] by word2[j - 1].
                    dp[i - 1][j],      # Delete word1[i - 1].
                    dp[i][j - 1],      # Insert word2[j - 1].
                )
    return dp


def edit_distance(word1: str, word2: str) -> int:
    """Return the minimum number of single-letter inserts, deletes and replaces
    that turn word1 into word2.

    Raise TypeError when either argument is not a string.
    """
    _check_words(word1, word2)
    return _build_table(word1, word2)[-1][-1]


def edit_distance_small_memory(word1: str, word2: str) -> int:
    """Return the same number as edit_distance.

    The extra memory must stay small when either one of the two words is short,
    even if the other word is very long.
    Raise TypeError when either argument is not a string.
    """
    _check_words(word1, word2)
    # Swapping the words swaps inserts with deletes, so the answer is unchanged.
    longer, shorter = (word1, word2) if len(word1) >= len(word2) else (word2, word1)
    previous = list(range(len(shorter) + 1))
    for i, letter in enumerate(longer, start=1):
        current = [i]
        for j, other in enumerate(shorter, start=1):
            if letter == other:
                current.append(previous[j - 1])
            else:
                current.append(1 + min(previous[j - 1], previous[j], current[j - 1]))
        previous = current
    return previous[-1]


def _check_cost(cost: int, name: str) -> None:
    if isinstance(cost, bool) or not isinstance(cost, int):
        raise TypeError(f"{name} must be an int")
    if cost < 0:
        raise ValueError(f"{name} must not be negative")


def edit_distance_with_reversal(word1: str, word2: str, reversal_cost: int = 1) -> int:
    """Return the minimum total cost to turn word1 into word2 when the whole current
    word may also be reversed at most once, at any moment.

    Each insert, delete or replace costs 1. The reversal costs reversal_cost.
    Raise TypeError when a word is not a string or reversal_cost is not an int
    (a bool is not accepted). Raise ValueError when reversal_cost is negative.
    """
    _check_words(word1, word2)
    _check_cost(reversal_cost, "reversal_cost")
    plain = edit_distance_small_memory(word1, word2)
    # The length gap is a lower bound on the edits, with or without a reversal.
    if reversal_cost + abs(len(word1) - len(word2)) >= plain:
        return plain
    # Edits made before the reversal can be mirrored and made after it instead,
    # so it is enough to try the reversal as the very first step.
    return min(plain, reversal_cost + edit_distance_small_memory(word1[::-1], word2))


def edit_distance_with_rotation(word1: str, word2: str, rotation_cost: int = 1) -> int:
    """Return the minimum total cost to turn word1 into word2 when the whole current
    word may also be rotated at most once, at any moment.

    A rotation moves any number of letters from the front to the end.
    Each insert, delete or replace costs 1. The rotation costs rotation_cost.
    Raise TypeError when a word is not a string or rotation_cost is not an int
    (a bool is not accepted). Raise ValueError when rotation_cost is negative.
    """
    _check_words(word1, word2)
    _check_cost(rotation_cost, "rotation_cost")
    best = edit_distance_small_memory(word1, word2)
    # No plan with a rotation can cost less than this.
    if rotation_cost + abs(len(word1) - len(word2)) >= best:
        return best
    # A rotation can be moved in front of all edits, so try every start word.
    for k in range(1, len(word1)):
        rotated = word1[k:] + word1[:k]
        best = min(best, rotation_cost + edit_distance_small_memory(rotated, word2))
    return best


def edit_distance_with_swap(word1: str, word2: str, swap_cost: int = 1) -> int:
    """Return the minimum total cost to turn word1 into word2 when the letters at
    any two positions of word1 may also be exchanged once, before the first edit.

    Each insert, delete or replace costs 1. The exchange costs swap_cost.
    Raise TypeError when a word is not a string or swap_cost is not an int
    (a bool is not accepted). Raise ValueError when swap_cost is negative.
    """
    _check_words(word1, word2)
    _check_cost(swap_cost, "swap_cost")
    best = edit_distance_small_memory(word1, word2)
    if swap_cost + abs(len(word1) - len(word2)) >= best:
        return best
    for i in range(len(word1)):
        for j in range(i + 1, len(word1)):
            if word1[i] == word1[j]:
                continue  # Exchanging equal letters changes nothing.
            swapped = word1[:i] + word1[j] + word1[i + 1:j] + word1[i] + word1[j + 1:]
            best = min(best, swap_cost + edit_distance_small_memory(swapped, word2))
    return best


def edit_script(word1: str, word2: str) -> list[Edit]:
    """Return a shortest list of edits that turns word1 into word2.

    Apply the edits in list order. Each index refers to the word as it stands
    just before that edit:
      ("replace", index, letter) puts letter at index,
      ("delete", index, "") removes the letter at index,
      ("insert", index, letter) puts letter in front of index, and an index equal
      to the current length appends it.
    Edits are listed from the right end of the word to the left end. Work from the
    right end: when the last remaining letters are equal, keep them. Otherwise, among
    the choices that stay shortest, prefer replace, then delete, then insert.
    Raise TypeError when either argument is not a string.
    """
    _check_words(word1, word2)
    dp = _build_table(word1, word2)
    i, j = len(word1), len(word2)
    script: list[Edit] = []
    # The first i letters are still untouched here, so index i is valid as it is.
    while i > 0 or j > 0:
        if i > 0 and j > 0 and word1[i - 1] == word2[j - 1]:
            i, j = i - 1, j - 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            script.append(("replace", i - 1, word2[j - 1]))
            i, j = i - 1, j - 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            script.append(("delete", i - 1, ""))
            i -= 1
        else:
            script.append(("insert", i, word2[j - 1]))
            j -= 1
    return script
