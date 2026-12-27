"""q027: remove the strings that are the beginning of a longer string."""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

KEEP_ALL = "keep_all"
KEEP_FIRST = "keep_first"
DROP_ALL = "drop_all"


def _checked_list(words: Iterable[str]) -> list[str]:
    """Copy the input to a list and reject anything that is not a list of strings."""
    if isinstance(words, str):
        raise ValueError("expected a collection of strings, not one string")
    result = list(words)
    for word in result:
        if not isinstance(word, str):
            raise ValueError("every item must be a string")
    return result


def _begins(shorter: Sequence, longer: Sequence) -> bool:
    """Say whether longer starts with shorter. Works for strings and tuples."""
    return longer[: len(shorter)] == shorter


def _extended_keys(keys: Iterable) -> set:
    """Return the keys that are a proper prefix of another key.

    After sorting the distinct keys, all keys that start with p stand in one
    block right behind p. So p has an extension exactly when its next
    neighbor starts with p.
    """
    ordered = sorted(set(keys))
    return {
        current
        for current, following in zip(ordered, ordered[1:])
        if _begins(current, following)
    }


def remove_prefix_strings(words: Iterable[str]) -> list[str]:
    """Return the strings that no longer string in the list starts with.

    Keep the input order and every equal copy. Raise ValueError for an item
    that is not a string, or for a single string in place of the list.
    """
    items = _checked_list(words)
    dropped = _extended_keys(items)
    return [word for word in items if word not in dropped]


def remove_prefix_strings_with_copies(words: Iterable[str], copies: str) -> list[str]:
    """Return the same strings as the base function, with a rule for equal copies.

    KEEP_ALL keeps every copy. KEEP_FIRST keeps only the first copy. DROP_ALL
    returns only strings that appear exactly once. Raise ValueError for any
    other rule and for bad input.
    """
    if copies not in (KEEP_ALL, KEEP_FIRST, DROP_ALL):
        raise ValueError("unknown rule for equal copies")
    survivors = remove_prefix_strings(words)
    if copies == KEEP_ALL:
        return survivors
    if copies == KEEP_FIRST:
        return list(dict.fromkeys(survivors))  # A dict keeps insertion order.
    counts: dict[str, int] = {}
    for word in survivors:
        counts[word] = counts.get(word, 0) + 1
    return [word for word in survivors if counts[word] == 1]


def remove_extended_strings(words: Iterable[str]) -> list[str]:
    """Return the strings that do not start with a shorter string of the list.

    Keep the input order and every equal copy. Raise ValueError for bad input.
    """
    items = _checked_list(words)
    kept: set[str] = set()
    last_kept: Optional[str] = None
    for word in sorted(set(items)):
        # Everything that starts with last_kept follows it in one block.
        if last_kept is None or not word.startswith(last_kept):
            kept.add(word)
            last_kept = word
    return [word for word in items if word in kept]


def _folder_names(path: str) -> tuple[str, ...]:
    """Split an absolute path into folder names. The root has no names."""
    if path == "/":
        return ()
    names = path.split("/")
    if len(names) < 2 or names[0] != "" or "" in names[1:]:
        raise ValueError("a path must look like / or /name/name")
    return tuple(names[1:])


def remove_parent_folders(paths: Iterable[str]) -> list[str]:
    """Return the paths that are not an ancestor of another path in the list.

    Keep the input order and every equal copy. Raise ValueError for bad input,
    which includes a relative path, an empty folder name and a trailing slash.
    """
    items = _checked_list(paths)
    keys = [_folder_names(path) for path in items]
    dropped = _extended_keys(keys)
    return [path for path, key in zip(items, keys) if key not in dropped]


def remove_suffix_strings(words: Iterable[str]) -> list[str]:
    """Return the strings that no longer string in the list ends with.

    Keep the input order and every equal copy. Raise ValueError for bad input.
    """
    # The ending of a string is the beginning of the reversed string.
    backwards = [word[::-1] for word in _checked_list(words)]
    return [word[::-1] for word in remove_prefix_strings(backwards)]


class _Node:
    """One node of a trie. The path from the root to it spells a prefix."""

    __slots__ = ("children", "is_word")

    def __init__(self) -> None:
        self.children: dict[str, _Node] = {}
        self.is_word = False


class SurvivorStream:
    """Receives strings one at a time and knows which ones currently remain.

    A string remains while no longer string that starts with it has arrived.
    """

    def __init__(self) -> None:
        """Start with no strings."""
        self._root = _Node()
        self._arrivals: list[tuple[str, _Node]] = []

    def add(self, word: str) -> Optional[str]:
        """Store word. Return the string that it pushed out of the answer, or None.

        Raise ValueError when word is not a string.
        """
        if not isinstance(word, str):
            raise ValueError("word must be a string")
        node = self._root
        pushed_out: Optional[str] = None
        for position, character in enumerate(word):
            child = node.children.get(character)
            if child is None:
                # A stored word with no children is a survivor until now.
                if node.is_word and not node.children:
                    pushed_out = word[:position]
                child = _Node()
                node.children[character] = child
            node = child
        node.is_word = True
        self._arrivals.append((word, node))
        return pushed_out

    def survivors(self) -> list[str]:
        """Return the remaining strings in arrival order, with every equal copy."""
        return [word for word, node in self._arrivals if not node.children]
