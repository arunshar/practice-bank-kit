"""j027: resolve user roles over a hierarchy of accounts.

The method names use the camelCase form of the reported interface.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Iterator, Mapping, Optional

Row = Mapping[str, Optional[str]]


def _check_name(value: object, what: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string, got {value!r}")
    return value


def _check_names(values: Iterable[str], what: str) -> set[str]:
    # A bare string would be read as a list of single letters.
    if isinstance(values, str):
        raise ValueError(f"{what} must be a collection of names, not one string")
    return {_check_name(value, what) for value in values}


def _field(row: Row, key: str) -> object:
    if not isinstance(row, Mapping) or key not in row:
        raise ValueError(f"expected a dictionary with the key {key!r}, got {row!r}")
    return row[key]


class _Forest:
    """Parent and child links of one hierarchy, which can hold several trees."""

    def __init__(self, rows: Iterable[Row], id_key: str) -> None:
        self.parent: dict[str, Optional[str]] = {}
        for row in rows:
            name = _check_name(_field(row, id_key), id_key)
            if name in self.parent:
                raise ValueError(f"repeated {id_key} {name!r}")
            parent = _field(row, "parent")
            self.parent[name] = None if parent is None else _check_name(parent, "parent")
        self.children: dict[str, set[str]] = {name: set() for name in self.parent}
        for name, parent in self.parent.items():
            if parent is not None:
                self.require(parent, "parent")
                self.children[parent].add(name)
        # Walk down from the tops. A name on a cycle, or below one, is never reached.
        tops = [name for name, parent in self.parent.items() if parent is None]
        if len(self.below(tops)) != len(self.parent):
            raise ValueError("the hierarchy contains a cycle")

    def require(self, name: object, what: str) -> None:
        """Raise ValueError unless the name is part of the hierarchy."""
        _check_name(name, what)
        if name not in self.parent:
            raise ValueError(f"unknown {what} {name!r}")

    def path_up(self, name: str) -> Iterator[str]:
        """Yield the name, its parent, and so on. Yield nothing for an unknown name."""
        current: Optional[str] = name if name in self.parent else None
        while current is not None:
            yield current
            current = self.parent[current]

    def below(self, starts: Iterable[str]) -> set[str]:
        """Return the starting names and everything below them."""
        found: set[str] = set()
        stack = list(starts)
        while stack:
            name = stack.pop()
            if name not in found:  # one start can sit below another one
                found.add(name)
                stack.extend(self.children[name])
        return found


class RBACRoleResolver:
    """Answer questions about the roles that users hold on accounts."""

    def __init__(self, accounts: Iterable[Row], user_role_assignments: Iterable[Row]) -> None:
        self._accounts = _Forest(accounts, "accountId")
        # account -> user -> roles, and each role is stored only where it was assigned.
        self._roles: dict[str, dict[str, set[str]]] = {a: {} for a in self._accounts.parent}
        for row in user_role_assignments:
            self._store(_field(row, "userId"), _field(row, "accountId"), _field(row, "role"))

    def _store(self, user: object, account: object, role: object) -> bool:
        """Add one direct assignment, and return True when it is new."""
        _check_name(user, "userId")
        _check_name(role, "role")
        self._accounts.require(account, "accountId")
        roles = self._roles[account].setdefault(user, set())
        if role in roles:
            return False
        roles.add(role)
        return True

    def getDirectRoles(self, userId: str, accountId: str) -> list[str]:
        """Part 1: Return the sorted roles assigned to the user on exactly this account."""
        _check_name(userId, "userId")
        _check_name(accountId, "accountId")
        return sorted(self._roles.get(accountId, {}).get(userId, ()))

    def getUserRoles(self, userId: str, accountId: str) -> list[str]:
        """Part 2: Return the sorted roles the user holds on this account, direct or inherited."""
        _check_name(userId, "userId")
        _check_name(accountId, "accountId")
        held: set[str] = set()
        for account in self._accounts.path_up(accountId):
            held |= self._roles[account].get(userId, set())
        return sorted(held)

    def getUsersForAccount(self, accountId: str) -> list[str]:
        """Part 3: Return the sorted users who hold at least one role on this account."""
        return self.getUsersForAccountWithFilter(accountId, [])

    def getUsersForAccountWithFilter(self, accountId: str, roleFilters: Iterable[str]) -> list[str]:
        """Part 4: Return the sorted users who hold every listed role on this account."""
        _check_name(accountId, "accountId")
        required = _check_names(roleFilters, "roleFilters")
        held: dict[str, set[str]] = defaultdict(set)
        for account in self._accounts.path_up(accountId):  # one walk serves all users
            for user, roles in self._roles[account].items():
                held[user] |= roles
        return sorted(user for user, roles in held.items() if required <= roles)


class UserTreeRoleResolver:
    """Variant 1: the hierarchy connects users, and the accounts are flat."""

    def __init__(self, users: Iterable[Row], user_role_assignments: Iterable[Row]) -> None:
        self._users = _Forest(users, "userId")
        # account -> role -> users with a direct assignment
        self._holders: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        self._roles: dict[tuple[str, str], set[str]] = defaultdict(set)  # (user, account)
        for row in user_role_assignments:
            user, role = _field(row, "userId"), _check_name(_field(row, "role"), "role")
            account = _check_name(_field(row, "accountId"), "accountId")
            self._users.require(user, "userId")
            self._holders[account][role].add(user)
            self._roles[(user, account)].add(role)

    def getUserRoles(self, userId: str, accountId: str) -> list[str]:
        """Return the sorted roles the user holds on this account, direct or from a parent user."""
        _check_name(userId, "userId")
        _check_name(accountId, "accountId")
        held: set[str] = set()
        for user in self._users.path_up(userId):
            held |= self._roles.get((user, accountId), set())
        return sorted(held)

    def getUsersForAccount(self, accountId: str) -> list[str]:
        """Return the sorted users who hold at least one role on this account."""
        return self.getUsersForAccountWithFilter(accountId, [])

    def getUsersForAccountWithFilter(self, accountId: str, roleFilters: Iterable[str]) -> list[str]:
        """Return the sorted users who hold every listed role on this account."""
        _check_name(accountId, "accountId")
        required = _check_names(roleFilters, "roleFilters")
        holders = self._holders.get(accountId, {})
        if not required:
            return sorted(self._users.below(u for users in holders.values() for u in users))
        groups = [self._users.below(holders.get(role, ())) for role in required]
        return sorted(set.intersection(*groups))


class AccountSearchResolver(RBACRoleResolver):
    """Variant 2: a role resolver that can also list the accounts of one user."""

    def __init__(self, accounts: Iterable[Row], user_role_assignments: Iterable[Row]) -> None:
        # (user, role) -> accounts with a direct assignment
        self._granted_on: dict[tuple[str, str], set[str]] = defaultdict(set)
        super().__init__(accounts, user_role_assignments)

    def _store(self, user: object, account: object, role: object) -> bool:
        if not super()._store(user, account, role):
            return False
        self._granted_on[(user, role)].add(account)
        return True

    def getAccountsWithRole(self, userId: str, role: str) -> list[str]:
        """Return the sorted accounts where the user holds the role, direct or inherited."""
        _check_name(userId, "userId")
        _check_name(role, "role")
        # .get does not create an empty entry in the defaultdict.
        return sorted(self._accounts.below(self._granted_on.get((userId, role), ())))


class CachedRoleResolver(RBACRoleResolver):
    """Variant 3: a role resolver that remembers the answers of getUserRoles."""

    def __init__(self, accounts: Iterable[Row], user_role_assignments: Iterable[Row]) -> None:
        super().__init__(accounts, user_role_assignments)
        self._answers: dict[tuple[str, str], tuple[str, ...]] = {}  # (user, account) -> roles

    def getUserRoles(self, userId: str, accountId: str) -> list[str]:
        """Return the sorted roles the user holds on this account, direct or inherited."""
        _check_name(userId, "userId")
        _check_name(accountId, "accountId")
        if accountId not in self._accounts.parent:
            return []  # an unknown account needs no stored answer
        key = (userId, accountId)
        if key not in self._answers:
            self._answers[key] = tuple(super().getUserRoles(userId, accountId))
        return list(self._answers[key])

    def addRoleAssignment(self, userId: str, accountId: str, role: str) -> int:
        """Return how many remembered answers were dropped because of this new assignment."""
        if not self._store(userId, accountId, role):
            return 0
        dropped = 0
        for account in self._accounts.below([accountId]):  # the role reaches exactly these
            dropped += self._answers.pop((userId, account), None) is not None
        return dropped


class PermissionResolver(RBACRoleResolver):
    """Variant 4: a role resolver that also knows which permissions each role gives."""

    def __init__(self, accounts: Iterable[Row], user_role_assignments: Iterable[Row],
                 role_permissions: Mapping[str, Iterable[str]]) -> None:
        super().__init__(accounts, user_role_assignments)
        self._permissions_of = {
            _check_name(role, "role"): _check_names(permissions, "permissions")
            for role, permissions in role_permissions.items()
        }

    def getPermissions(self, userId: str, accountId: str) -> list[str]:
        """Return the sorted permissions the user has on this account through any held role."""
        result: set[str] = set()
        for role in self.getUserRoles(userId, accountId):
            result |= self._permissions_of.get(role, set())
        return sorted(result)

    def can(self, userId: str, accountId: str, permission: str) -> bool:
        """Return True when a role the user holds on this account gives the permission."""
        _check_name(permission, "permission")
        return any(permission in self._permissions_of.get(role, ())
                   for role in self.getUserRoles(userId, accountId))


class BlockingRoleResolver(AccountSearchResolver):
    """Variant 5: a role resolver where an account can block a role for a user."""

    def __init__(self, accounts: Iterable[Row], user_role_assignments: Iterable[Row],
                 blocks: Iterable[Row]) -> None:
        super().__init__(accounts, user_role_assignments)
        self._blocked: dict[tuple[str, str], set[str]] = defaultdict(set)  # (account, user)
        for row in blocks:
            user = _check_name(_field(row, "userId"), "userId")
            role = _check_name(_field(row, "role"), "role")
            account = _field(row, "accountId")
            self._accounts.require(account, "accountId")
            self._blocked[(account, user)].add(role)

    def _blocks_at(self, account: str, user: str) -> set[str]:
        return self._blocked.get((account, user), set())

    def _role_set(self, user: str, account_id: str) -> set[str]:
        held: set[str] = set()
        stopped: set[str] = set()
        for account in self._accounts.path_up(account_id):
            # Add the blocks first, so that a block beats a grant on the same account.
            # A role found lower on the path is already in held, so a higher block cannot remove it.
            stopped |= self._blocks_at(account, user)
            held |= self._roles[account].get(user, set()) - stopped
        return held

    def getUserRoles(self, userId: str, accountId: str) -> list[str]:
        """Return the sorted roles the user holds on this account, direct or inherited."""
        _check_name(userId, "userId")
        _check_name(accountId, "accountId")
        return sorted(self._role_set(userId, accountId))

    def getUsersForAccountWithFilter(self, accountId: str, roleFilters: Iterable[str]) -> list[str]:
        """Return the sorted users who hold at least one role and every listed role here."""
        required = _check_names(roleFilters, "roleFilters")
        result = []
        for user in super().getUsersForAccountWithFilter(accountId, []):  # blocks only remove users
            roles = self._role_set(user, accountId)
            if roles and required <= roles:
                result.append(user)
        return result

    def getAccountsWithRole(self, userId: str, role: str) -> list[str]:
        """Return the sorted accounts where the user holds the role, direct or inherited."""
        _check_name(userId, "userId")
        _check_name(role, "role")
        found: set[str] = set()
        stack = list(self._granted_on.get((userId, role), ()))
        while stack:
            account = stack.pop()
            if account not in found and role not in self._blocks_at(account, userId):
                found.add(account)
                stack.extend(self._accounts.children[account])
        return sorted(found)


class LiveRoleResolver(AccountSearchResolver):
    """Variant 6: a role resolver whose assignments and hierarchy can change."""

    def addRoleAssignment(self, userId: str, accountId: str, role: str) -> bool:
        """Return True when the assignment is new, and False when it already existed."""
        return self._store(userId, accountId, role)

    def removeRoleAssignment(self, userId: str, accountId: str, role: str) -> bool:
        """Return True when this direct assignment existed and was removed, else False."""
        _check_name(userId, "userId")
        _check_name(role, "role")
        self._accounts.require(accountId, "accountId")
        users = self._roles[accountId]
        if role not in users.get(userId, ()):
            return False
        users[userId].remove(role)
        if not users[userId]:
            del users[userId]  # a user without roles must not show up in Part 3
        granted_on = self._granted_on[(userId, role)]
        granted_on.remove(accountId)
        if not granted_on:
            del self._granted_on[(userId, role)]  # old pairs must not pile up in memory
        return True

    def moveAccount(self, accountId: str, newParentId: Optional[str]) -> None:
        """Move the account and everything below it. Raise ValueError if this makes a cycle."""
        tree = self._accounts
        tree.require(accountId, "accountId")
        if newParentId is not None:
            tree.require(newParentId, "parent")
            if accountId in tree.path_up(newParentId):
                raise ValueError("an account cannot move under itself or its descendant")
        old_parent = tree.parent[accountId]
        if old_parent is not None:
            tree.children[old_parent].remove(accountId)
        if newParentId is not None:
            tree.children[newParentId].add(accountId)
        tree.parent[accountId] = newParentId
