"""b041: rewrite snake_case names inside backticks as camelCase.

Base problem:
    rename_in_docstring(docstring)   snake_case to camelCase, O(n) time

Variants (our own, the source lists none):
    restore_in_docstring(docstring)  camelCase back to snake_case
    find_collisions(docstring)       different names that end up equal
    rename_stream(chunks)            the text arrives in pieces

A span is the text between a pair of backticks. Backticks pair up from left to
right. A last backtick with no partner opens no span.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator

BACKTICK = "`"
SPACE = " "


def to_camel(name: str) -> str:
    """Convert one name. Constants and mixed-case names come back unchanged."""
    # str.islower is True when the name has a cased letter and none of its
    # cased letters is a capital. Digits and underscores do not matter to it.
    if not name.islower():
        return name

    # Underscores at the two ends carry meaning, as in _private and __init__.
    core = name.strip("_")
    start = name.index(core)
    lead, trail = name[:start], name[start + len(core):]

    # Two underscores in a row create an empty word, which adds nothing.
    first, *rest = core.split("_")
    return lead + first + "".join(w[:1].upper() + w[1:] for w in rest) + trail


def to_snake(name: str) -> str:
    """Undo to_camel for one name. Every capital letter starts a new word."""
    core = name.lstrip("_")
    if not core[:1].islower():
        return name  # a constant, a PascalCase name, or no name at all
    return "".join("_" + ch.lower() if ch.isupper() else ch for ch in name)


def _convert_span(span: str, convert: Callable[[str], str]) -> str:
    """Convert every name of one span and keep every space."""
    # split(" ") keeps an empty string for each extra space. Plain split()
    # would drop them, and join could not put them back.
    return SPACE.join(convert(name) for name in span.split(SPACE))


def _convert_docstring(docstring: str, convert: Callable[[str], str]) -> str:
    parts = docstring.split(BACKTICK)
    # Part i has exactly i backticks before it, so odd parts follow an opening
    # backtick. The last part has no backtick after it, so it is never a span.
    for i in range(1, len(parts) - 1, 2):
        parts[i] = _convert_span(parts[i], convert)
    return BACKTICK.join(parts)


def rename_in_docstring(docstring: str) -> str:
    """Return the docstring with lowercase names in spans as camelCase."""
    return _convert_docstring(docstring, to_camel)


def restore_in_docstring(docstring: str) -> str:
    """Variant 1: return the docstring with camelCase names as snake_case."""
    return _convert_docstring(docstring, to_snake)


def find_collisions(docstring: str) -> dict[str, list[str]]:
    """Variant 2: map each clashing new name to its old names, sorted."""
    old_names: dict[str, set[str]] = {}
    parts = docstring.split(BACKTICK)
    for i in range(1, len(parts) - 1, 2):
        for name in parts[i].split(SPACE):
            if name:
                old_names.setdefault(to_camel(name), set()).add(name)
    return {new: sorted(old) for new, old in old_names.items() if len(old) > 1}


def rename_stream(chunks: Iterable[str]) -> Iterator[str]:
    """Variant 3: yield the renamed text while the input arrives in pieces.

    Text outside spans is released at once. An open span is held until its
    closing backtick arrives, because without one it must stay unchanged.
    """
    inside = False
    held: list[str] = []  # the text since the opening backtick
    for chunk in chunks:
        for i, piece in enumerate(chunk.split(BACKTICK)):
            if i > 0:  # a backtick stands just before this piece
                if inside:
                    span = _convert_span("".join(held), to_camel)
                    yield BACKTICK + span + BACKTICK
                    held = []
                inside = not inside
            if not piece:
                continue  # storing empty pieces would let the held list grow
            if inside:
                held.append(piece)
            else:
                yield piece
    if inside:
        yield BACKTICK + "".join(held)
