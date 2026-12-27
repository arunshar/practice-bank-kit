"""j027: resolve user roles over a hierarchy of accounts."""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Iterator, Mapping, Optional

AccountRow = tuple[str, Optional[str]]      # (account_id, parent_id or None)
RoleRow = tuple[str, str, str]              # (user_id, account_id, role)


def _check_name(value: object, what: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string, got {value!r}")
    return value


def _check_names(values: Iterable[str], what: str) -> set[str]:
    # A bare string would be read as a list of single letters.
    if isinstance(values, str):
        raise ValueError(f"{what} must be a collection of names, not one string")
    return {_check_name(value, what) for value in values}


class RoleResolver:
    """Answer questions about the roles that users hold on accounts."""

    def __init__(self, accounts: Iterable[AccountRow], assignments: Iterable[RoleRow]) -> None:
        self._parent: dict[str, Optional[str]] = {}
        for account_id, parent_id in accounts:
            _check_name(account_id, "account id")
            if account_id in self._parent:
                raise ValueError(f"repeated account {account_id!r}")
            self._parent[account_id] = parent_id

        self._children: dict[str, set[str]] = {account: set() for account in self._parent}
        for account_id, parent_id in self._parent.items():
            if parent_id is not None:
                self._check_account(parent_id)
                self._children[parent_id].add(account_id)
        self._check_no_cycle()

        # The same assignments are stored twice, once for each query direction.
        # account -> user -> roles serves the queries that start from an account.
        self._by_account: dict[str, dict[str, set[str]]] = {a: {} for a in self._parent}
        # (user, role) -> accounts serves the query that starts from a user.
        self._by_user_role: dict[tuple[str, str], set[str]] = defaultdict(set)
        for user_id, account_id, role in assignments:
            self._store(user_id, account_id, role)

    # ----- Phase 1 -----
    def direct_roles(self, user_id: str, account_id: str) -> list[str]:
        """Return the sorted roles assigned to the user on exactly this account."""
        _check_name(user_id, "user id")
        self._check_account(account_id)
        return sorted(self._by_account[account_id].get(user_id, ()))

    # ----- Phase 2 -----
    def effective_roles(self, user_id: str, account_id: str) -> list[str]:
        """Return the sorted roles the user holds on this account, direct or inherited."""
        _check_name(user_id, "user id")
        self._check_account(account_id)
        roles: set[str] = set()
        for account in self._path_up(account_id):
            roles |= self._by_account[account].get(user_id, set())
        return sorted(roles)

    # ----- Phase 3 -----
    def users_with_access(self, account_id: str, required_roles: Iterable[str] = ()) -> list[str]:
        """Return the sorted users who hold a role here and hold every required role."""
        self._check_account(account_id)
        required = _check_names(required_roles, "required roles")
        held: dict[str, set[str]] = defaultdict(set)
        for account in self._path_up(account_id):
            for user, roles in self._by_account[account].items():
                held[user] |= roles
        return sorted(user for user, roles in held.items() if required <= roles)

    # ----- Phase 4 -----
    def accounts_with_role(self, user_id: str, role: str) -> list[str]:
        """Return the sorted accounts where the user holds the role, direct or inherited."""
        _check_name(user_id, "user id")
        _check_name(role, "role")
        found: set[str] = set()
        # .get does not create an empty entry in the defaultdict.
        stack = list(self._by_user_role.get((user_id, role), ()))
        while stack:
            account = stack.pop()
            if account not in found:        # a lower grant can sit inside a higher one
                found.add(account)
                stack.extend(self._children[account])
        return sorted(found)

    # ----- helpers -----
    def _check_account(self, account_id: object) -> None:
        _check_name(account_id, "account id")
        if account_id not in self._parent:
            raise ValueError(f"unknown account {account_id!r}")

    def _path_up(self, account_id: str) -> Iterator[str]:
        """Yield the account, its parent, and so on up to the top account."""
        current: Optional[str] = account_id
        while current is not None:
            yield current
            current = self._parent[current]

    def _check_no_cycle(self) -> None:
        # Walk down from the top accounts. An account on a cycle, or below one, is never reached.
        stack = [account for account, parent in self._parent.items() if parent is None]
        reached = 0
        while stack:
            reached += 1
            stack.extend(self._children[stack.pop()])
        if reached != len(self._parent):
            raise ValueError("the account hierarchy contains a cycle")

    def _store(self, user_id: str, account_id: str, role: str) -> bool:
        _check_name(user_id, "user id")
        _check_name(role, "role")
        self._check_account(account_id)
        roles = self._by_account[account_id].setdefault(user_id, set())
        if role in roles:
            return False
        roles.add(role)
        self._by_user_role[(user_id, role)].add(account_id)
        return True


class PermissionResolver(RoleResolver):
    """Variant 1: a role resolver that also knows which permissions each role gives."""

    def __init__(self, accounts: Iterable[AccountRow], assignments: Iterable[RoleRow],
                 role_permissions: Mapping[str, Iterable[str]]) -> None:
        super().__init__(accounts, assignments)
        self._permissions_of = {
            _check_name(role, "role"): _check_names(permissions, "permissions")
            for role, permissions in role_permissions.items()
        }

    def permissions(self, user_id: str, account_id: str) -> list[str]:
        """Return the sorted permissions the user has on this account through any held role."""
        result: set[str] = set()
        for role in self.effective_roles(user_id, account_id):
            result |= self._permissions_of.get(role, set())
        return sorted(result)

    def can(self, user_id: str, account_id: str, permission: str) -> bool:
        """Return True when a role the user holds on this account gives the permission."""
        _check_name(permission, "permission")
        return any(permission in self._permissions_of.get(role, ())
                   for role in self.effective_roles(user_id, account_id))


class BlockingRoleResolver(RoleResolver):
    """Variant 2: a role resolver where an account can block a role for a user."""

    def __init__(self, accounts: Iterable[AccountRow], assignments: Iterable[RoleRow],
                 blocks: Iterable[RoleRow]) -> None:
        super().__init__(accounts, assignments)
        self._blocked: dict[tuple[str, str], set[str]] = defaultdict(set)   # (account, user)
        for user_id, account_id, role in blocks:
            _check_name(user_id, "user id")
            _check_name(role, "role")
            self._check_account(account_id)
            self._blocked[(account_id, user_id)].add(role)

    def _blocks_at(self, account_id: str, user_id: str) -> set[str]:
        return self._blocked.get((account_id, user_id), set())

    def _role_set(self, user_id: str, account_id: str) -> set[str]:
        held: set[str] = set()
        stopped: set[str] = set()
        for account in self._path_up(account_id):
            # Add the blocks first, so that a block beats a grant on the same account.
            # A role found lower on the path is already in held, so a higher block cannot remove it.
            stopped |= self._blocks_at(account, user_id)
            held |= self._by_account[account].get(user_id, set()) - stopped
        return held

    def effective_roles(self, user_id: str, account_id: str) -> list[str]:
        """Return the sorted roles the user holds on this account, direct or inherited."""
        _check_name(user_id, "user id")
        self._check_account(account_id)
        return sorted(self._role_set(user_id, account_id))

    def users_with_access(self, account_id: str, required_roles: Iterable[str] = ()) -> list[str]:
        """Return the sorted users who hold a role here and hold every required role."""
        required = _check_names(required_roles, "required roles")
        result = []
        for user in super().users_with_access(account_id):      # blocks only remove users
            roles = self._role_set(user, account_id)
            if roles and required <= roles:
                result.append(user)
        return result

    def accounts_with_role(self, user_id: str, role: str) -> list[str]:
        """Return the sorted accounts where the user holds the role, direct or inherited."""
        _check_name(user_id, "user id")
        _check_name(role, "role")
        found: set[str] = set()
        stack = list(self._by_user_role.get((user_id, role), ()))
        while stack:
            account = stack.pop()
            if account not in found and role not in self._blocks_at(account, user_id):
                found.add(account)
                stack.extend(self._children[account])
        return sorted(found)


class LiveRoleResolver(RoleResolver):
    """Variant 3: a role resolver whose assignments and hierarchy can change."""

    def assign(self, user_id: str, account_id: str, role: str) -> bool:
        """Return True when the assignment is new, and False when it already existed."""
        return self._store(user_id, account_id, role)

    def revoke(self, user_id: str, account_id: str, role: str) -> bool:
        """Return True when this direct assignment existed and was removed, else False."""
        _check_name(user_id, "user id")
        _check_name(role, "role")
        self._check_account(account_id)
        users = self._by_account[account_id]
        if role not in users.get(user_id, ()):
            return False
        users[user_id].remove(role)
        if not users[user_id]:
            del users[user_id]              # a user without roles must not show up in Phase 3
        holders = self._by_user_role[(user_id, role)]
        holders.remove(account_id)
        if not holders:
            del self._by_user_role[(user_id, role)]     # old pairs must not pile up in memory
        return True

    def move_account(self, account_id: str, new_parent_id: Optional[str]) -> None:
        """Move the account and everything below it. Raise ValueError if this makes a cycle."""
        self._check_account(account_id)
        if new_parent_id is not None:
            self._check_account(new_parent_id)
            if account_id in self._path_up(new_parent_id):
                raise ValueError("an account cannot move under itself or its descendant")
        old_parent = self._parent[account_id]
        if old_parent is not None:
            self._children[old_parent].remove(account_id)
        if new_parent_id is not None:
            self._children[new_parent_id].add(account_id)
        self._parent[account_id] = new_parent_id
