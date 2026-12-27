"""Generate a blank exercise.py from solution.py.

The blank keeps what a reader needs to start: public signatures, input types, and
constants that the question or the tests name. It removes what would show the
approach: function bodies, docstrings, comments, helpers, unused imports,
decorators such as ``lru_cache``, and base classes such as ``OrderedDict``. A helper
is a function, method or class that neither the tests nor the question names.

The generator works on the syntax tree and never runs the solution.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from practicebank.bank import Question

_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_CODE = re.compile(r"```.*?```|`[^`\n]+`", re.DOTALL)
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
# A class with only these methods stores data and holds no algorithm.
_PLUMBING = {"__init__", "__post_init__", "__repr__", "__str__", "__eq__", "__hash__"}
_DATA_BASES = {"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag", "NamedTuple", "TypedDict", "Protocol"}
_INTERFACE_BASES = _DATA_BASES | {"ABC", "Generic"}
# These decorators change how a caller uses a function. Any other one could name the technique.
_INTERFACE_DECORATORS = {
    "property", "cached_property", "staticmethod", "classmethod", "abstractmethod",
    "contextmanager", "asynccontextmanager", "setter", "getter", "deleter",
}  # fmt: skip


@dataclass(frozen=True)
class Mentions:
    """Names of solution.py that the reader already sees in the tests and the question."""

    names: frozenset[str]
    members: frozenset[str]

    def __contains__(self, name: object) -> bool:
        return name in self.names


def _is_dunder(name: str) -> bool:
    return name.startswith("__") and name.endswith("__")


def find_mentions(test_src: str | Iterable[str], question_src: str) -> Mentions:
    """Collect names that the tests import or read, and names in code spans of question.md.

    `test_src` is the text of one test file, or the texts of several."""
    names: set[str] = set()
    members: set[str] = set()
    for source in [test_src] if isinstance(test_src, str) else test_src:
        tree = ast.parse(source)
        aliases = {"solution"}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "solution":
                names |= {alias.name for alias in node.names}
            elif isinstance(node, ast.Import):
                aliases |= {a.asname for a in node.names if a.name == "solution" and a.asname}
        members |= {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        names |= {
            n.attr
            for n in ast.walk(tree)
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in aliases
        }
    shown = {word for span in _CODE.findall(question_src) for word in _WORD.findall(span)}
    return Mentions(frozenset(names | shown), frozenset(members | shown))


def bound_names(node: ast.stmt) -> set[str]:
    """Names that a module-level or class-level statement defines."""
    if isinstance(node, _DEFINITIONS):
        return {node.name}
    if isinstance(node, ast.Assign):
        return {n.id for t in node.targets for n in ast.walk(t) if isinstance(n, ast.Name)}
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return {node.target.id}
    if type(node).__name__ == "TypeAlias":  # the `type X = ...` statement of Python 3.12
        return {node.name.id}  # type: ignore[attr-defined]
    return set()


def used_names(node: ast.AST) -> set[str]:
    """Names that a node refers to, including names inside string annotations."""
    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    for child in ast.walk(node):
        for field in ("annotation", "returns"):
            annotation = getattr(child, field, None)
            if isinstance(annotation, ast.AST):
                for part in ast.walk(annotation):
                    if isinstance(part, ast.Constant) and isinstance(part.value, str):
                        names |= set(_WORD.findall(part.value))
    return names


def make_blank(
    solution_src: str,
    test_src: str | Iterable[str],
    question_src: str = "",
    question_id: str = "",
    keep: Iterable[str] = (),
) -> str:
    """Return the text of the blank exercise. Names in `keep` stay complete."""
    tree = ast.parse(solution_src)
    mentions = find_mentions(test_src, question_src)
    complete = _with_dependencies(tree, set(keep))

    nodes = []
    for node in tree.body:
        if isinstance(node, _DEFINITIONS) and node.name not in complete:
            nodes.append(_blank_definition(node, mentions))
        elif bound_names(node) - {"__all__"}:
            nodes.append(node)
    nodes = _reachable(nodes, set(mentions.names) | complete)

    used = set().union(*(used_names(node) for node in nodes))
    blocks = [ast.unparse(node) for node in nodes]
    imports = [ast.unparse(node) for node in _needed_imports(tree, used)]
    parts = [_header(question_src, question_id)]
    if imports:
        parts.append("\n".join(imports))
    return "\n\n".join(parts) + "\n\n\n" + "\n\n\n".join(blocks) + "\n"


def blank_for(question: Question) -> str:
    """Return the blank exercise for a coding question on disk."""
    return make_blank(
        question.read("solution.py"),
        _test_sources(question),
        question.read("question.md"),
        question.id,
        question.keep(),
    )


def _test_sources(question: Question) -> list[str]:
    return [path.read_text(encoding="utf-8") for path in question.test_files() if path.is_file()]


def leaked_names(question: Question) -> list[str]:
    """Helper names of solution.py that the blank shows but the reader has not been given.

    The generator drops helpers, yet one can stay when a kept signature or an input type
    needs it. The gates report such a name so that the author can fix the solution."""
    tree = ast.parse(question.read("solution.py"))
    mentions = find_mentions(_test_sources(question), question.read("question.md"))
    given = _with_dependencies(tree, question.keep())
    helpers = {
        node.name
        for node in tree.body
        if isinstance(node, _DEFINITIONS)
        and node.name not in mentions
        and node.name not in given
        and (node.name.startswith("_") or isinstance(node, _FUNCTIONS))
    }
    methods: set[str] = set()
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef) and cls.name not in given:
            methods |= {
                item.name
                for item in cls.body
                if isinstance(item, _DEFINITIONS)
                and not _is_dunder(item.name)
                and item.name not in mentions.members | mentions.names
            }
    blank = ast.parse(blank_for(question))
    defined = {node.name for node in ast.walk(blank) if isinstance(node, _DEFINITIONS)}
    return sorted((helpers & (defined | used_names(blank))) | (methods & defined))


def _with_dependencies(tree: ast.Module, keep: set[str]) -> set[str]:
    """Add every module-level name that the kept code reads, because it must also be complete."""
    binders: dict[str, list[ast.stmt]] = {}
    for node in tree.body:
        for name in bound_names(node):
            binders.setdefault(name, []).append(node)
    complete: set[str] = set()
    todo = list(keep)
    while todo:
        name = todo.pop()
        if name in binders and name not in complete:
            complete.add(name)
            for node in binders[name]:
                todo += _loaded_names(node)
    return complete


def _loaded_names(node: ast.AST) -> set[str]:
    """Outside names that a node reads when it runs. Annotations and local names do not count."""
    if isinstance(node, ast.ClassDef):
        parts: list[ast.AST] = [*node.bases, *node.decorator_list, *node.body]
        return set().union(*(_loaded_names(part) for part in parts))
    names: set[str] = set()
    local: set[str] = set()
    for child in _walk_runtime(node):
        if isinstance(child, ast.Name):
            (names if isinstance(child.ctx, ast.Load) else local).add(child.id)
        elif isinstance(child, ast.arg):
            local.add(child.arg)
    return names - local if isinstance(node, _FUNCTIONS) else names


def _walk_runtime(node: ast.AST) -> Iterator[ast.AST]:
    todo = [node]
    while todo:
        current = todo.pop()
        yield current
        for field, value in ast.iter_fields(current):
            if field not in ("annotation", "returns"):
                children = value if isinstance(value, list) else [value]
                todo += [child for child in children if isinstance(child, ast.AST)]


def _reachable(nodes: list[ast.stmt], seeds: set[str]) -> list[ast.stmt]:
    """Keep the nodes that define a seed name, and the nodes that those nodes refer to."""
    wanted: set[str] = set()
    todo = list(seeds)
    while todo:
        name = todo.pop()
        if name not in wanted:
            wanted.add(name)
            for node in nodes:
                if name in bound_names(node):
                    todo += used_names(node)
    return [node for node in nodes if bound_names(node) & wanted]


def _needed_imports(tree: ast.Module, used: set[str]) -> list[ast.stmt]:
    kept: list[ast.stmt] = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            kept.append(node)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            node.names = [a for a in node.names if (a.asname or a.name).split(".")[0] in used]
            if node.names:
                kept.append(node)
    return kept


def _header(question_src: str, question_id: str) -> str:
    title = next((line[2:].strip() for line in question_src.splitlines() if line.startswith("# ")), "")
    title = title.replace("\\", "").replace('"""', "") or question_id or "practice question"
    return (
        f'"""Blank exercise: {title}\n\n'
        "Read question.md in this folder first, then write the bodies below.\n"
        f"Run the tests:   practicebank test {question_id} --target exercise\n"
        f"Start again:     practicebank blank {question_id} --force\n"
        '"""'
    )


