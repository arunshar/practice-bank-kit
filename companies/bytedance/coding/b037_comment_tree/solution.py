"""b037: nest a flat list of comments. Standard library only.

A comment is a dict with an integer `id`, a `parent_id` (an integer or None) and a
string `text`. Other fields are allowed and are kept. No function here recurses over
the tree, so a very deep reply chain is safe. No function changes its input.
"""
from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any, NamedTuple

Comment = dict[str, Any]


class PartialForest(NamedTuple):
    """The comments that could be placed, and copies of the records that could not."""

    roots: list[Comment]
    unplaced: list[Comment]


def _is_id(value: object) -> bool:
    """True for a real integer. True == 1 in Python, so a bool would clash with id 1."""
    return isinstance(value, int) and not isinstance(value, bool)


def _checked_copy(record: Comment) -> Comment:
    """Return a shallow copy of one record, or raise ValueError when its shape is wrong."""
    if not isinstance(record, dict):
        raise ValueError(f"a record must be a dict: {record!r}")
    for field in ("id", "parent_id", "text"):
        if field not in record:
            raise ValueError(f"a record has no {field!r} field: {record!r}")
    if not _is_id(record["id"]):
        raise ValueError(f"id must be an integer: {record['id']!r}")
    if record["parent_id"] is not None and not _is_id(record["parent_id"]):
        raise ValueError(f"parent_id must be an integer or None: {record['parent_id']!r}")
    if not isinstance(record["text"], str):
        raise ValueError(f"text must be a string: {record['text']!r}")
    if "children" in record:
        # The copy is shallow, so appending would change the caller's own list.
        raise ValueError(f"a flat record must not have children: id {record['id']}")
    return dict(record)


def _attach(nodes: dict[int, Comment]) -> tuple[list[Comment], list[int]]:
    """Link every node to its parent. Return the roots and the ids with a missing parent.

    A dict keeps insertion order, so the loop visits the nodes in input order. That
    puts the roots, and the replies under each parent, in input order too.
    """
    roots: list[Comment] = []
    orphans: list[int] = []
    for node in nodes.values():
        parent_id = node["parent_id"]
        if parent_id is None:  # Not `if not parent_id`, because 0 is a legal id.
            roots.append(node)
        elif parent_id in nodes:
            nodes[parent_id].setdefault("children", []).append(node)
        else:
            orphans.append(node["id"])
    return roots, orphans


def _reachable_ids(roots: list[Comment]) -> set[int]:
    """Return the ids of all nodes that a walk down from the roots meets."""
    reached: set[int] = set()
    stack = list(roots)
    while stack:
        node = stack.pop()
        reached.add(node["id"])
        stack.extend(node.get("children", ()))
    return reached


def build_comment_tree(comments: Iterable[Comment], *, leaf_children: bool = False) -> list[Comment]:
    """Return the root comments with their replies nested under `children`.

    A comment without replies has no `children` key, unless `leaf_children` is True.
    In that case it gets an empty list. Raises ValueError for a malformed record, a
    repeated id, a missing parent, a self-link or a cycle.
    """
    # Pass 1: copy every record into a map, so a parent can come after its replies.
    nodes: dict[int, Comment] = {}
    for record in comments:
        node = _checked_copy(record)
        if node["id"] in nodes:
            raise ValueError(f"id {node['id']} appears more than once")
        nodes[node["id"]] = node

    # Pass 2: attach every node to its parent or to the root list.
    roots, orphans = _attach(nodes)
    if orphans:
        raise ValueError(f"comment {orphans[0]} has a parent that is not in the list")

    # Every parent exists now, so a node that no root reaches is on or below a cycle.
    if len(_reachable_ids(roots)) != len(nodes):
        raise ValueError("some comments form a cycle")

    if leaf_children:
        for node in nodes.values():
            node.setdefault("children", [])
    return roots


def build_partial_forest(comments: Iterable[Comment]) -> PartialForest:
    """Place every comment that connects to a root, and return the others separately.

    The first record with a given id wins. A later repeat, an orphan, a comment on a
    cycle, and every comment below one of those last two are returned in `unplaced`,
    in input order. A malformed record still raises ValueError.
    """
    nodes: dict[int, Comment] = {}
    records: list[tuple[Comment, bool]] = []  # (untouched copy, is it the first with its id)
    for record in comments:
        node = _checked_copy(record)
        is_first = node["id"] not in nodes
        if is_first:
            nodes[node["id"]] = node
        records.append((dict(node), is_first))

    roots, _ = _attach(nodes)
    reached = _reachable_ids(roots)
    unplaced = [copy for copy, is_first in records if not is_first or copy["id"] not in reached]
    return PartialForest(roots, unplaced)


def flatten_comment_tree(roots: list[Comment]) -> list[tuple[int, Comment]]:
    """Return (depth, comment without `children`) pairs in the order a page shows them.

    Each comment comes right before its replies. Roots have depth 0.
    """
    rows: list[tuple[int, Comment]] = []
    stack = [(0, root) for root in reversed(roots)]
    while stack:
        depth, node = stack.pop()
        rows.append((depth, {key: value for key, value in node.items() if key != "children"}))
        # Push in reverse, so that the first reply is popped first.
        stack.extend((depth + 1, child) for child in reversed(node.get("children", ())))
    return rows


def tree_to_json(roots: list[Comment]) -> str:
    """Return the same text as json.dumps(roots) for a built forest, without recursion.

    The builders add `children` last, so this function also writes it last.
    """
    pieces: list[str] = []
    stack: list[str | Comment] = []  # A string is ready text. A dict is still to be written.

    def push_list(nodes: list[Comment]) -> None:
        stack.append("]")
        for index in range(len(nodes) - 1, -1, -1):
            stack.append(nodes[index])
            if index > 0:
                stack.append(", ")
        stack.append("[")

    push_list(roots)
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            pieces.append(item)
            continue
        fields = {key: value for key, value in item.items() if key != "children"}
        pieces.append(json.dumps(fields)[:-1])  # Drop the closing brace for now.
        stack.append("}")
        if "children" in item:
            push_list(item["children"])
            stack.append(', "children": ')
    return "".join(pieces)
