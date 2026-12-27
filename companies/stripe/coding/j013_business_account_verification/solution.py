"""Business account verification (KYC) from CSV.

The rules live in one ordered table. Each part of the interview adds one row to the
table, so the row loop never changes.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from collections.abc import Callable, Iterable, Iterator

BLOCKED_TERMS = ("ONLINE STORE", "ECOMMERCE", "RETAIL", "SHOP", "GENERAL MERCHANDISE")
IGNORED_WORDS = ("LLC", "Inc")

_FIELD_COUNT = 6
_NAME, _SHORT, _FULL = 1, 3, 4
_MIN_LENGTH, _MAX_LENGTH = 5, 31
_PHONE_MAX_LENGTH = 32

_BLOCKED = tuple(term.casefold() for term in BLOCKED_TERMS)
_IGNORED = frozenset(word.casefold() for word in IGNORED_WORDS)
# [^\W_] is "a letter or a digit". The lookarounds demand a word edge on both sides.
_BLOCKED_WHOLE = re.compile(
    r"(?<![^\W_])(?:" + "|".join(re.escape(term) for term in _BLOCKED) + r")(?![^\W_])"
)


# ---------------------------------------------------------------- entry points

def validate_businesses(csv_data: str, part: int = 5) -> str:
    """Return one output line per business, under the rules of Parts 1 to part."""
    return "\n".join(validate_stream(_text_lines(csv_data), part))


def validate_phone_screen(csv_data: str, whole_word: bool = False) -> str:
    """Variant 1: Return VERIFIED or NOT VERIFIED lines under the phone-screen rules."""
    output = []
    for fields in _rows(_text_lines(csv_data)):
        name = _printable_name(fields)
        if not name:
            continue
        passed = (
            _is_complete(fields)
            and _MIN_LENGTH <= len(fields[_FULL]) <= _PHONE_MAX_LENGTH  # untrimmed
            and not contains_blocked_term(fields[_FULL], whole_word)
            and name_matches(fields[_NAME], fields[_SHORT], "")  # only col4 counts
        )
        output.append(f"{'VERIFIED' if passed else 'NOT VERIFIED'}: {name}")
    return "\n".join(output)


# ---------------------------------------------------------------- reading rows

def _rows(lines: Iterable[str]) -> Iterator[list[str]]:
    """Yield the raw fields of each business row, without the header and blank lines."""
    # strict=True makes an unclosed quote an error. Without it, the open field would
    # silently swallow every business that follows.
    reader = csv.reader(lines, strict=True)
    header_seen = False
    try:
        for row in reader:
            if not row or (len(row) == 1 and not row[0].strip()):
                continue  # a blank line is not a business
            if not header_seen:
                header_seen = True
                continue
            yield row
    except csv.Error as error:
        raise ValueError(f"malformed CSV near line {reader.line_num}: {error}") from error


def _text_lines(csv_data: str) -> io.StringIO:
    # newline="" leaves line breaks inside quoted fields to the CSV reader.
    return io.StringIO(csv_data, newline="")


def _printable_name(fields: list[str]) -> str:
    """Return the trimmed name on one line, or "" when the row has no name field."""
    if len(fields) <= _NAME:
        return ""
    # A quoted name may hold a line break, which could forge an extra output line.
    return " ".join(fields[_NAME].strip().splitlines())


# ------------------------------------------------------------------- the rules

def contains_blocked_term(description: str, whole_word: bool = False) -> bool:
    """Return True when the description holds a blocked term, in any case.

    With whole_word=True, a term inside a longer word does not count.
    """
    text = description.casefold()
    if whole_word:
        return _BLOCKED_WHOLE.search(text) is not None
    return any(term in text for term in _BLOCKED)


def _words(text: str, ignore_punctuation: bool) -> set[str]:
    """Return the distinct comparable words of the text, without LLC and Inc."""
    if ignore_punctuation:
        # NFC joins a letter and its separate accent, so the accent is not deleted.
        text = unicodedata.normalize("NFC", text)
    words = text.casefold().split()
    if ignore_punctuation:
        words = ["".join(ch for ch in word if ch.isalnum()) for word in words]
    return {word for word in words if word and word not in _IGNORED}


def name_matches(
    name: str,
    short_description: str,
    full_description: str,
    ignore_punctuation: bool = False,
) -> bool:
    """Return True when at least half of the name's words appear in a description."""
    name_words = _words(name, ignore_punctuation)
    if not name_words:
        return False
    described = _words(short_description, ignore_punctuation) | _words(
        full_description, ignore_punctuation
    )
    # Integers avoid any question about rounding at exactly 50%.
    return 2 * len(name_words & described) >= len(name_words)


def _is_complete(fields: list[str]) -> bool:
    return len(fields) == _FIELD_COUNT and all(field.strip() for field in fields)


# (error code, test that a good row passes), in the order the task fixes. Rule k arrives
# in Part k. Later rules may index freely, because rule 1 proves there are six fields.
_RULES: tuple[tuple[str, Callable[[list[str]], bool]], ...] = (
    ("ERROR_MISSING_FIELDS", _is_complete),
    ("ERROR_INVALID_LENGTH", lambda f: _MIN_LENGTH <= len(f[_FULL].strip()) <= _MAX_LENGTH),
    ("ERROR_GENERIC_NAME", lambda f: not contains_blocked_term(f[_FULL])),
    ("ERROR_NAME_MISMATCH", lambda f: name_matches(f[_NAME], f[_SHORT], f[_FULL])),
)


def _verdict(fields: list[str], part: int) -> str:
    for code, passes in _RULES[:part]:  # Part 5 adds no rule, so the slice stops at four
        if not passes(fields):
            return code if part == 5 else "NOT VERIFIED"
    return "VERIFIED"


# ---------------------------------------------------------------- one line at a time

def validate_stream(lines: Iterable[str], part: int = 5) -> Iterator[str]:
    """Variant 5: Return an iterator over the output lines, for an iterable of input lines."""
    if isinstance(part, bool) or not isinstance(part, int) or not 1 <= part <= 5:
        raise ValueError("part must be an integer from 1 to 5")
    # Returning a generator, and not being one, makes a bad part fail at the call.
    return (f"{_verdict(row, part)}: {_printable_name(row)}" for row in _rows(lines))


if __name__ == "__main__":
    print(validate_businesses(
        "col1,col2,col3,col4,col5,col6\n"
        "BIZ001,Pawsome Pets Inc.,pawsomepets.com,Pawsome,PAWSOME PETS INC,Premium pet supplies\n"
        "BIZ004,Generic Store,generic.com,Store,RETAIL,Various items\n"
    ))
