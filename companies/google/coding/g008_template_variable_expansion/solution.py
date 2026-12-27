"""g008: Template variable expansion with a class-based variable store.

The module offers four public entry points.

expand_template(mapping, text):
    The base problem. Placeholders look like %NAME%, "%%" prints one literal
    percent sign, and map values may hold placeholders of their own.

VariableStore(variables, syntax="dollar"):
    The class variant. It supports set, get_raw, expand, plus the aliases
    define and substitute. The default reference syntax is ${NAME}, and
    syntax="percent" switches it to %NAME%.

solve_json(raw):
    The JSON wrapper of the practice version. It reads {"variables", "text"}
    and returns the expanded text as a JSON string, or the error object.

find_cycle(mapping, syntax="percent"):
    The cycle-detection follow-up. It returns one dependency cycle among all
    map values as a list of names, or None when the map is acyclic.

The core idea: each raw value is parsed once into tokens, and a memoized
depth-first search with three visit states expands every name at most once.
The search is iterative, so a chain of 2000 variables cannot overflow the
Python call stack.
"""

from __future__ import annotations

import json
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Set, Tuple

# A token is ("lit", text) for literal text or ("ref", name) for a reference.
Token = Tuple[str, str]
Tokenizer = Callable[[str], List[Token]]


class TemplateError(ValueError):
    """Base class for every expansion failure."""


class TemplateSyntaxError(TemplateError):
    """Raised for malformed delimiters, such as an unmatched percent sign."""


class UndefinedVariableError(TemplateError, KeyError):
    """Raised when a reachable reference names a variable that is not defined."""

    def __str__(self) -> str:  # KeyError would otherwise print the repr.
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
    """Append literal text as its own token.

    Adjacent literal pieces are merged later by _merge_lits in one join.
    Merging here with string concatenation would copy the growing literal
    on every escape, which makes a run of "%%" escapes quadratic.
    """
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

    Grammar (agreed with the interviewer before coding):
      "%%"        is an escape and prints one literal "%".
      "%NAME%"    is a reference, where NAME matches [A-Za-z_][A-Za-z0-9_]*.
      any other   "%" (no closing "%", or an invalid name between the two
                  signs) raises TemplateSyntaxError.
    Expanded text is never re-scanned, so a value cannot build a new
    placeholder out of pieces.
    """
    tokens: List[Token] = []
    i, n = 0, len(s)
    start = 0  # Start of the pending literal run.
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
    """Parse the ${NAME} grammar in one left-to-right pass.

    "${NAME}" is a reference. A "$" that is not followed by "{" stays literal.
    "${" without a closing "}" or with an invalid name raises
    TemplateSyntaxError. The practice version promises valid syntax, so the
    error path is a safety net.
    """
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
    """In-memory store of raw variable definitions with full expansion.

    Expanded values are memoized. Any call to set clears the memo, so every
    expand call sees the latest definitions. Only names reachable from the
    expanded text are visited, so a cycle among unrelated names is ignored.
    """

    def __init__(self, variables: Optional[Mapping[str, str]] = None, syntax: str = "dollar") -> None:
        if syntax not in _TOKENIZERS:
            raise ValueError(f"unknown syntax {syntax!r}")
        self._tokenize: Tokenizer = _TOKENIZERS[syntax]
        self._raw: Dict[str, str] = dict(variables or {})
        self._tokens: Dict[str, List[Token]] = {}  # Parsed raw values.
        self._expanded: Dict[str, str] = {}  # Fully expanded values.

    # ----- mutation and lookup -------------------------------------------------
    def set(self, name: str, value: str) -> None:
        """Insert or overwrite one definition and invalidate the caches."""
        self._raw[name] = value
        self._tokens.pop(name, None)
        # Any expanded value may depend on name, so the simple safe choice is
        # to clear the whole memo. Each expand call stays linear in the work
        # it actually does.
        self._expanded.clear()

    define = set  # Alias used by the "define and substitute" phrasing.

    def get_raw(self, name: str) -> str:
        """Return the unexpanded value, or raise UndefinedVariableError."""
        if name not in self._raw:
            raise UndefinedVariableError(f"undefined variable {name!r}")
        return self._raw[name]

    def names(self) -> Iterable[str]:
        return self._raw.keys()

    # ----- expansion -----------------------------------------------------------
    def _tokens_of(self, name: str) -> List[Token]:
        toks = self._tokens.get(name)
        if toks is None:
            toks = self._tokenize(self.get_raw(name))
            self._tokens[name] = toks
        return toks

    def _resolve(self, root: str) -> str:
        """Expand one name with an iterative three-state DFS.

        White: not in on_path and not in the memo. Gray: in on_path.
        Black: in the memo. Meeting a gray name means a cycle.
        """
        memo = self._expanded
        if root in memo:
            return memo[root]
        # Each frame is [name, tokens, next token index].
        stack: List[list] = [[root, self._tokens_of(root), 0]]
        on_path: Dict[str, int] = {root: 0}  # name -> depth on the stack.
        while stack:
            frame = stack[-1]
            name, toks = frame[0], frame[1]
            pushed = False
            while frame[2] < len(toks):
                kind, val = toks[frame[2]]
                if kind == "ref" and val not in memo:
                    if val in on_path:
                        path = [f[0] for f in stack[on_path[val] :]]
                        raise CycleError(path + [val])
                    child = self._tokens_of(val)  # Raises if undefined.
                    on_path[val] = len(stack)
                    stack.append([val, child, 0])
                    pushed = True
                    break
                frame[2] += 1
            if pushed:
                continue
            memo[name] = "".join(v if k == "lit" else memo[v] for k, v in toks)
            del on_path[name]
            stack.pop()
        return memo[root]

    def expand(self, text: str) -> str:
        """Fully expand text. Raise on syntax errors, undefined names or cycles."""
        out: List[str] = []
        for kind, val in self._tokenize(text):
            out.append(val if kind == "lit" else self._resolve(val))
        return "".join(out)

    substitute = expand  # Alias for the "substitute" phrasing.


def expand_template(mapping: Mapping[str, str], text: str) -> str:
    """Base problem: expand %NAME% placeholders, with values that nest."""
    return VariableStore(mapping, syntax="percent").expand(text)


def solve_json(raw: str) -> str:
    """Practice-page wrapper: JSON in, JSON string or error object out."""
    data = json.loads(raw)
    store = VariableStore(data.get("variables", {}), syntax="dollar")
    try:
        return json.dumps(store.expand(data.get("text", "")))
    except (UndefinedVariableError, CycleError):
        return json.dumps({"error": "invalid_reference"})


def find_cycle(mapping: Mapping[str, str], syntax: str = "percent") -> Optional[List[str]]:
    """Follow-up: return one cycle among ALL map values, or None.

    Unlike expand, this checks every definition, reachable or not. References
    to undefined names are treated as leaves, because they cannot close a
    cycle. The result lists the names in order and repeats the first name at
    the end, for example ["A", "B", "A"].
    """
    tokenize = _TOKENIZERS[syntax]
    adj: Dict[str, List[str]] = {
        k: [v for kind, v in tokenize(val) if kind == "ref" and v in mapping] for k, val in mapping.items()
    }
    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {k: WHITE for k in mapping}
    for start in mapping:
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
