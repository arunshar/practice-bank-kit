"""a124: Valid Palindrome, with two practice variants."""

from __future__ import annotations

import unicodedata


def is_palindrome(text: str) -> bool:
    """Return True if the ASCII letters and digits of text read the same both ways.

    Letter case is ignored and every other character is skipped. Text with no
    ASCII letter or digit gives True. Raise TypeError if text is not a string.
    """
    _require_string(text)
    left, right = _first_mismatch(text, 0, len(text) - 1)
    return left >= right


def is_palindrome_with_one_removal(text: str) -> bool:
    """Return True if removing at most one counted character leaves a palindrome.

    The counted characters are the ASCII letters and digits of text, with letter
    case ignored. Raise TypeError if text is not a string.
    """
    _require_string(text)
    left, right = _first_mismatch(text, 0, len(text) - 1)
    if left >= right:
        return True
    # One character of the mismatched pair has to go. Try each of them.
    after_left = _first_mismatch(text, left + 1, right)
    after_right = _first_mismatch(text, left, right - 1)
    return after_left[0] >= after_left[1] or after_right[0] >= after_right[1]


def is_palindrome_unicode(text: str) -> bool:
    """Return True if the letters and digits of any script read the same both ways.

    A character counts when str.isalnum accepts it. Case is ignored under full
    Unicode case folding. Composed and decomposed spellings of one accented
    letter are equal. Raise TypeError if text is not a string.
    """
    _require_string(text)
    folded = unicodedata.normalize("NFC", text).casefold()
    # Folding can split a letter into a base and marks, so compose once more.
    kept = [ch for ch in unicodedata.normalize("NFC", folded) if ch.isalnum()]
    return all(kept[i] == kept[-1 - i] for i in range(len(kept) // 2))


def _require_string(text: object) -> None:
    if not isinstance(text, str):
        raise TypeError("text must be a string")


def _counts(ch: str) -> bool:
    """Return True for the 62 ASCII letters and digits only."""
    return ch.isascii() and ch.isalnum()


def _first_mismatch(text: str, left: int, right: int) -> tuple[int, int]:
    """Move two pointers inward over text[left..right], both ends included.

    Return the first pair of counted positions whose characters differ. If there
    is no such pair, return a pair with left >= right.
    """
    while left < right:
        if not _counts(text[left]):
            left += 1
        elif not _counts(text[right]):
            right -= 1
        elif text[left].lower() != text[right].lower():
            return left, right
        else:
            left += 1
            right -= 1
    return left, right
