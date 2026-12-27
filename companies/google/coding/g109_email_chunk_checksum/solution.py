"""Email checksum and verification string lookup, with its variants."""

from collections.abc import Iterable, Iterator
from string import ascii_lowercase

# The character at position i of this string has the value i.
_ORDER = ascii_lowercase + ":/."
_VALUES = {char: value for value, char in enumerate(_ORDER)}

_UNKNOWN_RULES = ("error", "skip", "zero")


def _check_arguments(verification: str, k: int) -> None:
    """Reject arguments for which no answer is defined."""
    if not verification:
        raise ValueError("verification must not be empty")
    # bool is a subclass of int, so it needs its own test.
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be an integer of at least 1")


def _value(char: str) -> int:
    """Return the number for one character."""
    try:
        return _VALUES[char]
    except KeyError:
        raise ValueError(f"unsupported character: {char!r}") from None


def build_verification_with_rules(
    email: str,
    verification: str,
    k: int,
    unknown: str = "error",
    keep_short: bool = True,
) -> str:
    """Return the output string under the chosen rules.

    `unknown` says what to do with a character that has no number. "error"
    raises ValueError, "skip" removes it from the email before the email is
    cut, and "zero" counts it as 0. `keep_short` says whether a final chunk
    with fewer than `k` characters produces an output character.
    """
    _check_arguments(verification, k)
    if unknown not in _UNKNOWN_RULES:
        raise ValueError(f"unknown must be one of {_UNKNOWN_RULES}")

    if unknown == "skip":
        email = "".join(char for char in email if char in _VALUES)
    if unknown == "zero":
        values = [_VALUES.get(char, 0) for char in email]
    else:
        values = [_value(char) for char in email]

    size = len(verification)
    end = len(values) if keep_short else len(values) - len(values) % k
    # Collect the characters in a list and join once at the end.
    output = [
        verification[sum(values[start : start + k]) % size]
        for start in range(0, end, k)
    ]
    return "".join(output)


def build_verification(email: str, verification: str, k: int) -> str:
    """Return one character of `verification` for each chunk of `email`.

    The chunks have `k` characters, and the last one may be shorter. Raise
    ValueError for an unsupported character, an empty `verification`, or a
    `k` that is not a positive integer.
    """
    return build_verification_with_rules(email, verification, k)


def stream_verification(
    pieces: Iterable[str], verification: str, k: int
) -> Iterator[str]:
    """Yield the output characters for an email that arrives in pieces.

    The pieces joined in order form the email. A chunk may cross pieces.
    Each character is yielded as soon as its chunk is complete. Bad
    `verification` or `k` raises at the call, and an unsupported character
    raises when it is reached.
    """
    _check_arguments(verification, k)

    def generate() -> Iterator[str]:
        total = 0  # checksum of the open chunk, kept small by the modulo
        filled = 0  # characters in the open chunk
        for piece in pieces:
            for char in piece:
                total = (total + _value(char)) % len(verification)
                filled += 1
                if filled == k:
                    yield verification[total]
                    total = filled = 0
        if filled:
            yield verification[total]

    return generate()


def overlapping_verification(email: str, verification: str, k: int) -> str:
    """Return one character for each full chunk that starts at any position.

    Chunks start at positions 0, 1, 2 and so on, and each has exactly `k`
    characters. Return the empty string when `email` is shorter than `k`.
    Invalid input raises ValueError as in `build_verification`.
    """
    _check_arguments(verification, k)
    values = [_value(char) for char in email]
    if len(values) < k:
        return ""
    size = len(verification)
    total = sum(values[:k])
    output = [verification[total % size]]
    # Move the chunk one step: add the new value and remove the old one.
    for new, old in zip(values[k:], values):
        total += new - old
        output.append(verification[total % size])
    return "".join(output)
