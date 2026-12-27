"""URL query-string parser with percent decoding, repeated keys and typed values.

All functions run in linear time in the length of the URL.
"""
from __future__ import annotations

import re
from typing import Union

Scalar = Union[str, int, bool, None]
Value = Union[Scalar, list[Scalar]]

_ESCAPE_RUN = re.compile(r"(?:%[0-9A-Fa-f]{2})+")
_INTEGER = re.compile(r"0|-?[1-9][0-9]{0,17}")


def _decode_run(match: re.Match[str]) -> str:
    """Decode one run of neighboring percent escapes as UTF-8."""
    raw = bytes.fromhex(match.group().replace("%", ""))
    return raw.decode("utf-8", errors="replace")


def unquote(text: str) -> str:
    """Decode the percent escapes in text and keep malformed escapes as they are."""
    return _ESCAPE_RUN.sub(_decode_run, text)


def _split_query(url: str) -> list[str]:
    """Return the raw, non-empty parameters in the query part of url."""
    _, _, query = url.partition("?")
    query, _, _ = query.partition("#")
    return [part for part in query.split("&") if part]


def _store(params: dict[str, Value], key: str, value: Scalar) -> None:
    """Add value under key, and collect repeated keys in a list."""
    existing = params.get(key)
    if not existing:
        params[key] = value
    elif isinstance(existing, list):
        existing.append(value)
    else:
        params[key] = [existing, value]


def parse_query(
    url: str,
    missing: Union[str, bool, None] = True,
    plus_as_space: bool = False,
) -> dict[str, Value]:
    """Return the decoded query parameters of url.

    A key that appears once maps to its value, and a repeated key maps to the
    list of its values in order. A key with no "=" maps to `missing`, which
    must be True, "" or None. With plus_as_space=True, a "+" means a space.
    """
    if missing is not True and missing is not None and missing != "":
        raise ValueError('missing must be True, "" or None')

    params: dict[str, Value] = {}
    for part in _split_query(url):
        if plus_as_space:
            part = part.replace("+", " ")
        key, equals, value = part.partition("=")
        _store(params, unquote(key), unquote(value) if equals else missing)
    return params


def _coerce(text: str, convert: bool) -> Scalar:
    """Strip one pair of double quotes, or convert an unquoted value."""
    if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
        return text[1:-1]
    if convert and text in ("true", "false"):
        return text == "true"
    if convert and _INTEGER.fullmatch(text):
        return int(text)
    return text


def parse_typed_query(url: str, convert: bool = False) -> dict[str, Value]:
    """Return the query parameters of url under the typed-value rules.

    A bare key, written as "key" or "!key", is a true boolean. A quoted value
    is always a string. With convert=False every scalar is a string, and with
    convert=True booleans and whole numbers become bool and int.
    """
    params: dict[str, Value] = {}
    for part in _split_query(url):
        key, equals, value = part.partition("=")
        if equals:
            _store(params, key, _coerce(unquote(value), convert))
            continue
        name = unquote(key.removeprefix("!"))
        if name:
            _store(params, name, True if convert else "true")
    return params
