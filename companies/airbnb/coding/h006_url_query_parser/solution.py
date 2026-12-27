"""h006: URL query-string parser."""
from __future__ import annotations

import re
from typing import Union

Scalar = Union[str, int, bool, None]
Value = Union[Scalar, list[Scalar]]

# int(text, 16) also accepts " 1", "+1" and non-ASCII digits, so check first.
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
# The usual spelling of a whole number, short enough for a signed 64-bit value.
_WHOLE_NUMBER = re.compile(r"0|-?[1-9][0-9]{0,17}")


def unquote(text: str) -> str:
    """Return text with every valid percent escape replaced by its character.

    Escaped bytes are read as UTF-8, and invalid bytes become U+FFFD.
    A percent sign without two hex digits after it stays unchanged.
    """
    pieces: list[str] = []
    pending = bytearray()  # escaped bytes that sit next to each other
    i = 0
    while i < len(text):
        pair = text[i + 1:i + 3]
        if (text[i] == "%" and len(pair) == 2
                and pair[0] in _HEX_DIGITS and pair[1] in _HEX_DIGITS):
            pending.append(int(pair, 16))
            i += 3
            continue
        if pending:
            # One character may span several bytes, so decode the whole run.
            pieces.append(pending.decode("utf-8", errors="replace"))
            pending.clear()
        pieces.append(text[i])
        i += 1
    pieces.append(pending.decode("utf-8", errors="replace"))
    return "".join(pieces)


def _segments(url: str) -> list[str]:
    """Return the raw, non-empty parameters of the URL."""
    before_fragment = url.partition("#")[0]
    query = before_fragment.partition("?")[2]
    return [segment for segment in query.split("&") if segment]


def _add(result: dict[str, Value], key: str, value: Scalar) -> None:
    """Store a value, and switch to a list on the second occurrence."""
    if key not in result:
        result[key] = value
        return
    current = result[key]
    if isinstance(current, list):  # a single value is never a list
        current.append(value)
    else:
        result[key] = [current, value]


def parse_query(
    url: str,
    missing: Union[str, bool, None] = True,
    plus_as_space: bool = False,
) -> dict[str, Value]:
    """Return the decoded query parameters of url as a dictionary.

    A key that occurs once maps to its value. A key that occurs more often
    maps to the list of its values in order. A key without "=" gets the value
    `missing`, which must be True, "" or None. Any other choice raises
    ValueError. When plus_as_space is true, a literal "+" means a space.
    """
    # Use identity for True, because 1 == True in Python.
    if not (missing is True or missing is None
            or (isinstance(missing, str) and missing == "")):
        raise ValueError('missing must be True, "" or None')

    result: dict[str, Value] = {}
    for segment in _segments(url):
        if plus_as_space:
            segment = segment.replace("+", " ")  # before "%2B" becomes "+"
        raw_key, equals, raw_value = segment.partition("=")
        # Decode only now, so an encoded "&" or "=" cannot split anything.
        _add(result, unquote(raw_key), unquote(raw_value) if equals else missing)
    return result


def _typed_value(text: str, convert: bool) -> Scalar:
    """Remove one pair of quotes, or convert an unquoted value if asked."""
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1]
    if convert:
        if text in ("true", "false"):
            return text == "true"
        if _WHOLE_NUMBER.fullmatch(text):
            return int(text)
    return text


def parse_typed_query(url: str, convert: bool = False) -> dict[str, Value]:
    """Return the query parameters of url under the typed-value rules.

    A bare key, or a bare key written as "!key", is a true boolean. A value in
    double quotes is a string without the quotes. With convert=False every
    scalar is returned as a string, so a true boolean is "true". With
    convert=True, booleans and whole numbers are returned as bool and int.
    """
    result: dict[str, Value] = {}
    for segment in _segments(url):
        raw_key, equals, raw_value = segment.partition("=")
        if equals:
            value = _typed_value(unquote(raw_value), convert)
        else:
            raw_key = raw_key.removeprefix("!")
            if not raw_key:
                continue  # a lone "!" names no field
            value = True if convert else "true"
        _add(result, unquote(raw_key), value)
    return result
