"""f056: turn a dictionary trie into one string and read it back."""

from __future__ import annotations

from typing import Iterable, Iterator

# Every text format below is a rendering of the same three events, met on a
# depth-first walk that visits children in character order.
_DOWN = "down"  # move to a child, the event also carries the character
_WORD = "word"  # the current node ends a word
_UP = "up"      # go back to the parent

_WORD_MARK = "*"
_UP_MARK = "^"
_ESCAPE = "\\"
_SPECIAL = frozenset((_WORD_MARK, _UP_MARK, _ESCAPE))
_LETTERS = frozenset("abcdefghijklmnopqrstuvwxyz")  # the question says lowercase
_DIGITS = frozenset("0123456789")

_Event = tuple[str, str]


class TrieNode:
    """One trie node: `children` maps a character to a node, `is_word` is a bool."""

    __slots__ = ("children", "is_word")

    def __init__(self) -> None:
        self.children: dict[str, TrieNode] = {}
        self.is_word = False


def build_trie(words: Iterable[str]) -> TrieNode:
    """Return the root of a trie that holds exactly the given words.

    Raise ValueError for a repeated word, an item that is not a string, or a
    single string passed in place of a collection of words.
    """
    if isinstance(words, str):
        raise ValueError("expected a collection of words, got one string")
    root = TrieNode()
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"not a string: {word!r}")
        node = root
        for char in word:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = TrieNode()
            node = child
        if node.is_word:
            raise ValueError(f"repeated word: {word!r}")
        node.is_word = True
    return root


def _walk(root: TrieNode) -> Iterator[_Event]:
    """Yield the events of the walk. An explicit stack allows very long words."""
    if root.is_word:
        yield _WORD, ""
    # A None entry means "climb now". Children go on in reverse order, so that
    # the smallest character comes off first.
    stack: list[tuple[str, TrieNode] | None] = sorted(
        root.children.items(), reverse=True)
    while stack:
        entry = stack.pop()
        if entry is None:
            yield _UP, ""
            continue
        char, node = entry
        yield _DOWN, char
        if node.is_word:
            yield _WORD, ""
        stack.append(None)
        # Characters differ between siblings, so nodes are never compared.
        stack.extend(sorted(node.children.items(), reverse=True))


def _read_words(events: Iterable[_Event]) -> Iterator[str]:
    """Replay the events and yield each word. Reject what _walk cannot produce."""
    path: list[str] = []
    # last_child[d] is the last child taken from the open node at depth d.
    # The empty string is smaller than every character.
    last_child = [""]
    previous = ""
    for kind, char in events:
        if kind == _DOWN:
            if char <= last_child[-1]:
                raise ValueError("children are repeated or out of order")
            last_child[-1] = char
            last_child.append("")
            path.append(char)
        elif kind == _WORD:
            if previous not in ("", _DOWN):
                raise ValueError("misplaced end of word")
            yield "".join(path)
        else:
            if not path:
                raise ValueError("climbs above the root")
            if previous == _DOWN:
                raise ValueError("a branch ends without a word")
            path.pop()
            last_child.pop()
        previous = kind
    if path:
        raise ValueError("the text stops too early")


def _checked_letters(words: Iterable[str]) -> Iterator[str]:
    """Pass words through, and reject any character outside a to z."""
    if isinstance(words, str):
        raise ValueError("expected a collection of words, got one string")
    for word in words:
        if not isinstance(word, str) or not _LETTERS.issuperset(word):
            raise ValueError(f"not a lowercase word: {word!r}")
        yield word


def _require_text(text: object) -> None:
    if not isinstance(text, str):
        raise ValueError("expected a string")


# ---------------------------------------------------------------- base problem

def serialize(words: Iterable[str]) -> str:
    """Return one string that holds the dictionary of unique lowercase words.

    Raise ValueError for a repeated word or for a character outside a to z.
    """
    marks = {_WORD: _WORD_MARK, _UP: _UP_MARK}
    root = build_trie(_checked_letters(words))
    return "".join(char or marks[kind] for kind, char in _walk(root))


def deserialize(text: str) -> list[str]:
    """Return the sorted words held by a string that `serialize` produced.

    Raise ValueError for any input that `serialize` cannot produce.
    """
    _require_text(text)
    return list(iter_words([text]))


# ------------------------------------------------- variant 1: arrival in chunks

