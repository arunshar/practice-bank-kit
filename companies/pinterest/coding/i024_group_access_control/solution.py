"""i024: Access control over a group hierarchy.

Groups form a fixed tree. A grant on a group covers the group and everything
below it. AccessControl solves the base problem and the listing follow-up.
DenyAccessControl solves the variant with denials.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping

NEAREST = "nearest"
LATEST = "latest"
DENY_WINS = "deny_wins"


def _checked_name(value: object, kind: str) -> str:
    """Return value when it is a nonempty string, or raise ValueError."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{kind} must be a nonempty string, got {value!r}")
    return value


class _Hierarchy:
    """A validated, private copy of the group tree, stored as parent links."""

    def __init__(self, parents: Mapping[str, str | None]) -> None:
        if not isinstance(parents, Mapping):
            raise ValueError("parents must be a dictionary")
        self._parents = dict(parents)
        children: dict[str, list[str]] = {}
        roots: list[str] = []
        for group, parent in self._parents.items():
            _checked_name(group, "group")
            if parent is None:
                roots.append(group)
                continue
            if _checked_name(parent, "parent") not in self._parents:
                raise ValueError(f"parent {parent!r} of {group!r} is not a group")
            children.setdefault(parent, []).append(group)
        if len(roots) != 1:
            raise ValueError(f"the tree needs exactly one root, found {len(roots)}")

        # Each group has one parent, so a group that the root cannot reach
        # must sit on a cycle or below one.
        reached = 0
        stack = roots
        while stack:
            reached += 1
            stack.extend(children.get(stack.pop(), ()))
        if reached != len(self._parents):
            raise ValueError("the parent links contain a cycle")

    def require(self, group: str) -> str:
        """Return group when it is in the tree, or raise ValueError."""
        if _checked_name(group, "group") not in self._parents:
            raise ValueError(f"unknown group {group!r}")
        return group

    def path_to_root(self, group: str) -> Iterator[str]:
        """Yield the group, then its parent, and so on up to the root."""
        current: str | None = self.require(group)
        while current is not None:
            yield current
            current = self._parents[current]


class AccessControl:
    """Tracks which entities may use which groups in a fixed tree.

    parents maps each group to its parent, and the single root maps to None.
    Raises ValueError when parents does not describe one tree.
    """

    def __init__(self, parents: Mapping[str, str | None]) -> None:
        self._tree = _Hierarchy(parents)
        # Only direct grants are stored. Both maps hold the same facts.
        self._groups_of: dict[str, set[str]] = {}
        self._entities_of: dict[str, set[str]] = {}

    def grant_access(self, entity: str, group: str) -> None:
        """Give entity access to group and to every group below it.

        Repeating a grant changes nothing. Raises ValueError for a bad entity
        name or an unknown group.
        """
        _checked_name(entity, "entity")
        self._tree.require(group)
        self._groups_of.setdefault(entity, set()).add(group)
        self._entities_of.setdefault(group, set()).add(entity)

    def revoke_access(self, entity: str, group: str) -> None:
        """Remove the grant that entity holds on exactly this group.

        Grants on other groups stay in force. Without a grant on this exact
        group, the call does nothing. Raises ValueError for a bad entity name
        or an unknown group.
        """
        _checked_name(entity, "entity")
        self._tree.require(group)
        held = self._groups_of.get(entity)
        if held is None or group not in held:
            return
        held.remove(group)
        holders = self._entities_of[group]
        holders.remove(entity)
        # Drop empty sets so that old entities do not use memory forever.
        if not held:
            del self._groups_of[entity]
        if not holders:
            del self._entities_of[group]

    def check_access(self, entity: str, group: str) -> bool:
        """Return True when entity may use group, and False otherwise.

        Raises ValueError for a bad entity name or an unknown group.
        """
        _checked_name(entity, "entity")
        # get() avoids creating an entry for an entity that is only checked.
        held = self._groups_of.get(entity, frozenset())
        return any(node in held for node in self._tree.path_to_root(group))

    def list_entities(self, group: str, direct_only: bool = False) -> set[str]:
        """Return a new set of the entities that may use group.

        With direct_only=True, return only the entities that hold a grant on
        this exact group. Raises ValueError for an unknown group.
        """
        self._tree.require(group)
        if direct_only:
            return set(self._entities_of.get(group, ()))
        result: set[str] = set()
        for node in self._tree.path_to_root(group):
            result |= self._entities_of.get(node, set())
        return result


class DenyAccessControl:
    """Tracks grants and denials, where both cover a whole subtree.

    parents maps each group to its parent, and the single root maps to None.
    rule says which setting wins when several cover the same group:
    NEAREST picks the one on the closest group, LATEST picks the most recent
    call, and DENY_WINS refuses access when any of them is a denial.
    A later call for the same entity and group replaces the earlier one.
    Raises ValueError for a bad tree or an unknown rule.
    """

    def __init__(self, parents: Mapping[str, str | None], rule: str = NEAREST) -> None:
        if rule not in (NEAREST, LATEST, DENY_WINS):
            raise ValueError(f"unknown rule {rule!r}")
        self._tree = _Hierarchy(parents)
        self._rule = rule
        self._version = 0
        # entity -> group -> (version of the call, True for a grant)
        self._settings: dict[str, dict[str, tuple[int, bool]]] = {}

    def _set(self, entity: str, group: str, allowed: bool) -> None:
        _checked_name(entity, "entity")
        self._tree.require(group)
        self._version += 1
        self._settings.setdefault(entity, {})[group] = (self._version, allowed)

    def grant_access(self, entity: str, group: str) -> None:
        """Allow entity on group and on every group below it.

        Raises ValueError for a bad entity name or an unknown group.
        """
        self._set(entity, group, True)

    def deny_access(self, entity: str, group: str) -> None:
        """Deny entity on group and on every group below it.

        Raises ValueError for a bad entity name or an unknown group.
        """
        self._set(entity, group, False)

    def check_access(self, entity: str, group: str) -> bool:
        """Return True when the winning setting for group is a grant.

        Return False when no setting covers the group. Raises ValueError for a
        bad entity name or an unknown group.
        """
        _checked_name(entity, "entity")
        own = self._settings.get(entity, {})
        # The covering settings, from the closest group up to the root.
        covering = [own[g] for g in self._tree.path_to_root(group) if g in own]
        if not covering:
            return False
        if self._rule == NEAREST:
            return covering[0][1]
        if self._rule == LATEST:
            return max(covering)[1]  # versions are unique, so they decide
        return all(allowed for _, allowed in covering)
