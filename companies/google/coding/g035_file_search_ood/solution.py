"""g035: File search object-oriented design over a collection of files.

The base design has three parts:
  1. A File node (a file or a directory) in an in-memory tree.
  2. A Filter interface with concrete filters (size, extension, name) and
     combinators (And, Or, Not), so new criteria plug in without edits.
  3. A FileSearcher that walks the tree once and yields every file that
     passes the filter.

Variants:
  - build_filter(spec): build a filter tree from a nested dict spec.
  - FileSearcher.search(..., max_depth=...): bound the walk depth.
  - top_k_largest(...): the k largest matching files, using a heap.
  - FileIndex: a prebuilt index for many repeated queries. It hashes files by
    extension and keeps sizes sorted so a size range costs one binary search.
"""

from __future__ import annotations

import bisect
import fnmatch
import heapq
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# File model
# ---------------------------------------------------------------------------


@dataclass(eq=False)
class File:
    """A node in the file tree. Directories hold children, files hold a size."""

    name: str
    size: int = 0
    is_dir: bool = False
    children: List["File"] = field(default_factory=list)

    @property
    def extension(self) -> str:
        """Lowercase extension without the dot, or '' when there is none.

        A leading dot alone (".bashrc") does not count as an extension.
        """
        stem = self.name.lstrip(".")
        if "." not in stem:
            return ""
        return stem.rsplit(".", 1)[1].lower()

    def add(self, child: "File") -> "File":
        """Attach a child to a directory and return the child for chaining."""
        if not self.is_dir:
            raise ValueError(f"{self.name} is not a directory")
        self.children.append(child)
        return child


def make_file(name: str, size: int) -> File:
    if size < 0:
        raise ValueError("size must be non-negative")
    return File(name=name, size=size, is_dir=False)


def make_dir(name: str, *children: File) -> File:
    return File(name=name, is_dir=True, children=list(children))


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------


class Filter(ABC):
    """A predicate over a File. Combine filters with &, | and ~."""

    @abstractmethod
    def matches(self, f: File) -> bool:
        raise NotImplementedError

    def __and__(self, other: "Filter") -> "Filter":
        return AndFilter(self, other)

    def __or__(self, other: "Filter") -> "Filter":
        return OrFilter(self, other)

    def __invert__(self) -> "Filter":
        return NotFilter(self)


class AnyFile(Filter):
    """Matches every file. This is the identity for And."""

    def matches(self, f: File) -> bool:
        return True


_SIZE_OPS = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
}


class SizeFilter(Filter):
    """Compare the file size in bytes against a threshold."""

    def __init__(self, op: str, threshold: int) -> None:
        if op not in _SIZE_OPS:
            raise ValueError(f"unknown size operator {op!r}")
        self.op = op
        self.threshold = threshold
        self._cmp = _SIZE_OPS[op]

    def matches(self, f: File) -> bool:
        return self._cmp(f.size, self.threshold)


class ExtensionFilter(Filter):
    """Match one or more extensions, case-insensitive, with or without a dot."""

    def __init__(self, *extensions: str) -> None:
        if not extensions:
            raise ValueError("give at least one extension")
        self.extensions = {e.lower().lstrip(".") for e in extensions}

    def matches(self, f: File) -> bool:
        return f.extension in self.extensions


class NameFilter(Filter):
    """Match the file name by substring (default) or by a shell glob."""

    def __init__(self, pattern: str, glob: bool = False, case_sensitive: bool = True) -> None:
        self.glob = glob
        self.case_sensitive = case_sensitive
        self.pattern = pattern if case_sensitive else pattern.lower()

    def matches(self, f: File) -> bool:
        name = f.name if self.case_sensitive else f.name.lower()
        if self.glob:
            return fnmatch.fnmatchcase(name, self.pattern)
        return self.pattern in name


class AndFilter(Filter):
    """True when every child filter is true. Stops at the first false."""

    def __init__(self, *filters: Filter) -> None:
        self.filters = list(filters)

    def matches(self, f: File) -> bool:
        return all(flt.matches(f) for flt in self.filters)


