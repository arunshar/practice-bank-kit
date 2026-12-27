"""r005: configurable logger with handlers and message search."""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from typing import Callable, Iterable, Iterator, Mapping, Optional, Sequence


# ---------------------------------------------------------------- handlers

class LogHandler(ABC):
    """One configurable behavior that a logger can apply to a message."""

    @abstractmethod
    def handle(self, message: str) -> tuple[str, bool]:
        """Return (new_message, should_print) for one message."""


class RemoveStringHandler(LogHandler):
    """Remove every occurrence of target from a message, then allow printing."""

    def __init__(self, target: str) -> None:
        """Keep target. Raise ValueError when empty, and TypeError when not text."""
        if not isinstance(target, str):
            raise TypeError("target must be a string")
        if not target:
            raise ValueError("target must not be empty")
        self._target = target

    def handle(self, message: str) -> tuple[str, bool]:
        """Return the message without target, and True."""
        return message.replace(self._target, ""), True


class TruncateHandler(LogHandler):
    """Keep at most max_chars leading characters, then allow printing."""

    def __init__(self, max_chars: int) -> None:
        """Keep max_chars. Raise ValueError when negative, TypeError when no int."""
        if isinstance(max_chars, bool) or not isinstance(max_chars, int):
            raise TypeError("max_chars must be an integer")
        # message[:-3] would silently drop the tail, so reject it here.
        if max_chars < 0:
            raise ValueError("max_chars must be zero or more")
        self._max_chars = max_chars

    def handle(self, message: str) -> tuple[str, bool]:
        """Return the first max_chars characters of the message, and True."""
        return message[:self._max_chars], True


class CapitalizeHandler(LogHandler):
    """Uppercase the whole message, then allow printing."""

    def handle(self, message: str) -> tuple[str, bool]:
        """Return the message with every letter in upper case, and True."""
        return message.upper(), True


# ------------------------------------------------------- stores and search

class SearchableStore(ABC):
    """An ordered collection of messages that can be searched by keywords."""

    def __init__(self, case_sensitive: bool = True) -> None:
        """Start empty. case_sensitive decides whether letter case matters."""
        self._messages: list[str] = []
        self._case_sensitive = case_sensitive

    def messages(self) -> list[str]:
        """Return a new list of every stored message, oldest first."""
        return list(self._messages)

    @abstractmethod
    def append(self, message: str) -> None:
        """Store one message after all earlier ones."""

    @abstractmethod
    def search(self, keywords: Sequence[str]) -> list[str]:
        """Return each stored message that matches at least one keyword.

        Messages come back in stored order, and each stored entry appears at
        most once. An empty keyword list returns an empty list. Raise
        ValueError for an invalid keyword, and TypeError when keywords is a
        single string.
        """

    def _normalize(self, text: str) -> str:
        return text if self._case_sensitive else text.casefold()

    def _clean_keywords(self, keywords: Sequence[str]) -> list[str]:
        """Validate, normalize and deduplicate, keeping first-seen order."""
        if isinstance(keywords, str):
            raise TypeError("keywords must be a list of strings")
        cleaned = dict.fromkeys(self._normalize(word) for word in keywords)
        if "" in cleaned:
            raise ValueError("a keyword must not be empty")
        return list(cleaned)


