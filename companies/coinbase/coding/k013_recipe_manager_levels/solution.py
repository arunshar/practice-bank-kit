"""k013: a recipe store with search, sorting, users and a version history."""
from __future__ import annotations

import re

MAX_NAME_LENGTH = 100
MAX_SIZE = 10**9
MAX_VERSIONS = 1000

# One part of a command: text in double quotes, or a run without spaces and quotes.
_PART = re.compile(r'\s*(?:"([^"]*)"|([^\s"]+))(?=\s|\Z)')
_NUMBER = re.compile(r"[0-9]+")


class RecipeError(ValueError):
    """The error for every call that fails."""


def _check_name(name: str) -> None:
    if not isinstance(name, str) or not 1 <= len(name) <= MAX_NAME_LENGTH:
        raise RecipeError(f"a name must have 1 to {MAX_NAME_LENGTH} characters")
    if '"' in name:
        raise RecipeError("a name must not contain a double quote")


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_size(size: int) -> None:
    if not _is_int(size) or not 0 <= size <= MAX_SIZE:
        raise RecipeError(f"a size must be a whole number from 0 to {MAX_SIZE}")


def _parse_number(text: str) -> int:
    # The pattern accepts only ASCII digits. str.isdigit would accept others.
    if not _NUMBER.fullmatch(text):
        raise RecipeError("a number must use only the digits 0 to 9")
    digits = text.lstrip("0") or "0"
    if len(digits) > 18:  # int() refuses very long text, so stop before it.
        raise RecipeError("the number is too large")
    return int(digits)


def _split_command(command: str) -> list[str]:
    if not isinstance(command, str):
        raise RecipeError("a command must be text")
    parts: list[str] = []
    at = 0
    while match := _PART.match(command, at):
        quoted, plain = match.groups()
        parts.append(plain if quoted is None else quoted)
        at = match.end()
    if command[at:].strip():
        raise RecipeError("the command has a misplaced quote")
    return parts