class OrFilter(Filter):
    """True when any child filter is true. Stops at the first true."""

    def __init__(self, *filters: Filter) -> None:
        if not filters:
            raise ValueError("OrFilter needs at least one child")
        self.filters = list(filters)

    def matches(self, f: File) -> bool:
        return any(flt.matches(f) for flt in self.filters)


class NotFilter(Filter):
    def __init__(self, inner: Filter) -> None:
        self.inner = inner

    def matches(self, f: File) -> bool:
        return not self.inner.matches(f)


def build_filter(spec: Dict[str, Any]) -> Filter:
    """Variant: build a filter tree from a nested dict.

    Supported keys (exactly one per dict):
      {"size": [">", 1000]}
      {"ext": ["txt", "md"]}      or {"ext": "txt"}
      {"name": "log"}             substring
      {"glob": "*.tmp"}           shell glob
      {"all": [spec, ...]}        AND (an empty list matches everything)
      {"any": [spec, ...]}        OR
      {"not": spec}
    """
    if len(spec) != 1:
        raise ValueError(f"each spec needs exactly one key, got {sorted(spec)}")
    (key, val), = spec.items()
    if key == "size":
        op, threshold = val
        return SizeFilter(op, int(threshold))
    if key == "ext":
        exts = [val] if isinstance(val, str) else list(val)
        return ExtensionFilter(*exts)
    if key == "name":
        return NameFilter(val)
    if key == "glob":
        return NameFilter(val, glob=True)
    if key == "all":
        return AndFilter(*[build_filter(s) for s in val]) if val else AnyFile()
    if key == "any":
        return OrFilter(*[build_filter(s) for s in val])
    if key == "not":
        return NotFilter(build_filter(val))
    raise ValueError(f"unknown filter key {key!r}")


# ---------------------------------------------------------------------------
# Searcher
# ---------------------------------------------------------------------------


class FileSearcher:
    """Walk a file tree and yield (path, File) pairs that pass a filter."""

    def iter_search(
        self,
        root: File,
        flt: Optional[Filter] = None,
        recursive: bool = True,
        max_depth: Optional[int] = None,
        include_dirs: bool = False,
    ) -> Iterator[Tuple[str, File]]:
        """Iterative DFS in pre-order, children visited in insertion order.

        Depth 1 means the direct children of root. recursive=False is the same
        as max_depth=1. A visited set guards against cycles, which appear when
        the tree models symlinks or hard links to directories.
        """
        flt = flt or AnyFile()
        if max_depth is not None and max_depth < 1:
            raise ValueError("max_depth must be at least 1")
        if not recursive:
            max_depth = 1 if max_depth is None else min(max_depth, 1)
        if not root.is_dir:
            if flt.matches(root):
                yield root.name, root
            return
        visited = {id(root)}
        # Stack holds (node, path, depth). Push children reversed to keep order.
        stack: List[Tuple[File, str, int]] = [
            (c, f"{root.name}/{c.name}", 1) for c in reversed(root.children)
        ]
        while stack:
            node, path, depth = stack.pop()
            if node.is_dir:
                if id(node) in visited:
                    continue
                visited.add(id(node))
                if include_dirs and flt.matches(node):
                    yield path, node
                if max_depth is None or depth < max_depth:
                    for c in reversed(node.children):
                        stack.append((c, f"{path}/{c.name}", depth + 1))
            elif flt.matches(node):
                yield path, node

    def search(self, root: File, flt: Optional[Filter] = None, **kwargs: Any) -> List[str]:
        """Return matching paths as a list, in DFS pre-order."""
        return [p for p, _ in self.iter_search(root, flt, **kwargs)]


