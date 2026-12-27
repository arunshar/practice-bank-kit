"""a049: Print comments as a nested thread, in two representations."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Union

CommentId = Union[int, str]
SiblingKey = Callable[[Mapping[str, Any]], Any]


@dataclass(eq=False)
class NestedComment:
    """One comment with its direct replies, in display order."""

    comment_id: CommentId
    text: str
    # The replies stay out of repr, because a long chain would recurse too deeply.
    replies: list["NestedComment"] = field(default_factory=list, repr=False)


# ---------------------------------------------------------------- input checks

def _check_id(value: object, name: str) -> CommentId:
    # bool is a subclass of int and True == 1, so it would collide with id 1.
    if isinstance(value, bool) or not isinstance(value, (int, str)) or value == "":
        raise ValueError(f"{name} must be an integer or a non-empty string, got {value!r}")
    return value


def _check_comments(comments: Iterable[Mapping[str, Any]]) -> dict[CommentId, Mapping[str, Any]]:
    """Check every entry and index the entries by id, in input order."""
    by_id: dict[CommentId, Mapping[str, Any]] = {}
    for comment in comments:
        if not isinstance(comment, Mapping):
            raise ValueError(f"a comment must be a map, got {comment!r}")
        comment_id = _check_id(comment.get("id"), "id")
        if comment.get("parentCommentId") is not None:
            _check_id(comment["parentCommentId"], "parentCommentId")
        if not isinstance(comment.get("text"), str):
            raise ValueError(f"comment {comment_id!r} has no string text")
        if comment_id in by_id:
            raise ValueError(f"duplicate id {comment_id!r}")
        by_id[comment_id] = comment
    return by_id


def _check_policy(orphans: str) -> None:
    if orphans not in ("root", "skip", "error"):
        raise ValueError(f"orphans must be 'root', 'skip' or 'error', got {orphans!r}")


def _check_indent(indent: str) -> None:
    if not isinstance(indent, str):
        raise ValueError(f"indent must be a string, got {indent!r}")


def _line(depth: int, text: str, indent: str) -> str:
    pad = indent * depth
    return pad + text.replace("\n", "\n" + pad)


# ---------------------------------------------------------------- index over the flat array

def _ordered(
    comments: Iterable[Mapping[str, Any]], orphans: str, sibling_key: SiblingKey | None
) -> list[tuple[int, Mapping[str, Any]]]:
    """Return (depth, comment) in print order. All errors are raised here."""
    _check_policy(orphans)
    by_id = _check_comments(comments)

    top: list[Mapping[str, Any]] = []                       # roots and orphans together
    orphan_ids: set[CommentId] = set()
    children: dict[CommentId, list[Mapping[str, Any]]] = {}
    for comment_id, comment in by_id.items():
        parent_id = comment.get("parentCommentId")
        if parent_id is None:
            top.append(comment)
        elif parent_id in by_id:
            children.setdefault(parent_id, []).append(comment)
        elif orphans == "error":
            raise ValueError(f"comment {comment_id!r} has a missing parent {parent_id!r}")
        else:
            orphan_ids.add(comment_id)
            top.append(comment)

    if sibling_key is not None:                             # list.sort is stable
        top.sort(key=sibling_key)
        for group in children.values():
            group.sort(key=sibling_key)

    # Depth-first preorder with an explicit stack. Siblings go on in reverse,
    # so the first sibling comes off first. `shown` carries the skip policy down.
    result: list[tuple[int, Mapping[str, Any]]] = []
    visited = 0
    stack = [
        (0, comment, orphans == "root" or comment["id"] not in orphan_ids)
        for comment in reversed(top)
    ]
    while stack:
        depth, comment, shown = stack.pop()
        visited += 1
        if shown:
            result.append((depth, comment))
        for child in reversed(children.get(comment["id"], ())):
            stack.append((depth + 1, child, shown))

    # Each comment has one parent, so whatever was not reached hangs off a loop.
    if visited != len(by_id):
        raise ValueError("the replies form a loop")
    return result


def thread_lines(
    comments: Iterable[Mapping[str, Any]],
    indent: str = "  ",
    orphans: str = "root",
    sibling_key: SiblingKey | None = None,
) -> list[str]:
    """Return one indented string per shown comment, in print order.

    Raise ValueError for bad entries, duplicate ids, loops, an unknown policy
    or an indent that is not a string.
    """
    _check_indent(indent)
    return [_line(d, c["text"], indent) for d, c in _ordered(comments, orphans, sibling_key)]


def print_thread(
    comments: Iterable[Mapping[str, Any]],
    indent: str = "  ",
    orphans: str = "root",
    sibling_key: SiblingKey | None = None,
) -> None:
    """Print the strings that thread_lines returns, each followed by a line break.

    Print nothing when the input is invalid, and raise the same ValueError.
    """
    _check_indent(indent)
    # Lines are made one at a time, so only the current indented line is in memory.
    for depth, comment in _ordered(comments, orphans, sibling_key):
        print(_line(depth, comment["text"], indent))


# ---------------------------------------------------------------- explicit nested objects

def nested_comments(
    comments: Iterable[Mapping[str, Any]], orphans: str = "root"
) -> list[NestedComment]:
    """Return the top-level comments, each holding its replies in input order.

    Raise ValueError in the same cases as thread_order.
    """
    _check_policy(orphans)
    by_id = _check_comments(comments)
    # Make every node first, so a reply can come before its parent in the input.
    nodes = {cid: NestedComment(cid, comment["text"]) for cid, comment in by_id.items()}
    top: list[NestedComment] = []
    skipped: list[NestedComment] = []
    for cid, comment in by_id.items():
        parent_id = comment.get("parentCommentId")
        if parent_id is None:
            top.append(nodes[cid])
        elif parent_id in nodes:
            nodes[parent_id].replies.append(nodes[cid])
        elif orphans == "error":
            raise ValueError(f"comment {cid!r} has a missing parent {parent_id!r}")
        elif orphans == "root":
            top.append(nodes[cid])
        else:
            skipped.append(nodes[cid])

    stack = top + skipped
    visited = 0
    while stack:
        visited += 1
        stack.extend(stack.pop().replies)
    if visited != len(nodes):
        raise ValueError("the replies form a loop")
    return top


def nested_lines(roots: Sequence[NestedComment], indent: str = "  ") -> list[str]:
    """Return one indented string per comment, in print order.

    Raise ValueError if the same comment object is reached twice or indent is
    not a string.
    """
    _check_indent(indent)
    lines: list[str] = []
    seen: set[int] = set()          # object identities, for nodes that were linked by hand
    stack = [(0, node) for node in reversed(roots)]
    while stack:
        depth, node = stack.pop()
        if id(node) in seen:
            raise ValueError(f"comment {node.comment_id!r} is reached twice")
        seen.add(id(node))
        lines.append(_line(depth, node.text, indent))
        stack.extend((depth + 1, reply) for reply in reversed(node.replies))
    return lines


# ---------------------------------------------------------------- structure only, from the flat array

def thread_order(
    comments: Iterable[Mapping[str, Any]],
    orphans: str = "root",
    sibling_key: SiblingKey | None = None,
) -> list[tuple[int, CommentId]]:
    """Return a (depth, id) pair for each shown comment, in print order.

    Raise ValueError for bad entries, duplicate ids, loops or an unknown policy.
    """
    return [(depth, c["id"]) for depth, c in _ordered(comments, orphans, sibling_key)]
