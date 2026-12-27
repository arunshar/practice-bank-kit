"""g011: file system total size.

Contents:
  File, Dir                     node classes for the base problem
  total_size                    recursive DFS (strict tree)
  total_size_iterative          explicit-stack DFS (deep trees)
  total_size_shared             cycle-safe DFS that counts each node once
  total_size_records            same task on dict records {class, size, contains}
  parse_entities, entity_total  entity-by-ID query
  validate_file_system          validity follow-up
  CachedFileSystem              cache with parent pointers and delta updates
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union


# ---------------------------------------------------------------------------
# Base problem: object tree
# ---------------------------------------------------------------------------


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
    """Recursive post-order sum. O(N) time, O(depth) stack."""
    if node is None:
        return 0
    if isinstance(node, File):
        return node.size
    return sum(total_size(child) for child in node.children)


def total_size_iterative(node: Optional[Node]) -> int:
    """Explicit-stack DFS. A sum is order-free, so no post-order bookkeeping is needed."""
    if node is None:
        return 0
    total = 0
    stack: List[Node] = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, File):
            total += cur.size
        else:
            stack.extend(cur.children)
    return total


def total_size_shared(node: Optional[Node]) -> int:
    """Cycle-safe DFS for hard links. Each node object is visited once."""
    if node is None:
        return 0
    total = 0
    seen: Set[int] = set()
    stack: List[Node] = [node]
    while stack:
        cur = stack.pop()
        key = id(cur)
        if key in seen:
            continue
        seen.add(key)
        if isinstance(cur, File):
            total += cur.size
        else:
            stack.extend(cur.children)
    return total


def total_size_records(record: Optional[Dict[str, Any]]) -> int:
    """Same walk over plain records with fields class, size and contains."""
    if record is None:
        return 0
    total = 0
    stack: List[Dict[str, Any]] = [record]
    while stack:
        cur = stack.pop()
        if cur.get("class") == "file":
            total += int(cur.get("size", 0))
        else:
            stack.extend(cur.get("contains", []) or [])
    return total


# ---------------------------------------------------------------------------
# Variant: entity-by-ID query
# ---------------------------------------------------------------------------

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
    """Total size of the target entity. Iterative, so deep chains are safe."""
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
    """Full stdin-style format: n, then n entity lines, then the target id."""
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    n = int(lines[0])
    entities = parse_entities(lines[1 : 1 + n])
    return entity_total(entities, lines[1 + n].strip())


# ---------------------------------------------------------------------------
# Follow-up: validity check
# ---------------------------------------------------------------------------


def validate_file_system(lines: Iterable[str]) -> Tuple[bool, str]:
    """Return (ok, reason). Rules: unique ids, known kinds, existing children,
    one parent each, exactly one root, every entity reachable (so no cycles)."""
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
            k = number
            if k < 0 or len(parts) != 3 + k:
                return False, f"child count mismatch for {eid}"
            entities[eid] = ("D", 0, parts[3:])
        else:
            return False, f"unknown kind for {eid}"
    if not entities:
        return False, "no entities"

    parent: Dict[str, str] = {}
    for eid, (_, _, children) in entities.items():
        for c in children:
            if c not in entities:
                return False, f"missing child {c}"
            if c in parent:
                return False, f"{c} has two parents"
            parent[c] = eid

    roots = [e for e in entities if e not in parent]
    if len(roots) != 1:
        # Zero roots means every node has a parent, which forces a cycle.
        return False, f"expected one root, found {len(roots)}"

    seen: Set[str] = set()
    stack = [roots[0]]
    while stack:
        cur = stack.pop()
        seen.add(cur)
        stack.extend(entities[cur][2])
    if len(seen) != len(entities):
        return False, "cycle or unreachable entity"
    return True, "ok"


# ---------------------------------------------------------------------------
# Follow-up: cache with parent pointers and cheap updates
# ---------------------------------------------------------------------------


class CachedFileSystem:
    """Keeps an exact total on every directory.

    Queries are O(1). Adding, removing or resizing a file costs O(depth),
    because only the ancestors of the changed file see a new total.
    Delta propagation keeps every total valid, so there is no lazy recompute.
    """

    def __init__(self, root_id: str = "/") -> None:
        self.root = root_id
        self.kind: Dict[str, str] = {root_id: "D"}
        self.parent: Dict[str, Optional[str]] = {root_id: None}
        self.children: Dict[str, Set[str]] = {root_id: set()}
        self.total: Dict[str, int] = {root_id: 0}

    @classmethod
    def from_entities(cls, entities: Entities, root_id: str) -> "CachedFileSystem":
        """Build the cache in O(N). The root may be a lone file."""
        fs = cls(root_id)
        if entities[root_id][0] == "F":
            fs.kind[root_id] = "F"
            del fs.children[root_id]
        # Attach top-down so each parent exists before its child, then add the
        # totals bottom-up. add_file would walk to the root once per file.
        order = [root_id]
        for cur in order:  # the list grows while the loop reads it
            kind, size, children = entities[cur]
            if kind == "F":
                if size < 0:
                    raise ValueError("size must be non-negative")
                fs.total[cur] = size
                continue
            for c in children:
                fs._attach(c, cur, entities[c][0])
                order.append(c)
        for eid in reversed(order):
            par = fs.parent[eid]
            if par is not None:
                fs.total[par] += fs.total[eid]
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
        delta = new_size - self.total[eid]
        self.total[eid] = new_size
        self._propagate(self.parent[eid], delta)

    def remove(self, eid: str) -> None:
        """Remove a file or a whole subtree. O(depth + subtree size)."""
        if eid not in self.kind or eid == self.root:
            raise KeyError(eid)
        par = self.parent[eid]
        assert par is not None
        self._propagate(par, -self.total[eid])
        self.children[par].discard(eid)
        stack = [eid]
        while stack:
            cur = stack.pop()
            if self.kind[cur] == "D":
                stack.extend(self.children.pop(cur))
            del self.kind[cur], self.parent[cur], self.total[cur]

    def size(self, eid: str) -> int:
        if eid not in self.total:
            raise KeyError(eid)
        return self.total[eid]


if __name__ == "__main__":
    tree = Dir(Dir(File(10), File(20)), File(5), Dir(File(30)))
    print(total_size(tree))
    print(solve_text("5\nroot D 2 docs photo\ndocs D 2 a b\na F 10\nb F 20\nphoto F 7\nroot\n"))