def _blank_definition(node: ast.stmt, mentions: Mentions) -> ast.stmt:
    if isinstance(node, _FUNCTIONS):
        return _stub(node)
    assert isinstance(node, ast.ClassDef)
    return _blank_class(node, mentions)


def _last_name(node: ast.expr) -> str:
    """Return ``setter`` for ``@size.setter`` and ``dataclass`` for ``@dataclass(frozen=True)``."""
    if isinstance(node, (ast.Call, ast.Subscript)):
        return _last_name(node.func if isinstance(node, ast.Call) else node.value)
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else ""


def _stub(node: ast.FunctionDef | ast.AsyncFunctionDef) -> ast.stmt:
    node.decorator_list = [d for d in node.decorator_list if _last_name(d) in _INTERFACE_DECORATORS]
    node.body = ast.parse('raise NotImplementedError("write this")').body
    return node


def _is_docstring(node: ast.stmt) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)


def _only_stores(method: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """True when an __init__ only copies parameters and constants onto the object."""
    params = {a.arg for a in ast.walk(method.args) if isinstance(a, ast.arg)}
    for item in method.body:
        if _is_docstring(item):
            continue
        if not isinstance(item, (ast.Assign, ast.AnnAssign)):
            return False
        value = item.value
        if not (isinstance(value, ast.Constant) or (isinstance(value, ast.Name) and value.id in params)):
            return False
    return True


def _is_data_class(node: ast.ClassDef) -> bool:
    """True for a type that the tests build as input: a dataclass, an enum, an exception or a record."""
    methods = [item for item in node.body if isinstance(item, _FUNCTIONS)]
    bases = {_last_name(base) for base in node.bases}
    if "Protocol" in bases:
        return True
    if any(method.name not in _PLUMBING for method in methods):
        return False
    if any(_last_name(d) == "dataclass" for d in node.decorator_list) or bases & _DATA_BASES:
        return True
    if any(base.endswith(("Error", "Exception")) for base in bases):
        return True
    if bases or not methods:
        return not bases
    return all(_only_stores(m) for m in methods if m.name == "__init__")


def _blank_class(node: ast.ClassDef, mentions: Mentions) -> ast.ClassDef:
    if _is_data_class(node):
        body = [item for item in node.body if not _is_docstring(item)]
        for item in body:
            if isinstance(item, _FUNCTIONS) and len(item.body) > 1 and _is_docstring(item.body[0]):
                del item.body[0]
    else:
        is_record = any(_last_name(d) == "dataclass" for d in node.decorator_list)
        body = []
        for item in node.body:
            if isinstance(item, _DEFINITIONS):
                if _is_dunder(item.name) or item.name in mentions.members:
                    body.append(_blank_definition(item, mentions))
            elif bound_names(item) & mentions.members or (is_record and bound_names(item)):
                body.append(item)  # the fields of a dataclass are the parameters of its constructor
        node.bases = [b for b in node.bases if _shows_no_approach(b, mentions)]
        node.keywords = []
        node.decorator_list = [d for d in node.decorator_list if _last_name(d) == "dataclass"]
    node.body = body or [ast.Pass()]
    return node


def _shows_no_approach(base: ast.expr, mentions: Mentions) -> bool:
    name = _last_name(base)
    return name in _INTERFACE_BASES or name in mentions or name.endswith(("Error", "Exception"))
