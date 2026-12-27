"""w019: Remove matching subtrees from an n-ary tree, then render what is left.

A node is a plain dictionary: {"value": <str>, "children": [<node>, ...]}.
"""
from __future__ import annotations

import html
import json
import re
import sys
from typing import Any, Iterator, Optional

Node = dict[str, Any]

INDENT = "  "  # one level of indentation in the text output

_JSON_SPACE = re.compile(r"[ \t\n\r]*")
_CLOSER = {dict: "}", list: "]"}


# ---------------------------------------------------------------- input checks

def _read_node(node: Any) -> tuple[str, list[Any]]:
    """Return (value, children) of one node, or raise ValueError when it is malformed."""
    if not isinstance(node, dict):
        raise ValueError(f"a node must be an object, got {type(node).__name__}")
    value = node.get("value")
    children = node.get("children", [])
    if not isinstance(value, str):
        raise ValueError("every node needs a string 'value'")
    if not isinstance(children, list):
        raise ValueError("'children' must be a list")
    return value, children


# ---------------------------------------------------------------- part 1: filter

def prune_tree(tree: Optional[Node], query: str) -> Optional[Node]:
    """Return a new tree without any node whose value contains query, or its descendants.

    Return None when nothing is left. None and {} both mean an empty input tree.
    Matching is case-sensitive. Children keep their order. The input is not changed.
    Raise ValueError for a query that is not a string and for a malformed node.
    """
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    if tree is None or tree == {}:
        return None
    value, _ = _read_node(tree)
    if query in value:
        return None

    result: Node = {"value": value, "children": []}
    # Each entry pairs an original node that survives with its copy.
    pending = [(tree, result)]
    while pending:
        original, copy = pending.pop()
        for child in _read_node(original)[1]:
            child_value, _ = _read_node(child)
            if query in child_value:
                continue  # Nothing below this child is ever visited.
            child_copy: Node = {"value": child_value, "children": []}
            # Appending here fixes the sibling order, whatever is popped next.
            copy["children"].append(child_copy)
            pending.append((child, child_copy))
    return result


# ---------------------------------------------------------------- part 2: render

def tree_rows(tree: Optional[Node]) -> Iterator[tuple[int, str]]:
    """Yield (depth, value) for every node, each parent before its children, in order.

    The root has depth 0. An empty tree (None or {}) yields nothing.
    Raise ValueError for a malformed node.
    """
    if tree is None or tree == {}:
        return
    stack = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        value, children = _read_node(node)
        yield depth, value
        # The last item pushed is popped first, so push the first child last.
        for child in reversed(children):
            stack.append((child, depth + 1))


def text_lines(tree: Optional[Node]) -> Iterator[str]:
    """Yield one line per node: INDENT repeated depth times, then the value.

    The lines have no line break. Raise ValueError when a value contains "\\n" or "\\r".
    """
    for depth, value in tree_rows(tree):
        if "\n" in value or "\r" in value:
            raise ValueError("a value with a line break cannot be shown on one line")
        yield INDENT * depth + value


def render_text(tree: Optional[Node]) -> str:
    """Return the lines of the tree joined by "\\n", with no line break at the end."""
    return "\n".join(text_lines(tree))


def render_html(tree: Optional[Node]) -> str:
    """Return the tree as one line of HTML that shows every value literally.

    The wrapper is <div role="tree">...</div>. Each node adds this element inside it:
    <div role="treeitem" aria-level="L" style="padding-left:Pch">VALUE</div>
    L is depth + 1, P is 2 * depth, and VALUE is escaped with html.escape.
    An empty tree gives the empty wrapper.
    """
    items = [
        f'<div role="treeitem" aria-level="{depth + 1}" '
        f'style="padding-left:{2 * depth}ch">{html.escape(value)}</div>'
        for depth, value in tree_rows(tree)
    ]
    return '<div role="tree">' + "".join(items) + "</div>"


# ---------------------------------------------------------------- JSON input

def parse_json(text: str) -> Any:
    """Return the same value as json.loads(text), for any nesting depth.

    Raise ValueError when the text is not one valid JSON document.
    """
    scalars = json.JSONDecoder()  # used only for strings, numbers and literals

    def skip(index: int) -> int:
        return _JSON_SPACE.match(text, index).end()  # type: ignore[union-attr]

    def read_key(index: int) -> tuple[str, int]:
        if text[index:index + 1] != '"':
            raise ValueError(f"expected a key in quotes at position {index}")
        key, index = scalars.raw_decode(text, index)
        index = skip(index)
        if text[index:index + 1] != ":":
            raise ValueError(f"expected ':' at position {index}")
        return key, skip(index + 1)

    holder: list[Any] = []       # receives the finished document
    open_containers: list[Any] = []
    open_keys: list[Any] = []    # the key being filled in each open container

    index = skip(0)
    while True:
        # Step 1: read one value and attach it to the innermost open container.
        opener = text[index:index + 1]
        value: Any
        if opener == "{" or opener == "[":
            value = {} if opener == "{" else []
            index = skip(index + 1)
        else:
            value, index = scalars.raw_decode(text, index)
            index = skip(index)
        parent = open_containers[-1] if open_containers else holder
        if isinstance(parent, dict):
            parent[open_keys[-1]] = value
        else:
            parent.append(value)

        # Step 2: a new container that is not closed at once becomes the innermost one.
        if opener == "{" or opener == "[":
            if text[index:index + 1] == _CLOSER[type(value)]:
                index = skip(index + 1)
            else:
                key = None
                if opener == "{":
                    key, index = read_key(index)
                open_containers.append(value)
                open_keys.append(key)
                continue

        # Step 3: close finished containers until a comma announces another value.
        while open_containers:
            mark = text[index:index + 1]
            if mark == ",":
                index = skip(index + 1)
                if isinstance(open_containers[-1], dict):
                    open_keys[-1], index = read_key(index)
                break
            if mark != _CLOSER[type(open_containers[-1])]:
                raise ValueError(f"expected ',' or a closing bracket at position {index}")
            open_containers.pop()
            open_keys.pop()
            index = skip(index + 1)
        else:
            if index != len(text):
                raise ValueError(f"extra data at position {index}")
            return holder[0]


def parse_request(text: str) -> tuple[Optional[Node], str]:
    """Return (tree, query) from a JSON object with the keys "query" and "tree".

    A missing or null tree is returned as None. Raise ValueError when the text is not
    a JSON object or when the query is missing or is not a string.
    """
    request = parse_json(text)
    if not isinstance(request, dict):
        raise ValueError("the input must be a JSON object")
    query = request.get("query")
    if not isinstance(query, str):
        raise ValueError("the input needs a string 'query'")
    return request.get("tree"), query


def solve(text: str) -> str:
    """Return the text output for one JSON input, or "" when nothing is left."""
    tree, query = parse_request(text)
    return render_text(prune_tree(tree, query))


def main() -> None:
    """Read one JSON input from standard input and print the remaining tree."""
    tree, query = parse_request(sys.stdin.read())
    for number, line in enumerate(text_lines(prune_tree(tree, query))):
        # Writing line by line avoids holding the whole output in memory.
        sys.stdout.write(line if number == 0 else "\n" + line)


if __name__ == "__main__":
    main()