def _base_events(chunks: Iterable[str]) -> Iterator[_Event]:
    for chunk in chunks:
        _require_text(chunk)
        for char in chunk:
            if char == _WORD_MARK:
                yield _WORD, ""
            elif char == _UP_MARK:
                yield _UP, ""
            elif char in _LETTERS:
                yield _DOWN, char
            else:
                raise ValueError(f"unexpected character: {char!r}")


def iter_words(chunks: Iterable[str]) -> Iterator[str]:
    """Yield the words in sorted order from the pieces of a `serialize` string.

    The pieces may be cut anywhere. Raise ValueError when the pieces do not
    form a string that `serialize` can produce.
    """
    return _read_words(_base_events(chunks))


# --------------------------------------------------- variant 2: smaller string

def serialize_compact(words: Iterable[str]) -> str:
    """Return a string for the dictionary that meets the tighter size limit.

    Raise ValueError for the same inputs as `serialize`.
    """
    out: list[str] = []
    climb: int | None = None  # None means that no word has just ended
    for kind, char in _walk(build_trie(_checked_letters(words))):
        if kind == _WORD:
            climb = 0
        elif kind == _UP:
            climb += 1  # every leaf is a word, so climb is a number here
        else:
            if climb is not None:
                out.append(str(climb))
                climb = None
            out.append(char)
    if climb is not None:
        out.append(str(climb))
    return "".join(out)


def _compact_events(text: str) -> Iterator[_Event]:
    i = 0
    while i < len(text):
        char = text[i]
        if char in _LETTERS:
            yield _DOWN, char
            i += 1
            continue
        start = i
        while i < len(text) and text[i] in _DIGITS:
            i += 1
        digits = text[start:i]
        if not digits:
            raise ValueError(f"unexpected character: {char!r}")
        if len(digits) > 1 and digits[0] == "0":
            raise ValueError("a number has a leading zero")
        # A climb cannot be longer than the text, so a huge number is wrong.
        if len(digits) > len(str(len(text))):
            raise ValueError("a number is too large")
        yield _WORD, ""
        for _ in range(int(digits)):
            yield _UP, ""


def deserialize_compact(text: str) -> list[str]:
    """Return the sorted words held by a string from `serialize_compact`.

    Raise ValueError for any input that `serialize_compact` cannot produce.
    """
    _require_text(text)
    return list(_read_words(_compact_events(text)))


# -------------------------------------------- variant 3: words of any characters

def serialize_any(words: Iterable[str]) -> str:
    """Return one string for unique words that may hold any characters.

    Raise ValueError for a repeated word or an item that is not a string.
    """
    out: list[str] = []
    for kind, char in _walk(build_trie(words)):
        if kind == _WORD:
            out.append(_WORD_MARK)
        elif kind == _UP:
            out.append(_UP_MARK)
        else:
            out.append(_ESCAPE + char if char in _SPECIAL else char)
    return "".join(out)


def _escaped_events(text: str) -> Iterator[_Event]:
    chars = iter(text)
    for char in chars:
        if char == _WORD_MARK:
            yield _WORD, ""
        elif char == _UP_MARK:
            yield _UP, ""
        elif char == _ESCAPE:
            char = next(chars, "")
            if char not in _SPECIAL:
                raise ValueError("bad escape")
            yield _DOWN, char
        else:
            yield _DOWN, char


def deserialize_any(text: str) -> list[str]:
    """Return the words held by a `serialize_any` string, by code point order.

    Raise ValueError for any input that `serialize_any` cannot produce.
    """
    _require_text(text)
    return list(_read_words(_escaped_events(text)))


# ------------------------------------------- variant 4: lookup on the string

def contains(text: str, word: str) -> bool:
    """Return whether `word` is in the dictionary held by a `serialize` string.

    `text` must come from `serialize`. Raise ValueError if either argument is
    not a string.
    """
    _require_text(text)
    _require_text(word)
    depth = 0    # depth of the current node
    matched = 0  # how many leading letters of `word` the current path follows
    for char in text:
        if char == _WORD_MARK:
            if depth == matched == len(word):
                return True
        elif char == _UP_MARK:
            depth -= 1
            if depth < matched:
                return False  # the only branch that could hold the word is done
        else:
            if depth == matched < len(word) and char == word[depth]:
                matched += 1
            depth += 1
    return False