class RecipeSystem:
    """Recipes with a name and a size, plus users and a version history."""

    def __init__(self, rollback_adds_version: bool = False,
                 max_versions: int = MAX_VERSIONS) -> None:
        """Start empty. max_versions must be an int of at least 1, else RecipeError."""
        if not _is_int(max_versions) or max_versions < 1:
            raise RecipeError("max_versions must be at least 1")
        self._rollback_adds_version = rollback_adds_version
        self._max_versions = max_versions
        self._users: set[str] = set()
        self._history: list[tuple[int, str, str]] = []
        self._start_storage()

    # Storage. CompactRecipeSystem replaces only these four methods.
    # Here no dictionary is ever changed after it is stored as a version.

    def _start_storage(self) -> None:
        self._recipes: dict[str, int] = {}
        self._versions: list[dict[str, int]] = []  # Version v is at index v - 1.

    def _save_change(self, name: str, size: int | None) -> None:
        """Set the size, or delete the recipe when size is None, as a new version."""
        changed = dict(self._recipes)
        if size is None:
            del changed[name]
        else:
            changed[name] = size
        self._recipes = changed
        self._versions.append(changed)

    def _save_current(self) -> None:
        """Store the current recipes as a new version."""
        self._versions.append(self._recipes)

    def _load(self, version_id: int) -> None:
        # Sharing is safe, because _save_change always works on a fresh copy.
        self._recipes = self._versions[version_id - 1]

    # Shared checks.

    def _check_room(self) -> None:
        if len(self._history) >= self._max_versions:
            raise RecipeError("the version history is full")

    def _check_known(self, name: str) -> None:
        _check_name(name)
        if name not in self._recipes:
            raise RecipeError("recipe not found")

    def _record(self, action: str, target: str) -> int:
        version_id = len(self._history) + 1
        self._history.append((version_id, action, target))
        return version_id

    # Level 1.

    def add_recipe(self, name: str, size: int) -> int:
        """Create a recipe and return the new version ID."""
        _check_name(name)
        _check_size(size)
        if name in self._recipes:
            raise RecipeError("the recipe already exists")
        self._check_room()
        self._save_change(name, size)
        return self._record("ADD", name)

    def update_recipe(self, name: str, new_size: int) -> int:
        """Change the size of a recipe and return the new version ID."""
        self._check_known(name)
        _check_size(new_size)
        self._check_room()
        self._save_change(name, new_size)
        return self._record("UPDATE", name)

    def get_recipe(self, name: str) -> int:
        """Return the size of a recipe."""
        self._check_known(name)
        return self._recipes[name]

    def delete_recipe(self, name: str) -> int:
        """Remove a recipe and return the new version ID."""
        self._check_known(name)
        self._check_room()
        self._save_change(name, None)
        return self._record("DELETE", name)

    # Level 2.

    def search_recipes(self, keyword: str) -> list[str]:
        """Return the names that contain the keyword, ignoring case, in name order."""
        if not isinstance(keyword, str):
            raise RecipeError("a keyword must be text")
        wanted = keyword.casefold()
        return sorted(name for name in self._recipes if wanted in name.casefold())

    def list_recipes(self, sort_by: str) -> list[tuple[str, int]]:
        """Return all (name, size) pairs by "size" and then name, or by "name"."""
        if sort_by == "size":
            return sorted(self._recipes.items(), key=lambda item: (item[1], item[0]))
        if sort_by == "name":
            return sorted(self._recipes.items())
        raise RecipeError("recipes can be sorted by size or name")

    # Level 3.

    def add_user(self, user_name: str) -> None:
        """Register a user."""
        _check_name(user_name)
        if user_name in self._users:
            raise RecipeError("the user already exists")
        self._users.add(user_name)

    def list_users(self) -> list[str]:
        """Return all user names in name order."""
        return sorted(self._users)

    # Level 4.

    def rollback(self, version_id: int) -> int:
        """Bring back the recipes of a version and return the current version ID."""
        if not _is_int(version_id) or not 1 <= version_id <= len(self._history):
            raise RecipeError("version not found")
        if not self._rollback_adds_version:
            self._load(version_id)
            return version_id
        self._check_room()
        self._load(version_id)
        self._save_current()
        return self._record("ROLLBACK", str(version_id))

    def version_history(self) -> list[tuple[int, str, str]]:
        """Return (version ID, action, target) for each version, oldest first."""
        return list(self._history)

    # Text commands.

    def execute(self, command: str) -> str:
        """Run one text command and return its output line."""
        try:
            return self._dispatch(_split_command(command))
        except RecipeError as error:
            return f"ERROR: {error}"

    def _dispatch(self, parts: list[str]) -> str:
        match parts:
            case ["ADD", name, size]:
                return f"version {self.add_recipe(name, _parse_number(size))}"
            case ["UPDATE", name, size]:
                return f"version {self.update_recipe(name, _parse_number(size))}"
            case ["GET", name]:
                return str(self.get_recipe(name))
            case ["DELETE", name]:
                return f"version {self.delete_recipe(name)}"
            case ["SEARCH", keyword]:
                names = self.search_recipes(keyword)
                return ", ".join(f'"{name}"' for name in names) or "(none)"
            case ["LIST", "SORT", sort_by]:
                pairs = self.list_recipes(sort_by)
                return ", ".join(f'"{name}" {size}' for name, size in pairs) or "(none)"
            case ["ADDUSER", user_name]:
                self.add_user(user_name)
                return "user added"
            case ["ROLLBACK", version_id]:
                return f"version {self.rollback(_parse_number(version_id))}"
        raise RecipeError("unknown command or wrong number of parts")

    def run_commands(self, commands: list[str]) -> list[str]:
        """Run the commands in order and return one output line for each."""
        return [self.execute(command) for command in commands]


class CompactRecipeSystem(RecipeSystem):
    """The same contract as RecipeSystem, for a very large store.

    The extra memory for one new version must not grow with the number of recipes.
    """

    def __init__(self, rollback_adds_version: bool = False,
                 max_versions: int = MAX_VERSIONS) -> None:
        """Start empty, with the same options as RecipeSystem."""
        super().__init__(rollback_adds_version, max_versions)

    # Versions form a tree. Each one stores its parent and the single change that
    # leads from the parent to it. Version 0 is the empty store. A parent always
    # has a smaller ID than its child.

    def _start_storage(self) -> None:
        self._recipes = {}
        self._current = 0
        self._parents = [0]
        # (name, size before, size after), where None means that it is absent.
        self._changes: list[tuple[str, int | None, int | None] | None] = [None]

    def _set(self, name: str, size: int | None) -> None:
        if size is None:
            self._recipes.pop(name, None)
        else:
            self._recipes[name] = size

    def _add_node(self, change: tuple[str, int | None, int | None] | None) -> None:
        self._parents.append(self._current)
        self._changes.append(change)
        self._current = len(self._parents) - 1

    def _save_change(self, name: str, size: int | None) -> None:
        self._add_node((name, self._recipes.get(name), size))
        self._set(name, size)

    def _save_current(self) -> None:
        self._add_node(None)

    def _load(self, version_id: int) -> None:
        # Undo changes up to the common ancestor, then redo changes down to the goal.
        here, there = self._current, version_id
        redo: list[int] = []
        while here != there:
            if here > there:  # The larger ID cannot be an ancestor of the other one.
                change = self._changes[here]
                if change is not None:
                    self._set(change[0], change[1])
                here = self._parents[here]
            else:
                redo.append(there)
                there = self._parents[there]
        for node in reversed(redo):
            change = self._changes[node]
            if change is not None:
                self._set(change[0], change[2])
        self._current = version_id
