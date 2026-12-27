"""File system total size: tree walks, entity-by-ID queries, validation and a cached view.

Public API:
  File, Dir                     node classes for the object tree
  total_size                    recursive DFS over a strict tree
  total_size_iterative          explicit-stack DFS for very deep trees
  total_size_shared             DFS that tolerates hard links and cycles
  total_size_records            the same walk over {class, size, contains} records
  parse_entities, entity_total  entity-by-ID query on the flat format
  solve_text                    stdin-style driver
  validate_file_system          structural validity check
  CachedFileSystem              per-directory totals with O(depth) updates
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union


@dataclass(eq=False)
class File:
    size: int


@dataclass(eq=False)
class Dir:
    children: List["Node"] = field(default_factory=list)

    def __init__(self, *children: "Node") -> None:
        self.children = list(children)


Node = Union[File, Dir]


def total_size(node: Optional[Node]) -> int:
    """Return the sum of all file sizes under node. O(N) time, O(depth) stack."""
    if node is None:
        return 0
    if isinstance(node, File):
        return node.size
    return sum(total_size(child) for child in node.children)


def total_size_iterative(node: Optional[Node]) -> int:
    """Iterative DFS so a deep chain does not hit the recursion limit."""
    if node is None:
        return 0
    total = 0
    stack: List[Node] = [node]
    while stack:
        current = stack.pop()
        if isinstance(current, File):
            total += current.size
        else:
            stack.extend(current.children)
    return total


def total_size_shared(node: Optional[Node]) -> int:
    """Iterative DFS with a visited set, so hard links and cycles are safe."""
    if node is None:
        return 0
    total = 0
    visited: Set[int] = set()
    stack: List[Node] = [node]
    while stack:
        current = stack.pop()
        if isinstance(current, File):
            total += current.size
            continue
        if id(current) in visited:
            continue
        visited.add(id(current))
        stack.extend(current.children)
    return total


def total_size_records(record: Optional[Dict[str, Any]]) -> int:
    """Walk plain dict records with keys class, size and contains."""
    if record is None:
        return 0
    total = 0
    stack: List[Dict[str, Any]] = [record]
    while stack:
        current = stack.pop()
        if current.get("class") == "file":
            total += int(current.get("size", 0))
        else:
            stack.extend(current.get("contains") or [])
    return total


# entity id -> (kind "F" or "D", direct size, list of child ids)
Entities = Dict[str, Tuple[str, int, List[str]]]


def parse_entities(lines: Iterable[str]) -> Entities:
    """Parse lines of the form 'id F size' or 'id D k c1 ... ck'."""
    entities: Entities = {}
    for raw in lines:
        parts = raw.split()
        if not parts:
            continue
        eid, kind = parts[0], parts[1]
        if kind == "F":
            entities[eid] = ("F", int(parts[2]), [])
        elif kind == "D":
            k = int(parts[2])
            children = parts[3 : 3 + k]
            if len(children) != k:
                raise ValueError(f"directory {eid} lists fewer than {k} children")
            entities[eid] = ("D", 0, children)
        else:
            raise ValueError(f"unknown kind {kind!r}")
    return entities


def entity_total(entities: Entities, target: str) -> int:
    """Total size under target, computed with an explicit stack."""
    if target not in entities:
        raise KeyError(target)
    total = 0
    stack = [target]
    while stack:
        kind, size, children = entities[stack.pop()]
        if kind == "F":
            total += size
        else:
            stack.extend(children)
    return total


def solve_text(text: str) -> int:
    """Read n, then n entity lines, then the target id, and return the target's total."""
    lines = [line for line in text.strip().splitlines() if line.strip()]
    n = int(lines[0])
    entities = parse_entities(lines[1 : n + 1])
    return entity_total(entities, lines[n + 1].strip())