def top_k_largest(root: File, flt: Optional[Filter], k: int) -> List[Tuple[int, str]]:
    """Variant: k largest matching files as (size, path), largest first.

    A min-heap of size k gives O(n log k) time and O(k) extra space.
    Ties on size break by path in ascending order so the output is stable.
    """
    if k <= 0:
        return []
    heap: List[Tuple[int, _RevStr]] = []
    for path, f in FileSearcher().iter_search(root, flt):
        item = (f.size, _RevStr(path))
        if len(heap) < k:
            heapq.heappush(heap, item)
        elif item > heap[0]:
            heapq.heapreplace(heap, item)
    return [(s, p.s) for s, p in sorted(heap, reverse=True)]


class _RevStr:
    """String wrapper with reversed order, so smaller paths win ties in a min-heap."""

    __slots__ = ("s",)

    def __init__(self, s: str) -> None:
        self.s = s

    def __lt__(self, other: "_RevStr") -> bool:
        return self.s > other.s

    def __gt__(self, other: "_RevStr") -> bool:
        return self.s < other.s

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _RevStr) and self.s == other.s


# ---------------------------------------------------------------------------
# Index for repeated queries
# ---------------------------------------------------------------------------


class FileIndex:
    """Variant: precomputed index for many queries over a static tree.

    Build cost is O(n log n). Each extension bucket keeps its files sorted by
    size, and a global list does the same, so a query on (extensions, size
    range) costs O(e log n + m log m) for e extensions and m matches, because
    the matching paths are sorted before they are returned.
    """

    def __init__(self, root: File) -> None:
        entries = list(FileSearcher().iter_search(root))
        entries.sort(key=lambda pf: (pf[1].size, pf[0]))
        self._all_sizes: List[int] = [f.size for _, f in entries]
        self._all_paths: List[str] = [p for p, _ in entries]
        self._by_ext: Dict[str, Tuple[List[int], List[str]]] = {}
        for p, f in entries:
            sizes, paths = self._by_ext.setdefault(f.extension, ([], []))
            sizes.append(f.size)
            paths.append(p)

    @staticmethod
    def _range(sizes: List[int], paths: List[str], lo: Optional[int], hi: Optional[int]) -> List[str]:
        i = 0 if lo is None else bisect.bisect_left(sizes, lo)
        j = len(sizes) if hi is None else bisect.bisect_right(sizes, hi)
        return paths[i:j]

    def query(
        self,
        extensions: Optional[Sequence[str]] = None,
        min_size: Optional[int] = None,
        max_size: Optional[int] = None,
    ) -> List[str]:
        """Paths with an extension in `extensions` (any when None) and
        min_size <= size <= max_size (inclusive, open when None). Sorted by path.
        """
        if extensions is None:
            out = self._range(self._all_sizes, self._all_paths, min_size, max_size)
        else:
            out = []
            for e in {x.lower().lstrip(".") for x in extensions}:
                bucket = self._by_ext.get(e)
                if bucket:
                    out.extend(self._range(bucket[0], bucket[1], min_size, max_size))
        return sorted(out)

    def count(self, min_size: Optional[int] = None, max_size: Optional[int] = None) -> int:
        """Number of files in a size range in O(log n), with no list built."""
        i = 0 if min_size is None else bisect.bisect_left(self._all_sizes, min_size)
        j = len(self._all_sizes) if max_size is None else bisect.bisect_right(self._all_sizes, max_size)
        return max(0, j - i)


# ---------------------------------------------------------------------------
# Example tree used in question.md and the tests
# ---------------------------------------------------------------------------


def example_tree() -> File:
    """root/
         a.txt (100)   b.log (5000)   notes.TXT (2500)
         src/  main.py (1200)  util.py (300)  README (50)
               deep/  big.txt (9000)  .bashrc (10)
         empty/
    """
    deep = make_dir("deep", make_file("big.txt", 9000), make_file(".bashrc", 10))
    src = make_dir("src", make_file("main.py", 1200), make_file("util.py", 300),
                   make_file("README", 50), deep)
    return make_dir("root", make_file("a.txt", 100), make_file("b.log", 5000),
                    make_file("notes.TXT", 2500), src, make_dir("empty"))
