"""In-memory graph store with paired relations (o077)."""

from typing import Dict, List, Mapping, Optional, Tuple

Properties = Dict[str, object]


def _check_name(value: str) -> None:
    """Reject anything that is not one non-empty token."""
    if not isinstance(value, str) or value.split() != [value]:
        raise ValueError(f"not a valid name: {value!r}")


def _checked_properties(properties: Optional[Mapping[str, object]]) -> Properties:
    """Return a private copy of the properties after checking every key."""
    copy = dict(properties or {})
    for key in copy:
        if not isinstance(key, str) or not key:
            raise ValueError(f"not a valid property key: {key!r}")
    return copy


class GraphStore:
    """Objects with properties, joined by directed and named edges."""

    def __init__(self) -> None:
        """Start with no objects, no edges and no paired relations."""
        self._objects: Dict[str, Properties] = {}
        # (source, relation) -> {target: edge properties}
        self._edges: Dict[Tuple[str, str], Dict[str, Properties]] = {}
        # (source, relation) -> removals since that inner map was last rebuilt
        self._removed: Dict[Tuple[str, str], int] = {}
        # relation -> its partner; a relation may be its own partner
        self._partner: Dict[str, str] = {}

    def upsert(self, object_id: str,
               properties: Optional[Mapping[str, object]] = None) -> None:
        """Create the object, or merge the properties into the existing one."""
        _check_name(object_id)
        new = _checked_properties(properties)
        self._objects.setdefault(object_id, {}).update(new)

    def connect(self, source_id: str, relation: str, target_id: str,
                properties: Optional[Mapping[str, object]] = None) -> None:
        """Create or update an edge; ignore the call if an end is missing."""
        for name in (source_id, relation, target_id):
            _check_name(name)
        new = _checked_properties(properties)
        if source_id not in self._objects or target_id not in self._objects:
            return
        targets = self._edges.setdefault((source_id, relation), {})
        forward = targets.setdefault(target_id, {})
        forward.update(new)
        partner = self._partner.get(relation)
        if partner is not None:
            # A copy, so a later change of pairing cannot link the two edges.
            back = self._edges.setdefault((target_id, partner), {})
            back[source_id] = dict(forward)

    def disconnect(self, source_id: str, relation: str, target_id: str) -> None:
        """Remove an edge and, for a paired relation, its reverse edge."""
        for name in (source_id, relation, target_id):
            _check_name(name)
        self._remove(source_id, relation, target_id)
        partner = self._partner.get(relation)
        if partner is not None:
            self._remove(target_id, partner, source_id)

    def _remove(self, source_id: str, relation: str, target_id: str) -> None:
        """Drop one directed edge if it exists."""
        key = (source_id, relation)
        targets = self._edges.get(key)
        if targets is None or target_id not in targets:
            return
        del targets[target_id]
        if not targets:
            del self._edges[key]
            self._removed.pop(key, None)
            return
        # A Python dict keeps the slots of deleted keys, and iteration walks
        # over them. Rebuild once removals outnumber the live targets, so that
        # outgoing() stays proportional to its result. Amortized O(1).
        removed = self._removed.get(key, 0) + 1
        if removed > len(targets):
            self._edges[key] = {name: value for name, value in targets.items()}
            removed = 0
        self._removed[key] = removed

    def outgoing(self, source_id: str, relation: str) -> List[str]:
        """Return the target ids of this source and relation, in order."""
        _check_name(source_id)
        _check_name(relation)
        return sorted(self._edges.get((source_id, relation), ()))

    def has_edge(self, source_id: str, relation: str, target_id: str) -> bool:
        """Return True when this exact directed edge exists."""
        for name in (source_id, relation, target_id):
            _check_name(name)
        return target_id in self._edges.get((source_id, relation), ())

    def get_object(self, object_id: str) -> Optional[Properties]:
        """Return a copy of the object's properties, or None if missing."""
        _check_name(object_id)
        found = self._objects.get(object_id)
        return None if found is None else dict(found)

    def get_edge(self, source_id: str, relation: str,
                 target_id: str) -> Optional[Properties]:
        """Return a copy of the edge's properties, or None if missing."""
        for name in (source_id, relation, target_id):
            _check_name(name)
        found = self._edges.get((source_id, relation), {}).get(target_id)
        return None if found is None else dict(found)

    def register_reverse(self, relation: str, reverse_relation: str) -> None:
        """Pair two relations for later connect and disconnect calls."""
        _check_name(relation)
        _check_name(reverse_relation)
        for name in (relation, reverse_relation):
            old = self._partner.pop(name, None)
            if old is not None:
                self._partner.pop(old, None)
        self._partner[relation] = reverse_relation
        self._partner[reverse_relation] = relation


def _parse_properties(tokens: List[str]) -> Properties:
    """Turn k=v tokens into a dictionary."""
    properties: Properties = {}
    for token in tokens:
        key, separator, value = token.partition("=")
        if not separator or not key:
            raise ValueError(f"not a key=value token: {token!r}")
        properties[key] = value
    return properties


def run_commands(text: str) -> str:
    """Run a command script and return its output lines joined by newlines."""
    lines = text.split("\n")
    header = lines[0].strip()
    if not header or any(char not in "0123456789" for char in header):
        raise ValueError("the first line must be the number of commands")
    count = int(header)
    body = lines[1:]
    if len(body) < count or any(line.strip() for line in body[count:]):
        raise ValueError("the number of command lines does not match the header")

    store = GraphStore()
    output: List[str] = []
    for line in body[:count]:
        parts = line.split()
        if not parts:
            raise ValueError("blank command line")
        command, args = parts[0], parts[1:]
        if command == "UPSERT" and len(args) >= 1:
            store.upsert(args[0], _parse_properties(args[1:]))
        elif command == "CONNECT" and len(args) >= 3:
            store.connect(args[0], args[1], args[2], _parse_properties(args[3:]))
        elif command == "DISCONNECT" and len(args) == 3:
            store.disconnect(*args)
        elif command == "OUTGOING" and len(args) == 2:
            output.append(" ".join(store.outgoing(*args)) or "NONE")
        elif command == "HASEDGE" and len(args) == 3:
            output.append("true" if store.has_edge(*args) else "false")
        elif command == "REVERSE" and len(args) == 2:
            store.register_reverse(*args)
        else:
            raise ValueError(f"bad command line: {line!r}")
    return "\n".join(output)
