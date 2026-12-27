"""s055: extract email addresses from a semicolon-separated log string."""

from itertools import chain
from typing import Iterable, Iterator, List, Optional, Tuple

# What the scanner is currently inside.
_TEXT, _QUOTE, _COMMENT = range(3)
# Where the scanner is relative to the angle brackets of the current record.
_BEFORE, _INSIDE, _AFTER = range(3)
# Unquoted characters that this light check refuses inside an address.
_FORBIDDEN = frozenset(",:[]\\)")


class _Address:
    """Builds one candidate address and notices when it cannot be valid."""

    def __init__(self) -> None:
        self.local: List[str] = []
        self.domain: List[str] = []
        self.part = self.local  # the side of "@" that receives characters
        self.gap = False        # whitespace was seen after a non-empty part
        self.broken = False

    def add_plain(self, ch: str) -> None:
        """Take one character that is outside quotes."""
        if self.broken:
            return              # stop storing, so junk text costs no memory
        if ch.isspace():
            self.gap = bool(self.part)
        elif ch == "@":
            if self.part is self.domain:
                self.broken = True      # second "@"
            self.part = self.domain
            self.gap = False            # whitespace before "@" is harmless
        elif self.gap or ch in _FORBIDDEN:
            self.broken = True          # whitespace split the part in two
        else:
            self.part.append(ch)

    def add_quoted(self, ch: str) -> None:
        """Take one character of a quoted string, including its quote marks."""
        if self.gap or self.part is self.domain:
            self.broken = True
        if not self.broken:
            self.part.append(ch)

    def result(self) -> Optional[str]:
        if self.broken or not self.local or not self.domain:
            return None
        return "".join(self.local) + "@" + "".join(self.domain)


class _Record:
    """Everything remembered about the record that is being read."""

    def __init__(self) -> None:
        self.name: List[str] = []
        self.address = _Address()
        self.where = _BEFORE
        self.broken = False

    def add_plain(self, ch: str) -> None:
        if ch == "<":
            if self.where != _BEFORE:
                self.broken = True
            self.where = _INSIDE
            self.address = _Address()   # the earlier text was only a name
        elif ch == ">":
            if self.where != _INSIDE:
                self.broken = True
            self.where = _AFTER
        elif self.where != _AFTER:
            self.address.add_plain(ch)
            if self.where == _BEFORE:
                self.name.append(ch)

    def add_quoted(self, ch: str, in_name: bool) -> None:
        """in_name is False for quote marks and escaping backslashes."""
        if self.where != _AFTER:
            self.address.add_quoted(ch)
            if in_name and self.where == _BEFORE:
                self.name.append(ch)

    def result(self) -> Optional[Tuple[str, str]]:
        if self.broken or self.where == _INSIDE:
            return None
        address = self.address.result()
        if address is None:
            return None
        if self.where == _BEFORE:
            return "", address          # bare record, so the text was no name
        return " ".join("".join(self.name).split()), address


def _scan(chars: Iterable[str]) -> Iterator[Tuple[str, str]]:
    """Yield (name, address) for each valid record, reading chars once."""
    record = _Record()
    mode = _TEXT
    depth = 0           # number of open comment parentheses
    escaped = False     # the previous character was an active backslash

    for ch in chars:
        if mode == _COMMENT:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    mode = _TEXT
        elif mode == _QUOTE:
            if escaped:
                escaped = False
                record.add_quoted(ch, in_name=True)
            elif ch == "\\":
                escaped = True
                record.add_quoted(ch, in_name=False)
            elif ch == '"':
                mode = _TEXT
                record.add_quoted(ch, in_name=False)
            else:
                record.add_quoted(ch, in_name=True)
        elif ch == ";":
            found = record.result()
            if found is not None:
                yield found
            record = _Record()
        elif ch == "(":
            mode, depth = _COMMENT, 1
        elif ch == '"':
            mode = _QUOTE
            record.add_quoted(ch, in_name=False)
        else:
            record.add_plain(ch)

    # The last record has no semicolon. An open quote or comment voids it.
    if mode == _TEXT:
        found = record.result()
        if found is not None:
            yield found


def _distinct_addresses(chars: Iterable[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for _, address in _scan(chars):
        key = address.lower()
        if key not in seen:
            seen.add(key)
            result.append(address)
    return result


def extract_emails(log: str) -> List[str]:
    """Return the distinct valid addresses in log, in order of first appearance.

    Addresses that differ only in letter case are equal, and the first
    spelling is returned. Invalid records are skipped.
    """
    return _distinct_addresses(log)


def extract_emails_from_chunks(chunks: Iterable[str]) -> List[str]:
    """Return what extract_emails returns for the concatenation of chunks."""
    return _distinct_addresses(chain.from_iterable(chunks))


def extract_contacts(log: str) -> List[Tuple[str, str]]:
    """Return (name, address) for every valid record, in order.

    Duplicates are kept. The name is "" when the record has no angle brackets.
    """
    return list(_scan(log))
