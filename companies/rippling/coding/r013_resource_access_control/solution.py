"""r013: Resource access control with roles.

AccessControl solves the base problem: roles hold permissions on resources,
and users receive roles. FolderAccessControl adds the reported follow-up, in
which a permission on a folder also covers everything inside it.
DenyAccessControl adds rules that take a permission away again.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

DEFAULT_OPERATIONS = ("read", "write", "delete")


def _checked_name(value: object, kind: str) -> str:
    """Return value when it is a nonempty string, or raise ValueError."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{kind} must be a nonempty string, got {value!r}")
    return value


class AccessControl:
    """Decides which users may run which operations on which resources.

    operations lists the operation names that the system knows. Raises
    ValueError when operations is empty, is a single string, or holds a value
    that is not a nonempty string.
    """

    def __init__(self, operations: Iterable[str] = DEFAULT_OPERATIONS) -> None:
        if isinstance(operations, str):
            raise ValueError("operations must be a collection of names")
        self._operations = frozenset(
            [_checked_name(operation, "operation") for operation in operations]
        )
        if not self._operations:
            raise ValueError("at least one operation is needed")

        # resource -> operation -> role -> True for allow, False for deny.
        # This class writes only True. DenyAccessControl also writes False.
        self._rules: dict[str, dict[str, dict[str, bool]]] = {}
        # role -> the (resource, operation) pairs where it has a rule.
        self._targets_of: dict[str, set[tuple[str, str]]] = {}
        # The user-role assignments, stored in both directions.
        self._roles_of: dict[str, set[str]] = {}
        self._users_of: dict[str, set[str]] = {}

    # ----- resources -----

    def add_resource(self, resource: str) -> None:
        """Register a new resource that nobody can use yet.

        Raises ValueError for a bad name or a name that is already in use.
        """
        if _checked_name(resource, "resource") in self._rules:
            raise ValueError(f"resource {resource!r} already exists")
        self._rules[resource] = {}

    def remove_resource(self, resource: str) -> None:
        """Remove a resource together with every permission on it.

        A resource that is added later under the same name starts with no
        permissions. Raises ValueError for an unknown resource.
        """
        self._require_resource(resource)
        for operation, by_role in self._rules.pop(resource).items():
            for role in by_role:
                self._targets_of[role].discard((resource, operation))

    # ----- roles and users -----

    def create_role(self, role: str) -> None:
        """Create a role with no permissions and no users.

        Raises ValueError for a bad name or a name that is already in use.
        """
        if _checked_name(role, "role") in self._users_of:
            raise ValueError(f"role {role!r} already exists")
        self._users_of[role] = set()
        self._targets_of[role] = set()

    def delete_role(self, role: str) -> None:
        """Remove a role, its permissions and all of its assignments.

        Raises ValueError for an unknown role.
        """
        self._require_role(role)
        for resource, operation in list(self._targets_of[role]):
            self._remove_rule(role, operation, resource)
        for user in list(self._users_of[role]):
            self.unassign_role(user, role)
        del self._targets_of[role]
        del self._users_of[role]

    def assign_role(self, user: str, role: str) -> None:
        """Give the role to the user. Repeating the call changes nothing.

        Raises ValueError for a bad user name or an unknown role.
        """
        _checked_name(user, "user")
        self._require_role(role)
        self._roles_of.setdefault(user, set()).add(role)
        self._users_of[role].add(user)

    def unassign_role(self, user: str, role: str) -> None:
        """Take the role from the user, or do nothing if the user lacks it.

        Raises ValueError for a bad user name or an unknown role.
        """
        _checked_name(user, "user")
        self._require_role(role)
        held = self._roles_of.get(user)
        if held is None or role not in held:
            return
        held.remove(role)
        self._users_of[role].remove(user)
        if not held:
            del self._roles_of[user]

    # ----- permissions -----

    def grant(self, role: str, operation: str, resource: str) -> None:
        """Allow the role to run the operation on the resource.

        Repeating the call changes nothing. Raises ValueError for an unknown
        role, operation or resource.
        """
        self._require_rule_key(role, operation, resource)
        self._set_rule(role, operation, resource, True)

    def revoke(self, role: str, operation: str, resource: str) -> None:
        """Undo the grant with exactly this role, operation and resource.

        Other grants stay in force. Without such a grant, the call does
        nothing. Raises ValueError for an unknown role, operation or resource.
        """
        self._require_rule_key(role, operation, resource)
        if self._rule(role, operation, resource) is True:
            self._remove_rule(role, operation, resource)

    # ----- questions -----

    def is_allowed(self, user: str, operation: str, resource: str) -> bool:
        """Return True when the user may run the operation on the resource.

        A user who holds no role gets False. Raises ValueError for a bad user
        name, an unknown operation or an unknown resource.
        """
        _checked_name(user, "user")
        self._require_operation(operation)
        self._require_resource(resource)
        # get() avoids storing an entry for a user who is only checked.
        roles = self._roles_of.get(user)
        if not roles:
            return False
        return any(
            allowed
            for place in self._covering(resource)
            for allowed in self._matching_rules(roles, operation, place)
        )

    def allowed_operations(self, user: str, resource: str) -> set[str]:
        """Return a new set of the operations the user may run on the resource.

        Raises ValueError for a bad user name or an unknown resource.
        """
        _checked_name(user, "user")
        self._require_resource(resource)
        return {op for op in self._operations if self.is_allowed(user, op, resource)}

    def users_with_access(self, operation: str, resource: str) -> set[str]:
        """Return a new set of the users who may run the operation there.

        Raises ValueError for an unknown operation or resource.
        """
        self._require_operation(operation)
        self._require_resource(resource)
        candidates: set[str] = set()
        for place in self._covering(resource):
            for role, allowed in self._rules[place].get(operation, {}).items():
                if allowed:
                    candidates |= self._users_of[role]
        # A subclass may refuse a candidate, so the check has the last word.
        return {u for u in candidates if self.is_allowed(u, operation, resource)}

    # ----- helpers -----

    def _covering(self, resource: str) -> Iterator[str]:
        """Yield each resource whose rules apply to this one, nearest first."""
        yield resource

    def _matching_rules(
        self, roles: set[str], operation: str, place: str
    ) -> Iterator[bool]:
        """Yield the rules at exactly this place that belong to the roles."""
        by_role = self._rules[place].get(operation)
        if not by_role:
            return
        # Walk the smaller side and look each role up in the larger side.
        if len(roles) <= len(by_role):
            for role in roles:
                if role in by_role:
                    yield by_role[role]
        else:
            for role, allowed in by_role.items():
                if role in roles:
                    yield allowed

    def _rule(self, role: str, operation: str, resource: str) -> bool | None:
        return self._rules[resource].get(operation, {}).get(role)

    def _set_rule(
        self, role: str, operation: str, resource: str, allowed: bool
    ) -> None:
        self._rules[resource].setdefault(operation, {})[role] = allowed
        self._targets_of[role].add((resource, operation))

    def _remove_rule(self, role: str, operation: str, resource: str) -> None:
        by_role = self._rules[resource][operation]
        del by_role[role]
        if not by_role:
            del self._rules[resource][operation]
        self._targets_of[role].remove((resource, operation))

    def _require_resource(self, resource: str) -> None:
        if _checked_name(resource, "resource") not in self._rules:
            raise ValueError(f"unknown resource {resource!r}")

    def _require_role(self, role: str) -> None:
        if _checked_name(role, "role") not in self._users_of:
            raise ValueError(f"unknown role {role!r}")

    def _require_operation(self, operation: str) -> None:
        if _checked_name(operation, "operation") not in self._operations:
            raise ValueError(f"unknown operation {operation!r}")

    def _require_rule_key(self, role: str, operation: str, resource: str) -> None:
        self._require_role(role)
        self._require_operation(operation)
        self._require_resource(resource)


