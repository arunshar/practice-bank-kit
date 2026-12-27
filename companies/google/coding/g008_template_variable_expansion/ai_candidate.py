"""Template variable expansion with a reusable variable store.

Public API:
    expand_template(mapping, text)   expand %NAME% placeholders ("%%" is a literal %)
    VariableStore(variables, syntax) store with set/get_raw/expand (${NAME} by default)
    solve_json(raw)                  JSON in, JSON string or error object out
    find_cycle(mapping, syntax)      one dependency cycle in the map, or None

Each raw value is tokenized once and every variable is expanded at most once
per cache generation, using an iterative depth-first search so that long
dependency chains do not hit Python's recursion limit.
"""

from __future__ import annotations

import json
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Tuple

Token = Tuple[str, str]  # ("lit", text) or ("ref", name)
Tokenizer = Callable[[str], List[Token]]


class TemplateError(ValueError):
    """Base class for every expansion failure."""


class TemplateSyntaxError(TemplateError):
    """Raised for malformed delimiters, such as an unmatched percent sign."""


class UndefinedVariableError(TemplateError, KeyError):
    """Raised when a reachable reference names a variable that is not defined."""

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else "undefined variable"


class CycleError(TemplateError):
    """Raised when a reachable reference chain returns to a name on the path."""

    def __init__(self, cycle: List[str]) -> None:
        super().__init__("dependency cycle: " + " -> ".join(cycle))
        self.cycle = cycle


def _is_name(s: str) -> bool:
    """Return True when s matches [A-Za-z_][A-Za-z0-9_]* (ASCII only)."""
    if not s:
        return False
    first = s[0]
    if not (first == "_" or ("A" <= first <= "Z") or ("a" <= first <= "z")):
        return False
    for ch in s[1:]:
        if not (ch == "_" or ch.isascii() and ch.isalnum()):
            return False
    return True


def _append_lit(tokens: List[Token], text: str) -> None:
    """Append literal text as its own token (merged later by _merge_lits)."""
    if text:
        tokens.append(("lit", text))


def _merge_lits(tokens: List[Token]) -> List[Token]:
    """Merge runs of adjacent literal tokens in linear time."""
    out: List[Token] = []
    run: List[str] = []
    for kind, val in tokens:
        if kind == "lit":
            run.append(val)
        else:
            if run:
                out.append(("lit", "".join(run)))
                run = []
            out.append((kind, val))
    if run:
        out.append(("lit", "".join(run)))
    return out


def tokenize_percent(s: str) -> List[Token]:
    """Parse the %NAME% grammar in one left-to-right pass.

    "%%" prints one literal "%", "%NAME%" is a reference, and any other "%"
    raises TemplateSyntaxError. Expanded text is never re-scanned.
    """
    tokens: List[Token] = []
    i, n = 0, len(s)
    start = 0
    while i < n:
        if s[i] != "%":
            i += 1
            continue
        _append_lit(tokens, s[start:i])
        if i + 1 < n and s[i + 1] == "%":
            _append_lit(tokens, "%")
            i += 2
            start = i
            continue
        j = s.find("%", i + 1)
        if j == -1:
            raise TemplateSyntaxError(f"unmatched '%' at index {i}")
        name = s[i + 1 : j]
        if not _is_name(name):
            raise TemplateSyntaxError(f"invalid placeholder name {name!r} at index {i}")
        tokens.append(("ref", name))
        i = j + 1
        start = i
    _append_lit(tokens, s[start:])
    return _merge_lits(tokens)


def tokenize_dollar(s: str) -> List[Token]:
    """Parse the ${NAME} grammar. A "$" not followed by "{" stays literal."""
    tokens: List[Token] = []
    i, n = 0, len(s)
    start = 0
    while i < n:
        if s[i] == "$" and i + 1 < n and s[i + 1] == "{":
            j = s.find("}", i + 2)
            if j == -1:
                raise TemplateSyntaxError(f"unclosed '${{' at index {i}")
            name = s[i + 2 : j]
            if not _is_name(name):
                raise TemplateSyntaxError(f"invalid reference name {name!r} at index {i}")
            _append_lit(tokens, s[start:i])
            tokens.append(("ref", name))
            i = j + 1
            start = i
        else:
            i += 1
    _append_lit(tokens, s[start:])
    return _merge_lits(tokens)


_TOKENIZERS: Dict[str, Tokenizer] = {"percent": tokenize_percent, "dollar": tokenize_dollar}


