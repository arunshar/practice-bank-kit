"""u061: TinyURL encode and decode, with three variants."""

from __future__ import annotations

import random
import secrets
import string
from typing import Dict, Optional

SHORT_PREFIX = "http://tiny.url/"
CODE_CHARACTERS = string.ascii_letters + string.digits  # 62 ASCII characters
MAX_ALIAS_LENGTH = 30

_ALIAS_CHARACTERS = frozenset(CODE_CHARACTERS + "-_")


def _require_long_url(long_url: object) -> None:
    """Raise ValueError unless long_url is a non-empty string."""
    if not isinstance(long_url, str) or not long_url:
        raise ValueError("long_url must be a non-empty string")


def _to_base62(number: int) -> str:
    """Write a positive integer in base 62, most significant digit first."""
    digits = []
    while number:
        number, remainder = divmod(number, 62)
        digits.append(CODE_CHARACTERS[remainder])
    return "".join(reversed(digits))


def _lookup(url_of_code: Dict[str, str], short_url: object) -> str:
    """Return the long URL stored for short_url, or an empty string."""
    if not isinstance(short_url, str):
        raise ValueError("short_url must be a string")
    if not short_url.startswith(SHORT_PREFIX):
        return ""
    return url_of_code.get(short_url[len(SHORT_PREFIX):], "")


class Codec:
    """Shorten URLs, and give a repeated long URL its earlier short URL."""

    def __init__(self) -> None:
        self._next_id = 1
        self._url_of_code: Dict[str, str] = {}
        self._code_of_url: Dict[str, str] = {}

    def encode(self, long_url: str) -> str:
        """Return the short URL for long_url. Raise ValueError if it is empty or not a string."""
        _require_long_url(long_url)
        code = self._code_of_url.get(long_url)
        if code is None:
            # Each number is used once, so each numeral is new.
            code = _to_base62(self._next_id)
            self._next_id += 1
            self._code_of_url[long_url] = code
            self._url_of_code[code] = long_url
        return SHORT_PREFIX + code

    def decode(self, short_url: str) -> str:
        """Return the long URL for short_url, or "" if this object never returned it."""
        return _lookup(self._url_of_code, short_url)


class FreshCodec:
    """Shorten URLs, and give a new short URL on every call."""

    def __init__(self) -> None:
        self._next_id = 1
        self._url_of_code: Dict[str, str] = {}

    def encode(self, long_url: str) -> str:
        """Return a short URL that was never returned before, even for a repeated long_url."""
        _require_long_url(long_url)
        code = _to_base62(self._next_id)
        self._next_id += 1
        self._url_of_code[code] = long_url
        return SHORT_PREFIX + code

    def decode(self, short_url: str) -> str:
        """Return the long URL for short_url, or "" if this object never returned it."""
        return _lookup(self._url_of_code, short_url)


class HardToGuessCodec:
    """Shorten URLs with codes of one fixed length that do not reveal each other."""

    def __init__(self, code_length: int = 7, rng: Optional[random.Random] = None) -> None:
        """Set the code length. Raise ValueError unless it is an integer of at least 1."""
        if isinstance(code_length, bool) or not isinstance(code_length, int) or code_length < 1:
            raise ValueError("code_length must be an integer of at least 1")
        self._code_length = code_length
        # SystemRandom reads the operating system's secure source.
        self._rng = rng if rng is not None else secrets.SystemRandom()
        self._url_of_code: Dict[str, str] = {}
        self._code_of_url: Dict[str, str] = {}

    def encode(self, long_url: str) -> str:
        """Return the short URL for long_url. Raise RuntimeError if no code is left for a new one."""
        _require_long_url(long_url)
        code = self._code_of_url.get(long_url)
        if code is None:
            code = self._unused_code()
            self._code_of_url[long_url] = code
            self._url_of_code[code] = long_url
        return SHORT_PREFIX + code

    def decode(self, short_url: str) -> str:
        """Return the long URL for short_url, or "" if this object never returned it."""
        return _lookup(self._url_of_code, short_url)

    def _unused_code(self) -> str:
        """Draw random codes until one is free."""
        if len(self._url_of_code) >= 62 ** self._code_length:
            raise RuntimeError("every code of this length is in use")
        while True:
            code = "".join(self._rng.choices(CODE_CHARACTERS, k=self._code_length))
            if code not in self._url_of_code:
                return code


class AliasCodec:
    """Shorten URLs, and also let the caller choose the code."""

    def __init__(self) -> None:
        self._next_id = 1
        self._url_of_code: Dict[str, str] = {}  # automatic codes and aliases
        self._code_of_url: Dict[str, str] = {}  # automatic codes only

    def encode(self, long_url: str) -> str:
        """Return the automatic short URL for long_url. It is never an existing alias."""
        _require_long_url(long_url)
        code = self._code_of_url.get(long_url)
        if code is None:
            code = _to_base62(self._next_id)
            while code in self._url_of_code:  # an alias already took this code
                self._next_id += 1
                code = _to_base62(self._next_id)
            self._next_id += 1
            self._code_of_url[long_url] = code
            self._url_of_code[code] = long_url
        return SHORT_PREFIX + code

    def encode_with_alias(self, long_url: str, alias: str) -> str:
        """Return SHORT_PREFIX + alias. Raise ValueError if alias is malformed or taken."""
        _require_long_url(long_url)
        if (
            not isinstance(alias, str)
            or not 1 <= len(alias) <= MAX_ALIAS_LENGTH
            or not _ALIAS_CHARACTERS.issuperset(alias)
        ):
            raise ValueError("alias has a bad length or a bad character")
        if self._url_of_code.get(alias, long_url) != long_url:
            raise ValueError("alias already stands for a different URL")
        self._url_of_code[alias] = long_url
        return SHORT_PREFIX + alias

    def decode(self, short_url: str) -> str:
        """Return the long URL for short_url, or "" if this object never returned it."""
        return _lookup(self._url_of_code, short_url)
