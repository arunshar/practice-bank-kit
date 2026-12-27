"""CSV dataset validation, banned-word cleaning and stop-word counting."""
from __future__ import annotations

import re
from collections import Counter
from typing import Callable, Iterable, Iterator, NamedTuple

_WORD = re.compile(r"\w+")
_SPACES = re.compile(r"\s+")


class Dataset(NamedTuple):
    """Column names in header order, and one dict per row from column name to field text."""

    columns: list[str]
    rows: list[dict[str, str]]


class InvalidRow(NamedTuple):
    """One rejected row. Row 1 is the first row after the header."""

    row_number: int
    empty_columns: tuple[str, ...]
    extra_fields: int


class Report(NamedTuple):
    """The cleaned valid rows, the rejected rows and the total number of stop words."""

    dataset: Dataset
    invalid_rows: list[InvalidRow]
    stop_word_total: int


# ---------------------------------------------------------------- reading and writing CSV

def parse_csv(text: str) -> list[list[str]]:
    """Return every record of the CSV text as a list of strings, header included."""
    return list(iter_csv([text]))


def to_csv(dataset: Dataset) -> str:
    """Return CSV text for the header and the rows, with a newline after each record.
    Reading the text back gives the same column names and fields."""
    records = [dataset.columns]
    records += [[row[name] for name in dataset.columns] for row in dataset.rows]
    return "".join(_format_record(record) + "\n" for record in records)


def _format_record(record: list[str]) -> str:
    if record == [""]:
        return '""'  # an empty line would be skipped as blank
    return ",".join(
        '"' + field.replace('"', '""') + '"' if any(c in field for c in ',"\r\n\ufeff') else field
        for field in record
    )


# ---------------------------------------------------------------- Part 1

def validate_rows(text: str, blank_is_empty: bool = True) -> tuple[Dataset, list[InvalidRow]]:
    """Return the valid rows as a Dataset, and the list of invalid rows in input order.

    A row is invalid when a field is empty or missing, or when it has surplus fields.
    Whitespace-only fields count as empty unless blank_is_empty is False.
    Raise ValueError when the header is absent or has an empty or repeated name.
    """
    records = iter_csv([text])
    columns = next(records, None)
    if columns is None:
        raise ValueError("the text has no header")
    if any(not name.strip() for name in columns):
        raise ValueError("the header has an empty column name")
    if len(set(columns)) != len(columns):
        raise ValueError("the header repeats a column name")

    valid: list[dict[str, str]] = []
    invalid: list[InvalidRow] = []
    for number, record in enumerate(records, start=1):
        extra = max(0, len(record) - len(columns))
        padded = record + [""] * (len(columns) - len(record))
        row = dict(zip(columns, padded))
        empty = tuple(
            name for name, value in row.items()
            if not (value.strip() if blank_is_empty else value)
        )
        if empty or extra:
            invalid.append(InvalidRow(number, empty, extra))
        else:
            valid.append(row)
    return Dataset(columns, valid), invalid


# ---------------------------------------------------------------- shared helpers

def _normalizer(case_sensitive: bool) -> Callable[[str], str]:
    """The only place that decides how two words are compared."""
    return str if case_sensitive else str.casefold


def _word_set(words: Iterable[str], normalize: Callable[[str], str]) -> set[str]:
    if isinstance(words, str):
        raise ValueError("pass a list of words, not one string")
    result = set()
    for word in words:
        if not _WORD.fullmatch(word):
            raise ValueError(f"not a single word: {word!r}")
        result.add(normalize(word))
    return result


def _check_columns(dataset: Dataset, columns: Iterable[str]) -> list[str]:
    if isinstance(columns, str):
        raise ValueError("pass a list of column names, not one string")
    names = list(columns)
    unknown = [name for name in names if name not in dataset.columns]
    if unknown:
        raise ValueError(f"unknown columns: {unknown}")
    if len(set(names)) != len(names):
        raise ValueError("a column is named twice")
    return names


# ---------------------------------------------------------------- Part 2

