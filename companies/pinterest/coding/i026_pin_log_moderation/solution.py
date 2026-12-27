"""Reference solution for i026: alerts for watched users who post banned phrases."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Iterator
from typing import NamedTuple


class LogEntry(NamedTuple):
    """One line of the pin log."""

    user: str
    text: str


class Alert(NamedTuple):
    """One log entry that needs moderation, with its 0-based stream position."""

    index: int
    user: str
    text: str


class PinLogMonitor:
    """Decide which log entries need an alert.

    An entry needs an alert when its user is in userset and its text contains
    at least one phrase of textset. With ignore_case, upper and lower case are
    equal. With whole_words, a letter, digit or underscore must not touch the
    match on either side. Raise ValueError if either collection is a single
    string or holds a value that is not a string, or if a phrase is empty.
    """

    def __init__(
        self,
        userset: Iterable[str],
        textset: Iterable[str],
        ignore_case: bool = False,
        whole_words: bool = False,
    ) -> None:
        self._users = _checked_strings(userset, "userset")
        self._ignore_case = ignore_case
        self._whole_words = whole_words

        # Aho-Corasick. Each state stands for one prefix of some phrase, and
        # state 0 is the empty prefix.
        self._children: list[dict[str, int]] = [{}]
        self._depth: list[int] = [0]  # Length of the prefix of each state.
        self._phrases_at: list[list[str]] = [[]]  # Phrases equal to the prefix.
        for phrase in _checked_strings(textset, "textset"):
            if not phrase:
                raise ValueError("a banned phrase must not be empty")
            self._insert(phrase)
        self._link_states()

    def has_banned_phrase(self, text: str) -> bool:
        """Return whether text contains a banned phrase, for any user."""
        return next(self._matching_states(self._prepared(text)), 0) != 0

    def matched_phrases(self, text: str) -> list[str]:
        """Return each banned phrase that occurs in text once, in sorted order.

        Phrases are returned exactly as they were given in textset.
        """
        states = set(self._matching_states(self._prepared(text), distinct=True))
        return sorted(p for state in states for p in self._phrases_at[state])

    def check(self, user: str, text: str) -> bool:
        """Return whether an entry with this user and text needs an alert."""
        if not isinstance(user, str) or not isinstance(text, str):
            raise ValueError("user and text must be strings")
        # The cheap test goes first, so most texts are never scanned.
        return user in self._users and self.has_banned_phrase(text)

    def alerts(self, entries: Iterable[LogEntry]) -> Iterator[Alert]:
        """Yield one Alert per entry that needs it, in stream order.

        Each alert is available before the next entry is read. Raise ValueError
        on reaching an entry that is not a (user, text) tuple of strings.
        """
        for index, entry in enumerate(entries):
            if not isinstance(entry, tuple) or len(entry) != 2:
                raise ValueError(f"entry {index} is not a (user, text) tuple")
            user, text = entry
            if self.check(user, text):
                yield Alert(index, user, text)

    def _prepared(self, text: str) -> str:
        """Validate text and fold its case when the option asks for it."""
        if not isinstance(text, str):
            raise ValueError("text must be a string")
        return text.casefold() if self._ignore_case else text

    def _insert(self, phrase: str) -> None:
        """Add one phrase to the trie."""
        state = 0
        for char in self._prepared(phrase):
            following = self._children[state].get(char)
            if following is None:
                following = len(self._children)
                self._children[state][char] = following
                self._children.append({})
                self._depth.append(self._depth[state] + 1)
                self._phrases_at.append([])
            state = following
        self._phrases_at[state].append(phrase)

    def _link_states(self) -> None:
        """Compute the two links of every state in breadth-first order.

        fail[s] is the longest proper suffix of s that is also a state.
        nearest[s] is the longest phrase that is a suffix of s, or 0. It may
        be s itself.
        """
        self._fail = [0] * len(self._children)
        self._nearest = [0] * len(self._children)
        queue = deque(self._children[0].values())
        while queue:
            state = queue.popleft()
            # The fail state is shorter, so its own links are already final.
            if self._phrases_at[state]:
                self._nearest[state] = state
            else:
                self._nearest[state] = self._nearest[self._fail[state]]
            for char, child in self._children[state].items():
                self._fail[child] = self._step(self._fail[state], char)
                queue.append(child)

    def _step(self, state: int, char: str) -> int:
        """Return the longest state that is a suffix of state + char."""
        while state and char not in self._children[state]:
            state = self._fail[state]
        return self._children[state].get(char, 0)

    def _matching_states(self, text: str, distinct: bool = False) -> Iterator[int]:
        """Yield the state of each phrase match, ordered by end position.

        With distinct, a state may be yielded only the first time it matches.
        """
        seen: set[int] = set()
        state = 0
        for end, char in enumerate(text, start=1):
            state = self._step(state, char)
            match = self._nearest[state]
            if not match:
                continue
            if self._whole_words and end < len(text) and _is_word_char(text[end]):
                continue
            # Visit every phrase that ends here, from longest to shortest.
            while match:
                start = end - self._depth[match]
                if not self._whole_words:
                    if distinct:
                        if match in seen:
                            break  # Its shorter suffixes were yielded with it.
                        seen.add(match)
                    yield match
                elif start == 0 or not _is_word_char(text[start - 1]):
                    yield match
                match = self._nearest[self._fail[match]]


def pin_log_alerts(
    entries: Iterable[LogEntry], userset: Iterable[str], textset: Iterable[str]
) -> list[Alert]:
    """Return every alert of a finite log as a list."""
    return list(PinLogMonitor(userset, textset).alerts(entries))


def _is_word_char(char: str) -> bool:
    return char.isalnum() or char == "_"


def _checked_strings(values: Iterable[str], name: str) -> frozenset[str]:
    """Copy a collection of strings into a set, or raise ValueError."""
    if isinstance(values, (str, bytes)) or not isinstance(values, Iterable):
        raise ValueError(f"{name} must be a collection of strings")
    items = list(values)
    if not all(isinstance(item, str) for item in items):
        raise ValueError(f"{name} must hold only strings")
    return frozenset(items)