def validate_file_system(lines: Iterable[str]) -> Tuple[bool, str]:
    """Return (ok, reason) for an entity list.

    A valid file system has unique ids, known kinds, non-negative sizes, children
    that exist, at most one parent per entity, exactly one root, and every entity
    reachable from that root.
    """
    entities: Entities = {}
    for raw in lines:
        parts = raw.split()
        if not parts:
            continue
        if len(parts) < 3:
            return False, f"malformed line {raw!r}"
        eid, kind = parts[0], parts[1]
        if eid in entities:
            return False, f"duplicate id {eid}"
        try:
            number = int(parts[2])
        except ValueError:
            return False, f"non-integer size or count for {eid}"
        if kind == "F":
            if len(parts) != 3 or number < 0:
                return False, f"bad file line for {eid}"
            entities[eid] = ("F", number, [])
        elif kind == "D":
            if number < 0 or len(parts) < 3 + number:
                return False, f"child count mismatch for {eid}"
            entities[eid] = ("D", 0, parts[3 : 3 + number])
        else:
            return False, f"unknown kind for {eid}"
    if not entities:
        return False, "no entities"

    parent: Dict[str, str] = {}
    for eid, (_, _, children) in entities.items():
        for child in children:
            if child not in entities:
                return False, f"missing child {child}"
            if child in parent:
                return False, f"{child} has two parents"
            parent[child] = eid

    roots = [eid for eid in entities if eid not in parent]
    if len(roots) != 1:
        return False, f"expected one root, found {len(roots)}"

    seen: Set[str] = set()
    stack = [roots[0]]
    while stack:
        current = stack.pop()
        seen.add(current)
        stack.extend(entities[current][2])
    if len(seen) != len(entities):
        return False, "cycle or unreachable entity"
    return True, "ok"


class CachedFileSystem:
    """File system that keeps an exact total for every node.

    size() is O(1). add_file, resize_file and remove push a delta up the parent
    chain, so each update costs O(depth) (plus the subtree size for remove).
    """

    def __init__(self, root_id: str = "/") -> None:
        self.root = root_id
        self.kind: Dict[str, str] = {root_id: "D"}
        self.parent: Dict[str, Optional[str]] = {root_id: None}
        self.children: Dict[str, Set[str]] = {root_id: set()}
        self.total: Dict[str, int] = {root_id: 0}

    @classmethod
    def from_entities(cls, entities: Entities, root_id: str) -> "CachedFileSystem":
        fs = cls(root_id)
        if entities[root_id][0] == "F":
            fs.kind[root_id], fs.total[root_id] = "F", entities[root_id][1]
            return fs
        stack = [root_id]
        while stack:
            current = stack.pop()
            for child in entities[current][2]:
                child_kind, child_size, _ = entities[child]
                if child_kind == "F":
                    fs.add_file(child, current, child_size)
                else:
                    fs.add_dir(child, current)
                    stack.append(child)
        return fs

    def _propagate(self, start: Optional[str], delta: int) -> None:
        node = start
        while node is not None and delta:
            self.total[node] += delta
            node = self.parent[node]

    def _attach(self, eid: str, parent_id: str, kind: str) -> None:
        if eid in self.kind:
            raise ValueError(f"id {eid} exists")
        if self.kind.get(parent_id) != "D":
            raise ValueError(f"parent {parent_id} is not a directory")
        self.kind[eid] = kind
        self.parent[eid] = parent_id
        self.children[parent_id].add(eid)
        self.total[eid] = 0
        if kind == "D":
            self.children[eid] = set()

    def add_dir(self, eid: str, parent_id: str) -> None:
        self._attach(eid, parent_id, "D")

    def add_file(self, eid: str, parent_id: str, size: int) -> None:
        if size < 0:
            raise ValueError("size must be non-negative")
        self._attach(eid, parent_id, "F")
        self.total[eid] = size
        self._propagate(parent_id, size)

    def resize_file(self, eid: str, new_size: int) -> None:
        if self.kind.get(eid) != "F":
            raise KeyError(eid)
        if new_size < 0:
            raise ValueError("size must be non-negative")
        self.total[eid] = new_size
        delta = new_size - self.total[eid]
        self._propagate(self.parent[eid], delta)

    def remove(self, eid: str) -> None:
        """Remove a file or a whole subtree and subtract its total from every ancestor."""
        if eid not in self.kind or eid == self.root:
            raise KeyError(eid)
        parent_id = self.parent[eid]
        assert parent_id is not None
        self._propagate(parent_id, -self.total[eid])
        self.children[parent_id].discard(eid)
        stack = [eid]
        while stack:
            current = stack.pop()
            if self.kind[current] == "D":
                stack.extend(self.children.pop(current))
            del self.kind[current], self.parent[current], self.total[current]

    def size(self, eid: str) -> int:
        if eid not in self.total:
            raise KeyError(eid)
        return self.total[eid]


if __name__ == "__main__":
    tree = Dir(Dir(File(10), File(20)), File(5), Dir(File(30)))
    print(total_size(tree))
    print(solve_text("5\nroot D 2 docs photo\ndocs D 2 a b\na F 10\nb F 20\nphoto F 7\nroot\n"))