class WordStore(SearchableStore):
    """A store where a keyword matches a whole space-separated word.

    A keyword that contains a space is invalid here.
    """

    def __init__(self, case_sensitive: bool = True) -> None:
        """Start empty. case_sensitive decides whether letter case matters."""
        super().__init__(case_sensitive)
        # word -> increasing positions of the messages that contain it
        self._positions: dict[str, list[int]] = {}

    def append(self, message: str) -> None:
        """Store one message after all earlier ones."""
        position = len(self._messages)
        self._messages.append(message)
        # The set makes a repeated word add the position only once.
        for word in set(self._normalize(message).split(" ")):
            if word:
                self._positions.setdefault(word, []).append(position)

    def search(self, keywords: Sequence[str]) -> list[str]:
        """Return each stored message that contains any keyword as a word.

        Messages come back in stored order, and each stored entry appears at
        most once. An empty keyword list returns an empty list. Raise
        ValueError for an invalid keyword, and TypeError when keywords is a
        single string.
        """
        result: list[str] = []
        previous = -1
        # The merged stream is sorted, so equal positions are neighbors.
        for position in heapq.merge(*self._position_lists(keywords)):
            if position != previous:
                result.append(self._messages[position])
                previous = position
        return result

    def search_with_repeats(self, keywords: Sequence[str]) -> Iterator[str]:
        """Yield matches keyword by keyword, allowing repeated messages.

        Distinct keywords are served in the given order. Within one keyword,
        messages come in stored order. A message that contains several of the
        keywords is yielded once for each of them. Keyword errors are raised
        by the call itself, as in search.
        """
        lists = self._position_lists(keywords)  # validate before iterating
        return (self._messages[p] for positions in lists for p in positions)

    def _position_lists(self, keywords: Sequence[str]) -> list[list[int]]:
        words = self._clean_keywords(keywords)
        if any(" " in word for word in words):
            raise ValueError("a keyword must be a single word")
        return [self._positions[w] for w in words if w in self._positions]


class SubstringStore(SearchableStore):
    """A store where a keyword matches anywhere inside a message."""

    def append(self, message: str) -> None:
        """Store one message after all earlier ones."""
        self._messages.append(message)

    def search(self, keywords: Sequence[str]) -> list[str]:
        """Return each stored message that contains any keyword as a substring.

        Messages come back in stored order, and each stored entry appears at
        most once. An empty keyword list returns an empty list. Raise
        ValueError for an empty keyword, and TypeError when keywords is a
        single string.
        """
        needles = self._clean_keywords(keywords)
        result: list[str] = []
        for message in self._messages:
            text = self._normalize(message)
            if any(needle in text for needle in needles):
                result.append(message)
        return result


class StoreHandler(LogHandler):
    """Store each message and stop it from being printed."""

    def __init__(self, store: Optional[SearchableStore] = None) -> None:
        """Write into store, or into a new WordStore when store is None."""
        # "store or WordStore()" would break if a store ever defined __len__.
        self.store: SearchableStore = WordStore() if store is None else store

    def handle(self, message: str) -> tuple[str, bool]:
        """Store the message, then return it unchanged with False."""
        self.store.append(message)
        return message, False


# ----------------------------------------------------------------- loggers

class Logger:
    """A logger whose handlers run in order, each on the previous result."""

    def __init__(self, handlers: Iterable[LogHandler],
                 sink: Callable[[str], None] = print) -> None:
        """Keep a copy of the handler list. sink receives printed messages."""
        self._handlers = list(handlers)
        self._sink = sink

    def log(self, message: str) -> Optional[str]:
        """Run every handler, then print unless some handler refused.

        Return the printed message, or None when nothing was printed.
        """
        allowed = True
        for handler in self._handlers:
            message, should_print = handler.handle(message)
            allowed = allowed and should_print
        if not allowed:
            return None
        self._sink(message)
        return message


class IndependentLogger:
    """A logger whose handlers each receive the original message."""

    def __init__(self, handlers: Iterable[LogHandler],
                 sink: Callable[[str], None] = print) -> None:
        """Keep a copy of the handler list. sink receives printed messages."""
        self._handlers = list(handlers)
        self._sink = sink

    def log(self, message: str) -> list[str]:
        """Print one copy for each handler that allows printing.

        Return the printed copies in handler order.
        """
        printed: list[str] = []
        for handler in self._handlers:
            output, should_print = handler.handle(message)
            if should_print:
                self._sink(output)
                printed.append(output)
        return printed


# ----------------------------------------------------------- configuration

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
    """Return one new handler per (type_name, keyword_arguments) pair, in order.

    Names come from HANDLER_TYPES and from extra_types, and extra_types wins
    when both define a name. Raise ValueError for an unknown name.
    """
    types = {**HANDLER_TYPES, **(extra_types or {})}
    handlers: list[LogHandler] = []
    for name, arguments in specs:
        if name not in types:
            raise ValueError(f"unknown handler type: {name!r}")
        handlers.append(types[name](**arguments))
    return handlers
