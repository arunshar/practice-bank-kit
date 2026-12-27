"""Configurable logger built from pluggable handlers, with keyword search.

Every behavior is a LogHandler. Loggers compose handlers, and stores own the
messages together with the search over them.
"""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from typing import Callable, Iterable, Iterator, Mapping, Optional, Sequence


class LogHandler(ABC):
    """Base class for one logging behavior."""

    @abstractmethod
    def handle(self, message: str) -> tuple[str, bool]:
        """Return (new_message, should_print)."""


class RemoveStringHandler(LogHandler):
    """Delete every occurrence of a fixed string."""

    def __init__(self, target: str) -> None:
        if not isinstance(target, str):
            raise TypeError("target must be a string")
        if not target:
            raise ValueError("target must not be empty")
        self._target = target

    def handle(self, message: str) -> tuple[str, bool]:
        return message.replace(self._target, ""), True


class TruncateHandler(LogHandler):
    """Keep at most the first max_chars characters."""

    def __init__(self, max_chars: int) -> None:
        if isinstance(max_chars, bool) or not isinstance(max_chars, int):
            raise TypeError("max_chars must be an integer")
        if max_chars < 0:
            raise ValueError("max_chars must be zero or more")
        self._max_chars = max_chars

    def handle(self, message: str) -> tuple[str, bool]:
        return message[:self._max_chars], True


class CapitalizeHandler(LogHandler):
    """Convert the whole message to upper case."""

    def handle(self, message: str) -> tuple[str, bool]:
        return message.upper(), True


class SearchableStore(ABC):
    """Ordered message storage with keyword search."""

    def __init__(self, case_sensitive: bool = True) -> None:
        self._messages: list[str] = []
        self._case_sensitive = case_sensitive

    def messages(self) -> list[str]:
        """Return a copy of all stored messages, oldest first."""
        return list(self._messages)

    @abstractmethod
    def append(self, message: str) -> None:
        """Store one message."""

    @abstractmethod
    def search(self, keywords: Sequence[str]) -> list[str]:
        """Return stored messages matching any keyword, in stored order."""

    def _normalize(self, text: str) -> str:
        return text if self._case_sensitive else text.casefold()

    def _clean_keywords(self, keywords: Sequence[str]) -> list[str]:
        """Validate and normalize keywords, dropping repeated ones."""
        if isinstance(keywords, str):
            raise TypeError("keywords must be a list of strings")
        cleaned = list(dict.fromkeys(self._normalize(k) for k in keywords))
        if "" in cleaned:
            raise ValueError("a keyword must not be empty")
        return cleaned


class WordStore(SearchableStore):
    """Whole-word search backed by an inverted index."""

    def __init__(self, case_sensitive: bool = True) -> None:
        super().__init__(case_sensitive)
        self._index: dict[str, list[int]] = {}

    def append(self, message: str) -> None:
        """Store one message and index its words."""
        position = len(self._messages)
        self._messages.append(message)
        for word in self._normalize(message).split(" "):
            if word:
                self._index.setdefault(word, []).append(position)

    def search(self, keywords: Sequence[str]) -> list[str]:
        """Return each message containing any keyword once, in stored order."""
        results: list[str] = []
        last = -1
        for position in heapq.merge(*self._postings(keywords)):
            if position != last:
                results.append(self._messages[position])
                last = position
        return results

    def search_with_repeats(self, keywords: Sequence[str]) -> Iterator[str]:
        """Yield matches one keyword at a time, each in stored order."""
        postings = self._postings(keywords)
        return (self._messages[p] for positions in postings for p in positions)

    def _postings(self, keywords: Sequence[str]) -> list[list[int]]:
        words = self._clean_keywords(keywords)
        if any(" " in word for word in words):
            raise ValueError("a keyword must be a single word")
        return [self._index[w] for w in words if w in self._index]


class SubstringStore(SearchableStore):
    """Substring search by scanning the stored messages."""

    def append(self, message: str) -> None:
        """Store one message."""
        self._messages.append(message)

    def search(self, keywords: Sequence[str]) -> list[str]:
        """Return each message containing any keyword as a substring."""
        needles = self._clean_keywords(keywords)
        results: list[str] = []
        for message in self._messages:
            haystack = message if self._case_sensitive else message.lower()
            if any(needle in haystack for needle in needles):
                results.append(message)
        return results


class StoreHandler(LogHandler):
    """Store messages for later search and suppress printing."""

    def __init__(self, store: Optional[SearchableStore] = None) -> None:
        self.store: SearchableStore = WordStore() if store is None else store

    def handle(self, message: str) -> tuple[str, bool]:
        self.store.append(message)
        return message, False


class Logger:
    """Run handlers as a pipeline, each on the previous handler's output."""

    def __init__(self, handlers: Iterable[LogHandler],
                 sink: Callable[[str], None] = print) -> None:
        self._handlers = list(handlers)
        self._sink = sink

    def log(self, message: str) -> Optional[str]:
        """Return the printed message, or None when printing is suppressed."""
        for handler in self._handlers:
            message, should_print = handler.handle(message)
            if not should_print:
                return None
        self._sink(message)
        return message


class IndependentLogger:
    """Run every handler on the original message."""

    def __init__(self, handlers: Iterable[LogHandler],
                 sink: Callable[[str], None] = print) -> None:
        self._handlers = list(handlers)
        self._sink = sink

    def log(self, message: str) -> list[str]:
        """Print each allowed copy and return the copies in handler order."""
        printed: list[str] = []
        for handler in self._handlers:
            output, should_print = handler.handle(message)
            if should_print:
                self._sink(output)
                printed.append(output)
        return printed


HANDLER_TYPES: Mapping[str, Callable[..., LogHandler]] = {
    "remove": RemoveStringHandler,
    "truncate": TruncateHandler,
    "capitalize": CapitalizeHandler,
    "store": StoreHandler,
}


def build_handlers(
    specs: Iterable[tuple[str, Mapping[str, object]]],
    extra_types: Optional[Mapping[str, Callable[..., LogHandler]]] = None,
) -> list[LogHandler]:
    """Create handlers from (type_name, keyword_arguments) pairs, in order.

    Entries in extra_types take precedence over the built-in names.
    """
    types = {**HANDLER_TYPES, **(extra_types or {})}
    handlers: list[LogHandler] = []
    for name, arguments in specs:
        if name not in types:
            raise ValueError(f"unknown handler type: {name!r}")
        handlers.append(types[name](**arguments))
    return handlers
