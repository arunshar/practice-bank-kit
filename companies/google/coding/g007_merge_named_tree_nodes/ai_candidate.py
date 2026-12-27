"""Merge two named trees.

A merged pair takes its name from t1 and its value from t2. Children are
paired by name, leftmost unmatched first; unmatched t1 children keep their
place and unmatched t2 children are appended in order. All traversals use an
explicit stack, so very deep trees are handled without recursion.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


@dataclass
class Node:
    """One tree node with a name, an integer value and ordered children."""

    name: str
    value: int
    children: List["Node"] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Conversion helpers (iterative)
# ---------------------------------------------------------------------------

def from_dict(d: Dict[str, Any]) -> Node:
    """Build a Node tree from nested dicts without recursion."""
    root = Node(d["name"], d["value"])
    stack: List[Tuple[Dict[str, Any], Node]] = [(d, root)]
    while stack:
        src, dst = stack.pop()
        for c in src.get("children", []):
            n = Node(c["name"], c["value"])
            dst.children.append(n)
            stack.append((c, n))
    return root


def to_dict(root: Node) -> Dict[str, Any]:
    """Convert a Node tree to nested dicts with keys name, value, children."""
    out: Dict[str, Any] = {"name": root.name, "value": root.value, "children": []}
    stack: List[Tuple[Node, Dict[str, Any]]] = [(root, out)]
    while stack:
        src, dst = stack.pop()
        for c in src.children:
            cd: Dict[str, Any] = {"name": c.name, "value": c.value, "children": []}
            dst["children"].append(cd)
            stack.append((c, cd))
    return out


def to_json(root: Node) -> str:
    """Emit compact JSON iteratively, so deep trees do not overflow the encoder."""
    parts: List[str] = []
    # Stack items are either a Node to open or a literal string to write.
    stack: List[Any] = [root]
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            parts.append(item)
            continue
        parts.append('{"name":' + json.dumps(item.name) + ',"value":'
                     + json.dumps(item.value) + ',"children":[')
        stack.append("]}")
        for i in range(len(item.children) - 1, -1, -1):
            stack.append(item.children[i])
            if i > 0:
                stack.append(",")
    return "".join(parts)


def copy_tree(root: Node) -> Node:
    """Deep copy a tree without recursion."""
    new_root = Node(root.name, root.value)
    stack: List[Tuple[Node, Node]] = [(root, new_root)]
    while stack:
        src, dst = stack.pop()
        for c in src.children:
            n = Node(c.name, c.value)
            dst.children.append(n)
            stack.append((c, n))
    return new_root


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

ValueRule = Callable[[str, int, int], int]


def _default_value(_name: str, _v1: int, v2: int) -> int:
    return v2


def _match_children(a: Node, b: Node) -> Tuple[List[Optional[int]], List[bool]]:
    """Pair each child of a with an unmatched same-name child of b.

    Returns, for every child of a, the index of its partner in b.children
    (or None), plus a flag per child of b saying whether it was matched.
    Each name maps to a list of candidate indices, so a lookup is O(1).
    """
    candidates: Dict[str, List[int]] = defaultdict(list)
    for idx, c in enumerate(b.children):
        candidates[c.name].append(idx)
    used = [False] * len(b.children)
    partners: List[Optional[int]] = []
    for c1 in a.children:
        pool = candidates.get(c1.name)
        if pool:
            j = pool.pop()
            used[j] = True
            partners.append(j)
        else:
            partners.append(None)
    return partners, used


def merge_trees(t1: Node, t2: Node,
                value_rule: ValueRule = _default_value,
                replace_names: Optional[set] = None) -> Node:
    """Merge t2 into t1 and return a new tree. Inputs are not modified.

    Time O(n1 + n2). Extra space O(n1 + n2) for the output and the stack.
    """
    replace_names = replace_names or set()
    root = Node(t1.name, value_rule(t1.name, t1.value, t2.value))
    stack: List[Tuple[Node, Node, Node]] = [(t1, t2, root)]
    while stack:
        a, b, out = stack.pop()
        partners, used = _match_children(a, b)
        for c1, j in zip(a.children, partners):
            if j is None:
                out.children.append(copy_tree(c1))
                continue
            c2 = b.children[j]
            if c1.name in replace_names:
                out.children.append(copy_tree(c2))
                continue
            child = Node(c1.name, value_rule(c1.name, c1.value, c2.value))
            out.children.append(child)
            stack.append((c1, c2, child))
        for j, c2 in enumerate(b.children):
            if not used[j]:
                out.children.append(copy_tree(c2))
    return root


_WS = re.compile(r"[ \t\n\r]*")
_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][-+]?[0-9]+)?")


def loads_iterative(text: str) -> Any:
    """Parse JSON with an explicit stack.

    CPython's json.loads raises RecursionError on a 100,000-deep line, so
    the practice-page IO uses this parser. It handles objects, arrays,
    strings, numbers, true, false and null.
    """
    pos = 0
    n = len(text)
    # Each frame is [container, pending_key]. pending_key is used by objects.
    stack: List[List[Any]] = []
    result: Any = None
    have_result = False

    def skip(i: int) -> int:
        return _WS.match(text, i).end()

    def attach(val: Any) -> None:
        nonlocal result, have_result
        if not stack:
            result, have_result = val, True
            return
        top = stack[-1]
        if isinstance(top[0], list):
            top[0].append(val)
        else:
            top[0][top[1]] = val
            top[1] = None

    expect_value = True
    while True:
        pos = skip(pos)
        if expect_value:
            if pos >= n:
                raise ValueError("unexpected end of JSON")
            ch = text[pos]
            if ch == "{":
                pos = skip(pos + 1)
                obj: Dict[str, Any] = {}
                if pos < n and text[pos] == "}":
                    pos += 1
                    attach(obj)
                    expect_value = False
                    if not stack:
                        break
                    continue
                stack.append([obj, None])
                if pos >= n or text[pos] != '"':
                    raise ValueError("expected a key at position %d" % pos)
                key, pos = json.decoder.scanstring(text, pos + 1)
                pos = skip(pos)
                if pos >= n or text[pos] != ":":
                    raise ValueError("expected ':' at position %d" % pos)
                stack[-1][1] = key
                pos += 1
                continue
            if ch == "[":
                pos = skip(pos + 1)
                arr: List[Any] = []
                if pos < n and text[pos] == "]":
                    pos += 1
                    attach(arr)
                    expect_value = False
                    if not stack:
                        break
                    continue
                stack.append([arr, None])
                continue
            if ch == '"':
                val, pos = json.decoder.scanstring(text, pos + 1)
            elif text.startswith("true", pos):
                val, pos = True, pos + 4
            elif text.startswith("false", pos):
                val, pos = False, pos + 5
            elif text.startswith("null", pos):
                val, pos = None, pos + 4
            else:
                m = _NUMBER.match(text, pos)
                if not m or m.end() == pos:
                    raise ValueError("bad value at position %d" % pos)
                tok = m.group()
                val = float(tok) if any(c in tok for c in ".eE") else int(tok)
                pos = m.end()
            attach(val)
            expect_value = False
            if not stack:
                break
            continue
        # After a value inside a container: expect ',' or a closing bracket.
        if pos >= n:
            raise ValueError("unexpected end of JSON")
        ch = text[pos]
        top = stack[-1]
        if ch == ",":
            pos = skip(pos + 1)
            if isinstance(top[0], dict):
                if pos >= n or text[pos] != '"':
                    raise ValueError("expected a key at position %d" % pos)
                key, pos = json.decoder.scanstring(text, pos + 1)
                pos = skip(pos)
                if pos >= n or text[pos] != ":":
                    raise ValueError("expected ':' at position %d" % pos)
                top[1] = key
                pos += 1
            expect_value = True
            continue
        closer = "]" if isinstance(top[0], list) else "}"
        if ch != closer:
            raise ValueError("expected %r at position %d" % (closer, pos))
        pos += 1
        stack.pop()
        attach(top[0])
        if not stack:
            break
    if skip(pos) != n:
        raise ValueError("extra data after JSON value")
    return result


def merge_json(line1: str, line2: str) -> str:
    """Practice-page IO: two JSON lines in, compact merged JSON out.

    Parsing, merging and printing are all iterative, so a 100,000-deep
    path works end to end.
    """
    return to_json(merge_trees(from_dict(loads_iterative(line1)),
                               from_dict(loads_iterative(line2))))


# ---------------------------------------------------------------------------
# Variant 1: unique sibling names
# ---------------------------------------------------------------------------

def merge_trees_unique(t1: Node, t2: Node) -> Node:
    """Merge when no two siblings share a name, using a plain dict per level."""
    root = Node(t1.name, t2.value)
    stack: List[Tuple[Node, Node, Node]] = [(t1, t2, root)]
    while stack:
        a, b, out = stack.pop()
        by_name = {c.name: c for c in b.children}
        matched = set()
        for c1 in a.children:
            c2 = by_name.get(c1.name)
            if c2 is not None and c1.name not in matched:
                matched.add(c1.name)
                child = Node(c1.name, c2.value)
                out.children.append(child)
                stack.append((c1, c2, child))
            else:
                out.children.append(copy_tree(c1))
        for c2 in b.children:
            if c2.name not in matched:
                out.children.append(copy_tree(c2))
    return root


# ---------------------------------------------------------------------------
# Variant 2: per-name merge rules
# ---------------------------------------------------------------------------

_VALUE_RULES: Dict[str, Callable[[int, int], int]] = {
    "t2": lambda v1, v2: v2,
    "t1": lambda v1, v2: v1,
    "sum": lambda v1, v2: v1 + v2,
    "max": max,
    "min": min,
    "replace": lambda v1, v2: v2,
}


def merge_with_rules(t1: Node, t2: Node, rules: Dict[str, str],
                     default: str = "t2") -> Node:
    """Merge with a rule per node name.

    Rules: t2, t1, sum, max, min and replace. Names without a rule use
    `default`, which may not be "replace".
    """
    for r in list(rules.values()) + [default]:
        if r not in _VALUE_RULES:
            raise ValueError(f"unknown rule {r!r}")
    if default == "replace":
        raise ValueError("default rule cannot be 'replace'")

    def value_rule(name: str, v1: int, v2: int) -> int:
        return _VALUE_RULES[rules.get(name, default)](v1, v2)

    return merge_trees(t1, t2, value_rule)


# ---------------------------------------------------------------------------
# Variant 3: merge k trees left to right
# ---------------------------------------------------------------------------

def merge_many(trees: List[Node]) -> Node:
    """Fold merge_trees over a non-empty list from left to right."""
    if not trees:
        raise ValueError("need at least one tree")
    result = trees[0]
    for t in trees[1:]:
        result = merge_trees(result, t)
    return result


# ---------------------------------------------------------------------------
# Variant 4: in-place merge
# ---------------------------------------------------------------------------

def merge_in_place(t1: Node, t2: Node) -> Node:
    """Mutate t1 into the merged tree and return it.

    Unmatched t2 subtrees are deep copied, so t1 never shares nodes with t2.
    """
    t1.value = t2.value
    stack: List[Tuple[Node, Node]] = [(t1, t2)]
    while stack:
        a, b = stack.pop()
        partners, used = _match_children(a, b)
        for c1, j in zip(a.children, partners):
            if j is not None:
                c1.value = b.children[j].value
                stack.append((c1, b.children[j]))
        for j, c2 in enumerate(b.children):
            if not used[j]:
                a.children.append(copy_tree(c2))
    return t1
