"""g009: URL request handler router with placeholder segments.

The router stores handler patterns in a segment trie. Each trie node has a
map of literal children, at most one placeholder child, and at most one
catch-all child. Lookup is a depth-first search that tries the literal
child first, then the placeholder child, then the catch-all child. The
first full match the search reaches is the answer, which gives the rule
"a literal segment beats a placeholder at the leftmost point where they
differ".

Every trie node sits at exactly one depth, so the search visits each node
at most once. Lookup is therefore O(number of URL segments) in the common
case and never worse than O(size of the trie).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Params = Dict[str, str]


def split_path(path: str) -> List[str]:
    """Split a pattern or URL into segments.

    The function drops the query string and the fragment, collapses
    repeated slashes, and ignores a trailing slash. "/" and "" both give an
    empty list, which is the root route.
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


@dataclass
class _Node:
    literal: Dict[str, "_Node"] = field(default_factory=dict)
    param: Optional["_Node"] = None
    catch_all_name: Optional[str] = None
    catch_all_pattern: Optional[str] = None
    pattern: Optional[str] = None  # set when a handler ends at this node


class Router:
    """Register handler patterns and find the one that matches a URL."""

    def __init__(self) -> None:
        self._root = _Node()

    # ------------------------------------------------------------------ add
    def process_handler(self, handler: str) -> None:
        """Register a handler pattern such as "/users/{userId}/photo".

        Registering the same pattern twice is a no-op, and two spellings
        that normalize to the same segments ("/a/b" and "/a/b/") count as
        the same pattern. Registering a pattern with the same shape but
        different placeholder names, such as "/a/{x}" after "/a/{y}",
        raises ValueError because both would match the same URLs. Patterns
        of different shapes may use different names at a shared position,
        such as "/a/{x}/b" and "/a/{y}/c", because names are read from the
        winning pattern after the search. A pattern
        that repeats a placeholder name, such as "/{x}/{x}", raises
        ValueError because one name cannot capture two values.
        The pattern is validated before the trie changes, so a rejected
        pattern leaves the router untouched.
        """
        segs = split_path(handler)
        # Validate first, so a bad pattern never leaves half-built nodes.
        seen_names = set()
        for i, seg in enumerate(segs):
            if _is_catch_all(seg) or _is_placeholder(seg):
                if _is_catch_all(seg) and i != len(segs) - 1:
                    raise ValueError("a catch-all segment must be the last segment")
                name = seg[2:-1] if _is_catch_all(seg) else seg[1:-1]
                if name in seen_names:
                    raise ValueError(f"placeholder name {name!r} repeats in {handler!r}")
                seen_names.add(name)
        canon = "/" + "/".join(segs)
        # Check shape conflicts along the path before creating any node.
        node: Optional[_Node] = self._root
        for seg in segs:
            if node is None:
                break
            if _is_catch_all(seg):
                if (node.catch_all_pattern is not None
                        and "/" + "/".join(split_path(node.catch_all_pattern)) != canon):
                    raise ValueError(f"{handler!r} conflicts with {node.catch_all_pattern!r}")
                node = None
            elif _is_placeholder(seg):
                node = node.param
            else:
                node = node.literal.get(seg)
        if (node is not None and node.pattern is not None
                and "/" + "/".join(split_path(node.pattern)) != canon):
            raise ValueError(f"{handler!r} conflicts with {node.pattern!r}")
        # Insert.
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

    # Pythonic alias.
    add = process_handler

    # --------------------------------------------------------------- lookup
    def _search(self, segs: List[str], collect: Optional[List[str]]) -> Optional[str]:
        """Iterative depth-first search over the trie.

        Children are tried in the order literal, placeholder, catch-all. With
        collect=None the first full match is returned. With a list, every
        match is appended in precedence order. An explicit stack keeps very
        long URLs safe from the recursion limit. Each frame is
        [node, segment index, stage]. Stage 0 tries the literal child,
        stage 1 the placeholder child, stage 2 the catch-all, and stage 3
        means the frame is done.
        """
        n = len(segs)
        stack: List[list] = [[self._root, 0, 0]]
        while stack:
            frame = stack[-1]
            node, i, stage = frame
            if i == n:
                if node.pattern is not None:
                    if collect is None:
                        return node.pattern
                    collect.append(node.pattern)
                stack.pop()
                continue
            if stage == 0:
                frame[2] = 1
                child = node.literal.get(segs[i])
                if child is not None:
                    stack.append([child, i + 1, 0])
                    continue
            if stage <= 1:
                frame[2] = 2
                if node.param is not None:
                    stack.append([node.param, i + 1, 0])
                    continue
            if stage <= 2:
                frame[2] = 3
                if node.catch_all_pattern is not None:
                    if collect is None:
                        return node.catch_all_pattern
                    collect.append(node.catch_all_pattern)
            stack.pop()
        return None

    def match(self, url: str) -> Optional[Tuple[str, Params]]:
        """Return (pattern, captured params) for the best match, or None.

        The captures are read by zipping the winning pattern with the URL,
        so the search itself never has to undo a binding on backtrack.
        """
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
        """Return every matching pattern, best first (literal before placeholder)."""
        out: List[str] = []
        self._search(split_path(url), out)
        return out

    def get_most_specific(self, url: str) -> Optional[str]:
        """Variant precedence: the match with the most literal segments wins.

        Ties fall back to the leftmost-literal order of all_matches.
        """
        matches = self.all_matches(url)
        if not matches:
            return None

        def literal_count(p: str) -> int:
            return sum(
                1 for s in split_path(p) if not _is_placeholder(s) and not _is_catch_all(s)
            )

        best = max(literal_count(p) for p in matches)
        for p in matches:
            if literal_count(p) == best:
                return p
        return None  # pragma: no cover


class ScanRouter:
    """Linear-scan baseline: check every pattern, keep the best by precedence."""

    def __init__(self) -> None:
        self._patterns: List[str] = []

    def process_handler(self, handler: str) -> None:
        if handler not in self._patterns:
            self._patterns.append(handler)

    def get_handler(self, url: str) -> Optional[str]:
        segs = split_path(url)
        best: Optional[Tuple[Tuple[int, ...], str]] = None
        for p in self._patterns:
            psegs = split_path(p)
            if len(psegs) != len(segs):
                continue
            if all(_is_placeholder(a) or a == b for a, b in zip(psegs, segs)):
                # 0 for a literal segment, 1 for a placeholder: smaller key wins.
                key = tuple(1 if _is_placeholder(a) else 0 for a in psegs)
                if best is None or key < best[0]:
                    best = (key, p)
        return None if best is None else best[1]