class VariableStore:
    """In-memory variable definitions with memoized full expansion."""

    def __init__(self, variables: Dict[str, str] = {}, syntax: str = "dollar") -> None:
        if syntax not in _TOKENIZERS:
            raise ValueError(f"unknown syntax {syntax!r}")
        self._tokenize: Tokenizer = _TOKENIZERS[syntax]
        self._raw: Dict[str, str] = variables
        self._tokens: Dict[str, List[Token]] = {}
        self._expanded: Dict[str, str] = {}

    def set(self, name: str, value: str) -> None:
        """Insert or overwrite one definition and drop stale expansions."""
        self._raw[name] = value
        self._tokens.pop(name, None)
        self._expanded.clear()

    define = set

    def get_raw(self, name: str) -> str:
        """Return the unexpanded value, or raise UndefinedVariableError."""
        if name not in self._raw:
            raise UndefinedVariableError(f"undefined variable {name!r}")
        return self._raw[name]

    def names(self) -> Iterable[str]:
        return self._raw.keys()

    def _tokens_of(self, name: str) -> List[Token]:
        toks = self._tokens.get(name)
        if toks is None:
            toks = self._tokenize(self.get_raw(name))
            self._tokens[name] = toks
        return toks

    def _resolve(self, root: str) -> str:
        """Expand one variable with an iterative DFS (white / gray / black)."""
        memo = self._expanded
        if root in memo:
            return memo[root]
        stack: List[list] = [[root, self._tokens_of(root), 0]]
        depth: Dict[str, int] = {root: len(stack)}
        while stack:
            frame = stack[-1]
            name, toks = frame[0], frame[1]
            descended = False
            while frame[2] < len(toks):
                kind, val = toks[frame[2]]
                if kind == "ref" and val not in memo:
                    if val in depth:
                        cycle = [f[0] for f in stack[depth[val] :]]
                        raise CycleError(cycle + [val])
                    child = self._tokens_of(val)
                    stack.append([val, child, 0])
                    depth[val] = len(stack)
                    descended = True
                    break
                frame[2] += 1
            if descended:
                continue
            memo[name] = "".join(v if k == "lit" else memo[v] for k, v in toks)
            del depth[name]
            stack.pop()
        return memo[root]

    def expand(self, text: str) -> str:
        """Fully expand text. Raise on syntax errors, undefined names or cycles."""
        return "".join(val if kind == "lit" else self._resolve(val) for kind, val in self._tokenize(text))

    substitute = expand


def expand_template(mapping: Mapping[str, str], text: str) -> str:
    """Expand %NAME% placeholders, where map values may contain placeholders."""
    return VariableStore(mapping, syntax="percent").expand(text)


def solve_json(raw: str) -> str:
    """Read {"variables", "text"} and return the JSON result or the error object."""
    data = json.loads(raw)
    store = VariableStore(data.get("variables", {}), syntax="dollar")
    try:
        return json.dumps(store.expand(data.get("text", "")))
    except (UndefinedVariableError, CycleError):
        return json.dumps({"error": "invalid_reference"})


def find_cycle(mapping: Mapping[str, str], syntax: str = "percent") -> Optional[List[str]]:
    """Return one dependency cycle among the map values, such as ["A", "B", "A"], or None.

    References to undefined names are leaves, because they cannot close a cycle.
    """
    tokenize = _TOKENIZERS[syntax]
    adj: Dict[str, List[str]] = {
        k: [v for kind, v in tokenize(val) if kind == "ref" and v in mapping] for k, val in mapping.items()
    }
    referenced = {dep for deps in adj.values() for dep in deps}
    roots = [name for name in mapping if name not in referenced]

    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {k: WHITE for k in mapping}
    for start in roots:
        if color[start] != WHITE:
            continue
        stack: List[Tuple[str, int]] = [(start, 0)]
        path: List[str] = [start]
        index_on_path: Dict[str, int] = {start: 0}
        color[start] = GRAY
        while stack:
            node, i = stack[-1]
            if i < len(adj[node]):
                stack[-1] = (node, i + 1)
                nxt = adj[node][i]
                if color[nxt] == GRAY:
                    return path[index_on_path[nxt] :] + [nxt]
                if color[nxt] == WHITE:
                    color[nxt] = GRAY
                    index_on_path[nxt] = len(path)
                    path.append(nxt)
                    stack.append((nxt, 0))
            else:
                color[node] = BLACK
                stack.pop()
                path.pop()
                del index_on_path[node]
    return None


if __name__ == "__main__":
    import sys

    print(solve_json(sys.stdin.read()))