def remove_banned_words(
    dataset: Dataset,
    columns: Iterable[str],
    banned_words: Iterable[str],
    mask: str | None = None,
    case_sensitive: bool = False,
) -> Dataset:
    """Return a new Dataset without the banned words in the named columns.

    With mask None each banned word is deleted, and the whitespace of a changed field is
    tidied. Otherwise each character of the word becomes the mask character. Only whole
    words match. Raise ValueError for a bad column, word or mask.
    """
    if mask is not None and (len(mask) != 1 or mask.isspace() or _WORD.match(mask)):
        raise ValueError("the mask must be one character that is not a space or word character")
    names = _check_columns(dataset, columns)
    normalize = _normalizer(case_sensitive)
    banned = _word_set(banned_words, normalize)

    def replace(match: re.Match[str]) -> str:
        word = match.group()
        if normalize(word) not in banned:
            return word
        return "" if mask is None else mask * len(word)

    def clean(text: str) -> str:
        result = _WORD.sub(replace, text)
        if mask is None and result != text:
            result = _SPACES.sub(" ", result).strip()
        return result

    rows = [{**row, **{name: clean(row[name]) for name in names}} for row in dataset.rows]
    return Dataset(list(dataset.columns), rows)


# ---------------------------------------------------------------- Part 3

def count_stop_words(
    dataset: Dataset,
    columns: Iterable[str],
    stop_words: Iterable[str],
    case_sensitive: bool = False,
) -> int:
    """Return the total number of stop-word occurrences across the named columns."""
    return sum(count_stop_words_by_word(dataset, columns, stop_words, case_sensitive).values())


def count_stop_words_by_word(
    dataset: Dataset,
    columns: Iterable[str],
    stop_words: Iterable[str],
    case_sensitive: bool = False,
) -> dict[str, int]:
    """Return how often each stop word occurs across the named columns.

    Keys are case-folded unless case_sensitive is True. Words that never occur are left
    out. Raise ValueError for a bad column or word.
    """
    names = _check_columns(dataset, columns)
    normalize = _normalizer(case_sensitive)
    stops = _word_set(stop_words, normalize)
    counts: Counter[str] = Counter()
    for row in dataset.rows:
        for name in names:
            for match in _WORD.finditer(row[name]):
                word = normalize(match.group())
                if word in stops:
                    counts[word] += 1
    return dict(counts)


# ---------------------------------------------------------------- input in pieces

# Where the reader is inside the current field.
_START, _PLAIN, _QUOTED, _CLOSED = range(4)


def iter_csv(chunks: Iterable[str]) -> Iterator[list[str]]:
    """Yield each record of the CSV text as a list of strings.

    The text is the concatenation of the chunks, which may be cut anywhere. Blank lines
    are skipped. Raise ValueError for an unclosed quote or for text after a closing quote.
    """
    state = _START
    field: list[str] = []
    record: list[str] = []
    first = True

    for chunk in chunks:
        for char in chunk:
            if first:
                first = False
                if char == "\ufeff":
                    continue

            if state == _QUOTED:
                if char == '"':
                    state = _CLOSED  # a real end, or the first half of ""
                else:
                    field.append(char)
            elif char == '"' and state == _START:
                state = _QUOTED
            elif char == '"' and state == _CLOSED:
                field.append('"')
                state = _QUOTED
            elif char == ",":
                record.append("".join(field))
                field = []
                state = _START
            elif char in "\r\n":
                # Nothing has been read since the last line end on a blank line. The \n of
                # a \r\n pair also lands here and is skipped in the same way.
                if record or state != _START:
                    record.append("".join(field))
                    yield record
                field, record, state = [], [], _START
            elif state == _CLOSED:
                raise ValueError(f"unexpected {char!r} after a closing quote")
            else:
                field.append(char)
                state = _PLAIN

    if state == _QUOTED:
        raise ValueError("a quoted field is never closed")
    if record or state != _START:  # the last line may have no line end
        record.append("".join(field))
        yield record


# ---------------------------------------------------------------- all parts together

def process_dataset(
    text: str,
    banned_columns: Iterable[str],
    banned_words: Iterable[str],
    count_columns: Iterable[str],
    stop_words: Iterable[str],
    mask: str | None = None,
    case_sensitive: bool = False,
) -> Report:
    """Validate the rows, clean the valid ones, then count stop words in the cleaned rows."""
    dataset, invalid = validate_rows(text)
    cleaned = remove_banned_words(dataset, banned_columns, banned_words, mask, case_sensitive)
    total = count_stop_words(cleaned, count_columns, stop_words, case_sensitive)
    return Report(cleaned, invalid, total)