class FolderAccessControl(AccessControl):
    """Access control in which a permission on a folder covers its contents.

    Contents means everything inside the folder at any depth. A folder is a
    resource that has other resources inside it.
    """

    def __init__(self, operations: Iterable[str] = DEFAULT_OPERATIONS) -> None:
        super().__init__(operations)
        self._parent: dict[str, str | None] = {}
        self._children: dict[str, set[str]] = {}

    def add_resource(self, resource: str, parent: str | None = None) -> None:
        """Register a new resource inside parent, or at the top level.

        Raises ValueError for a bad name, a name that is already in use or an
        unknown parent.
        """
        if parent is not None:
            self._require_resource(parent)
        super().add_resource(resource)
        self._parent[resource] = parent
        self._children[resource] = set()
        if parent is not None:
            self._children[parent].add(resource)

    def remove_resource(self, resource: str) -> None:
        """Remove a resource, everything inside it and all their permissions.

        Raises ValueError for an unknown resource.
        """
        self._require_resource(resource)
        self._detach(resource)
        waiting = [resource]
        while waiting:
            current = waiting.pop()
            waiting.extend(self._children.pop(current))
            del self._parent[current]
            super().remove_resource(current)

    def move_resource(self, resource: str, new_parent: str | None) -> None:
        """Move a resource and its contents into new_parent.

        None moves it to the top level. Permissions set directly on the moved
        resources stay with them. Raises ValueError for an unknown resource or
        parent, and when new_parent is the resource itself or lies inside it.
        """
        self._require_resource(resource)
        if new_parent is not None:
            self._require_resource(new_parent)
            if any(place == resource for place in self._covering(new_parent)):
                raise ValueError("a resource cannot move into itself")
        self._detach(resource)
        self._parent[resource] = new_parent
        if new_parent is not None:
            self._children[new_parent].add(resource)

    def _detach(self, resource: str) -> None:
        parent = self._parent[resource]
        if parent is not None:
            self._children[parent].remove(resource)

    def _covering(self, resource: str) -> Iterator[str]:
        current: str | None = resource
        while current is not None:
            yield current
            current = self._parent[current]


class DenyAccessControl(FolderAccessControl):
    """Folder access control that also has rules which refuse access.

    The closest place that has a rule for any of the user's roles decides,
    starting at the resource itself and then moving outward. If the user's
    roles disagree at that place, the answer is no.
    """

    def deny(self, role: str, operation: str, resource: str) -> None:
        """Refuse the operation to the role on the resource and its contents.

        A role has one rule per operation and resource, so a later grant or
        deny with the same three values replaces the earlier one. Raises
        ValueError for an unknown role, operation or resource.
        """
        self._require_rule_key(role, operation, resource)
        self._set_rule(role, operation, resource, False)

    def undo_deny(self, role: str, operation: str, resource: str) -> None:
        """Remove the denial with exactly these three values, if there is one.

        Raises ValueError for an unknown role, operation or resource.
        """
        self._require_rule_key(role, operation, resource)
        if self._rule(role, operation, resource) is False:
            self._remove_rule(role, operation, resource)

    def is_allowed(self, user: str, operation: str, resource: str) -> bool:
        """Return True when the rule that decides for this user is a grant.

        Return False when no rule applies. Raises ValueError for a bad user
        name, an unknown operation or an unknown resource.
        """
        _checked_name(user, "user")
        self._require_operation(operation)
        self._require_resource(resource)
        roles = self._roles_of.get(user)
        if not roles:
            return False
        for place in self._covering(resource):
            found = list(self._matching_rules(roles, operation, place))
            if found:
                return all(found)
        return False
