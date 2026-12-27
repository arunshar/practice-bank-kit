"""URL request handler router backed by a segment trie.

Each trie node keeps a dict of literal children, one optional placeholder
child and one optional catch-all tail. Lookup is an iterative depth-first
search with an explicit stack, so long URLs never hit the recursion limit.
Literal segments take precedence over placeholders, and a catch-all tail has
the lowest precedence at its node. Captured values are read from the winning
pattern after the search finishes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Params = Dict[str, str]


def split_path(path: str) -> List[str]:
    """Split a pattern or URL into its non-empty segments.

    The query string and fragment are dropped, repeated slashes collapse and
    a trailing slash is ignored, so "/" and "" both map to the root route.
    """
    for sep in ("?", "#"):
        cut = path.find(sep)
        if cut != -1:
            path = path[:cut]
    return [seg for seg in path.split("/") if seg]


def _is_placeholder(seg: str) -> bool:
    return len(seg) >= 2 and seg[0] == "{" and seg[-1] == "}" and not seg.startswith("{*")


def _is_catch_all(seg: str) -> bool:
    return len(seg) >= 3 and seg.startswith("{*") and seg[-1] == "}"


def _canonical(pattern: str) -> str:
    return "/" + "/".join(split_path(pattern))


@dataclass
class _Node:
    literal: Dict[str, "_Node"] = field(default_factory=dict)
    param: Optional["_Node"] = None
    catch_all_name: Optional[str] = None
    catch_all_pattern: Optional[str] = None
    pattern: Optional[str] = None


class Router:
    """Register handler patterns and resolve concrete URLs to them."""

    def __init__(self) -> None:
        self._root = _Node()

    def process_handler(self, handler: str) -> None:
        """Register a pattern such as "/users/{userId}/photo/{photoId}".

        Re-registering an identical pattern is a no-op. A pattern with the
        same shape but different placeholder names raises ValueError, as do
        repeated placeholder names and a catch-all that is not the last
        segment. Validation runs before any node is created.
        """
        segs = split_path(handler)
        names = set()
        for i, seg in enumerate(segs):
            if _is_catch_all(seg) or _is_placeholder(seg):
                if _is_catch_all(seg) and i != len(segs) - 1:
                    raise ValueError("a catch-all segment must be the last segment")
                name = seg[2:-1] if _is_catch_all(seg) else seg[1:-1]
                if name in names:
                    raise ValueError(f"placeholder name {name!r} repeats in {handler!r}")
                names.add(name)
        canon = "/" + "/".join(segs)

        node: Optional[_Node] = self._root
        for seg in segs:
            if node is None:
                break
            if _is_catch_all(seg):
                if node.catch_all_pattern is not None and _canonical(node.catch_all_pattern) != canon:
                    raise ValueError(f"{handler!r} conflicts with {node.catch_all_pattern!r}")
                node = None
            elif _is_placeholder(seg):
                node = node.param
            else:
                node = node.literal.get(seg)
        if node is not None and node.pattern is not None and _canonical(node.pattern) != canon:
            raise ValueError(f"{handler!r} conflicts with {node.pattern!r}")

        node = self._root
        for seg in segs:
            if _is_catch_all(seg):
                if node.catch_all_pattern is None:
                    node.catch_all_name = seg[2:-1]
                    node.catch_all_pattern = handler
                return
            if _is_placeholder(seg):
                if node.param is None:
                    node.param = _Node()
                node = node.param
            else:
                node = node.literal.setdefault(seg, _Node())
        if node.pattern is None:
            node.pattern = handler

    add = process_handler

    def _search(self, segs: List[str], collect: Optional[List[str]]) -> Optional[str]:
        """Depth-first search in precedence order.

        With collect=None the first match is returned. Otherwise every match
        is appended to collect in precedence order and None is returned.
        Each stack entry is (node, segment index, is_tail).
        """
        n = len(segs)
        stack: List[Tuple[_Node, int, bool]] = [(self._root, 0, False)]
        while stack:
            node, i, is_tail = stack.pop()
            if is_tail:
                if collect is None:
                    return node.catch_all_pattern
                collect.append(node.catch_all_pattern)
                continue
            if node.catch_all_pattern is not None:
                stack.append((node, i, True))
            if i == n:
                if node.pattern is not None:
                    if collect is None:
                        return node.pattern
                    collect.append(node.pattern)
                continue
            child = node.literal.get(segs[i])
            if child is not None:
                stack.append((child, i + 1, False))
            if node.param is not None:
                stack.append((node.param, i + 1, False))
        return None

    def match(self, url: str) -> Optional[Tuple[str, Params]]:
        """Return (pattern, captured params) for the best match, or None."""
        segs = split_path(url)
        found = self._search(segs, None)
        if found is None:
            return None
        params: Params = {}
        for i, pseg in enumerate(split_path(found)):
            if _is_catch_all(pseg):
                params[pseg[2:-1]] = "/".join(segs[i:])
            elif _is_placeholder(pseg):
                params[pseg[1:-1]] = segs[i]
        return found, params

    def get_handler(self, url: str) -> Optional[str]:
        """Return the registered pattern that matches url, or None."""
        result = self.match(url)
        return None if result is None else result[0]

    get = get_handler

    def all_matches(self, url: str) -> List[str]:
        """Return every matching pattern, best first."""
        out: List[str] = []
        self._search(split_path(url), out)
        return out

    def get_most_specific(self, url: str) -> Optional[str]:
        """Return the match with the most literal segments.

        Ties go to the earlier pattern in precedence order.
        """
        matches = self.all_matches(url)
        if not matches:
            return None

        def literal_count(pattern: str) -> int:
            return sum(1 for seg in split_path(pattern) if not _is_placeholder(seg))

        return max(matches, key=literal_count)


class ScanRouter:
    """Linear-scan baseline that checks every pattern on each lookup."""

    def __init__(self) -> None:
        self._patterns: List[str] = []

    def process_handler(self, handler: str) -> None:
        if handler not in self._patterns:
            self._patterns.append(handler)

    def get_handler(self, url: str) -> Optional[str]:
        segs = split_path(url)
        best: Optional[Tuple[Tuple[int, ...], str]] = None
        for pattern in self._patterns:
            psegs = split_path(pattern)
            if len(psegs) != len(segs):
                continue
            if all(_is_placeholder(p) or p == s for p, s in zip(psegs, segs)):
                key = tuple(1 if _is_placeholder(p) else 0 for p in psegs)
                if best is None or key < best[0]:
                    best = (key, pattern)
        return None if best is None else best[1]
