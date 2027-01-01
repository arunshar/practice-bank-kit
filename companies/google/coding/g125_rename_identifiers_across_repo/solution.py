"""g125: snake_case to camelCase, and a small model of a safe repository-wide rename.

The repository model works on Python source files and needs Python 3.12 or later.
"""

from __future__ import annotations

import ast
import functools
import io
import re
import tokenize
import warnings
from collections import Counter
from collections.abc import Callable, Collection, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

_SNAKE = re.compile(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*")
_WORD = re.compile(r"[A-Za-z0-9_]+")


def to_camel_case(name: str) -> str:
    """Return the camelCase form of a valid snake_case name.

    Raise ValueError for any other name, such as one with a leading,
    trailing or doubled underscore.
    """
    if not isinstance(name, str) or not _SNAKE.fullmatch(name):
        raise ValueError(f"not a snake_case name: {name!r}")
    first, *rest = name.split("_")
    # Only the first character of a word changes. A digit has no capital form.
    return first + "".join(word[0].upper() + word[1:] for word in rest)


@dataclass(frozen=True)
class RenamePlan:
    """What to rename, and why the other snake_case names stay."""

    renames: dict[str, str]  # old name -> new name
    kept: dict[str, str]  # old name -> reason


def _is_candidate(name: str) -> bool:
    return "_" in name and _SNAKE.fullmatch(name) is not None


def _module_path(path: str) -> list[str]:
    """Return the dotted module name of a .py file, as a list of its parts."""
    parts = path.removesuffix(".py").split("/")
    return parts[:-1] if parts[-1] == "__init__" else parts


# For each kind of syntax node, the fields that hold an identifier, and the
# role of that identifier: "bind" defines it, "use" reads it, and "owner"
# means that another object owns it, as in record.user_id or f(user_id=3).
_FIELDS: dict[str, list[tuple[str, str]]] = {
    "FunctionDef": [("name", "bind")],
    "AsyncFunctionDef": [("name", "bind")],
    "ClassDef": [("name", "bind")],
    "arg": [("arg", "bind")],
    "ExceptHandler": [("name", "bind")],
    "MatchAs": [("name", "bind")],
    "MatchStar": [("name", "bind")],
    "MatchMapping": [("rest", "bind")],
    "TypeVar": [("name", "bind")],
    "ParamSpec": [("name", "bind")],
    "TypeVarTuple": [("name", "bind")],
    "Global": [("names", "use")],
    "Nonlocal": [("names", "use")],
    "Attribute": [("attr", "owner")],
    "keyword": [("arg", "owner")],
    "MatchClass": [("kwd_attrs", "owner")],
}


def _identifiers(tree: ast.AST) -> Iterator[tuple[str, str]]:
    """Yield (identifier, role) for every identifier except those in imports."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            yield node.id, "use" if isinstance(node.ctx, ast.Load) else "bind"
        for field, role in _FIELDS.get(type(node).__name__, ()):
            value = getattr(node, field)
            for name in value if isinstance(value, list) else [value]:
                if name is not None:
                    yield name, role


class _Survey:
    """Everything that the plan needs to know about the files."""

    def __init__(self, files: Mapping[str, str], public: Collection[str]) -> None:
        self.names: set[str] = set()  # every identifier in every .py file
        self.text: set[str] = set()  # every word in a string or in another file
        self.public: set[str] = set(public)
        self.modules: set[str] = set()
        self.outside: set[str] = set()
        self.owned: set[str] = set()
        self._listed = frozenset(public)
        self._bound_in: dict[str, set[str]] = {}  # module -> names it defines
        self._links: list[tuple[str, str]] = []  # (module of ours, imported name)

        paths = [path for path in files if path.endswith(".py")]
        known: set[str] = set()
        for path in paths:
            parts = _module_path(path)
            self.modules.update(parts)
            known.update(".".join(parts[:i]) for i in range(1, len(parts) + 1))
        for path, source in files.items():
            if path.endswith(".py"):
                self._read(path, ast.parse(source, filename=path), known)
            else:
                self.text.update(_WORD.findall(source))
        for module, name in self._links:
            # Our module may pass on a name that it does not define itself.
            if name not in self._bound_in.get(module, ()) and f"{module}.{name}" not in known:
                self.outside.add(name)

    def _read(self, path: str, tree: ast.Module, known: set[str]) -> None:
        bound: set[str] = set()
        used: set[str] = set()
        star = False
        for name, role in _identifiers(tree):
            self.names.add(name)
            {"bind": bound, "use": used, "owner": self.owned}[role].add(name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self._read_alias(alias, alias.name in known, bound)
            elif isinstance(node, ast.ImportFrom):
                module = _source_module(path, node)
                ours = module in known
                if node.module:
                    self.names.update(node.module.split("."))
                    if not ours:
                        self.outside.update(node.module.split("."))
                for alias in node.names:
                    if alias.name == "*":
                        star = star or not ours
                        continue
                    self._read_alias(alias, ours, bound)
                    if ours:
                        self._links.append((module, alias.name))
            elif isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
                value = node.value
                text = value if isinstance(value, str) else value.decode("latin-1")
                self.text.update(_WORD.findall(text))
            elif type(node).__name__ == "Interpolation":
                # A t-string (Python 3.14) keeps the text of its expressions.
                self.text.update(_WORD.findall(node.str))
            elif isinstance(node, ast.ClassDef):
                # Methods and class attributes are reached through an object.
                self.owned.update(_class_names(node))
                if node.name in self._listed:
                    for item in node.body:
                        self.public.update(_keyword_names(item))
            elif getattr(node, "name", None) in self._listed:
                self.public.update(_keyword_names(node))
        # A name that this file reads but never defines comes from elsewhere.
        # After a star import from outside, any name that it reads may.
        self.outside |= used if star else used - bound
        self._bound_in[".".join(_module_path(path))] = bound

    def _read_alias(self, alias: ast.alias, ours: bool, bound: set[str]) -> None:
        parts = alias.name.split(".")
        self.names.update(parts)
        if alias.asname:
            self.names.add(alias.asname)
        bound.add(alias.asname or parts[0])
        if not ours:
            self.outside.update(parts)


def _source_module(path: str, node: ast.ImportFrom) -> str:
    """Return the dotted name of the module that a from-import reads."""
    # One dot means the package of this file, and two dots mean its parent.
    package = path.split("/")[:-1]
    base = package[: len(package) - node.level + 1] if node.level else []
    return ".".join(base + ([node.module] if node.module else []))


def _keyword_names(node: ast.AST) -> set[str]:
    """Return the parameters of a function that a caller may pass by name."""
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return set()
    return {arg.arg for arg in node.args.args + node.args.kwonlyargs}


def _class_names(node: ast.ClassDef) -> set[str]:
    """Return the names that a class body defines directly."""
    found: set[str] = set()
    todo: list[ast.AST] = list(node.body)
    while todo:
        item = todo.pop()
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.add(item.name)
            continue  # the inside of a method has its own names
        if isinstance(item, ast.Lambda):
            continue
        if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store):
            found.add(item.id)
        elif isinstance(item, ast.alias):
            found.add(item.asname or item.name.split(".")[0])
        todo.extend(ast.iter_child_nodes(item))
    return found


def plan_renames(files: Mapping[str, str], public: Collection[str] = ()) -> RenamePlan:
    """Return the names to change in these files, and the reason for each other one.

    files maps a path to its text. public lists names that code outside these
    files relies on. Raise SyntaxError for a .py file that does not parse.
    """
    survey = _Survey(files, public)
    checks = [
        ("public", survey.public),
        ("module", survey.modules),
        ("outside", survey.outside),
        ("owner", survey.owned),
        ("text", survey.text),
    ]
    kept: dict[str, str] = {}
    renames: dict[str, str] = {}
    for name in sorted(filter(_is_candidate, survey.names)):
        reason = next((label for label, group in checks if name in group), None)
        if reason:
            kept[name] = reason
        else:
            renames[name] = to_camel_case(name)
    # A new name must not exist yet, and two old names must not share it.
    shared = Counter(renames.values())
    taken = survey.names | survey.modules
    for name, new in list(renames.items()):
        if shared[new] > 1 or new in taken:
            kept[name] = "clash"
            del renames[name]
    return RenamePlan(renames, dict(sorted(kept.items())))


def apply_renames(files: Mapping[str, str], renames: Mapping[str, str]) -> dict[str, str]:
    """Return the files with these identifiers changed.

    Strings, comments, spacing and files that do not end in .py stay the same.
    """
    return {
        path: _rewrite(source, renames) if path.endswith(".py") else source
        for path, source in files.items()
    }


def _rewrite(source: str, renames: Mapping[str, str]) -> str:
    line_starts = [0]
    for line in source.split("\n"):
        line_starts.append(line_starts[-1] + len(line) + 1)
    pieces = []
    copied = 0  # source[:copied] is already in pieces
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.NAME and token.string in renames:
            row, column = token.start
            start = line_starts[row - 1] + column
            pieces += [source[copied:start], renames[token.string]]
            copied = start + len(token.string)
    return "".join(pieces) + source[copied:]


def differs_only_by(
    before: Mapping[str, str], after: Mapping[str, str], renames: Mapping[str, str]
) -> bool:
    """Return True if the files are the same programs apart from these renames.

    Return False too if two names would become one. Spacing and comments in
    .py files are not compared. Other files must be equal.
    """
    if before.keys() != after.keys():
        return False
    names: set[str] = set()
    for path, source in before.items():
        if not path.endswith(".py"):
            if source != after[path]:
                return False
            continue
        old, new = ast.parse(source, filename=path), ast.parse(after[path], filename=path)
        names.update(_rename_tree(old, renames))
        if ast.dump(old) != ast.dump(new):
            return False
    new_names = [renames.get(name, name) for name in names]
    return len(set(new_names)) == len(names)


def _rename_tree(tree: ast.AST, renames: Mapping[str, str]) -> set[str]:
    """Rename identifiers inside a syntax tree, and return the old identifiers."""
    seen: set[str] = set()

    def change(name: str) -> str:
        seen.add(name)
        return renames.get(name, name)

    def change_dotted(name: str) -> str:
        return ".".join(change(part) for part in name.split("."))

    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            node.id = change(node.id)
        elif isinstance(node, ast.alias):
            node.name = change_dotted(node.name)
            node.asname = change(node.asname) if node.asname else None
        elif isinstance(node, ast.ImportFrom) and node.module:
            node.module = change_dotted(node.module)
        for field, _ in _FIELDS.get(type(node).__name__, ()):
            value = getattr(node, field)
            if isinstance(value, list):
                setattr(node, field, [change(name) for name in value])
            elif value is not None:
                setattr(node, field, change(value))
    return seen


def old_name_for(function: Callable[..., Any], old_name: str) -> Callable[..., Any]:
    """Return a function that warns about old_name and then calls function."""

    @functools.wraps(function)
    def forward(*args: Any, **kwargs: Any) -> Any:
        warnings.warn(
            f"{old_name} is now {function.__name__}", DeprecationWarning, stacklevel=2
        )
        return function(*args, **kwargs)

    forward.__name__ = old_name
    return forward
