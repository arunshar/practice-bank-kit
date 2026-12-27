"""Deep equality of two structs or classes: base problem and variants."""
from __future__ import annotations

import math
from collections import deque
from enum import Enum
from types import BuiltinFunctionType, SimpleNamespace
from typing import Any, Callable, Iterable, Mapping, Optional

_SEQUENCES = (list, tuple, deque)
_SETS = (set, frozenset)
_CONTAINERS = _SEQUENCES + _SETS + (dict,)
_SCALARS = frozenset({type(None), bool, int, float, complex, str, bytes})

_NEW, _KNOWN, _CONFLICT = range(3)      # answers of the three "seen" helpers


# ---------- What kind of value is this? ----------

def _state_type(kind: type) -> Optional[type]:
    """The built-in type that hides state from us, such as date for a date subclass.

    A type written in C hides its state (datetime, functions, exceptions). Reading
    only its visible fields could call two different values equal.
    """
    for cls in kind.__mro__[:-1]:                       # skip `object`
        # SimpleNamespace is written in C too, but all its state is in its fields.
        if (cls is not SimpleNamespace
                and isinstance(vars(cls).get("__new__"), BuiltinFunctionType)):
            return cls
    return None


def _is_leaf(value: Any) -> bool:
    """True when the value has no parts to visit, so its own == decides."""
    kind = type(value)
    if kind in _SCALARS or isinstance(value, Enum):
        return True
    if isinstance(value, _CONTAINERS):
        return False
    state = _state_type(kind)
    if state is not None:
        return state is kind            # a user's subclass can add fields of its own
    return not any("__dict__" in vars(cls) or "__slots__" in vars(cls)
                   for cls in kind.__mro__[:-1])


def _values_equal(left: Any, right: Any, tolerance: float) -> bool:
    """Compare the values of two leaves, or the hidden state of two instances.

    Both have the same type. Fields that a user's subclass adds are not compared.
    """
    if left is right:
        return True
    if isinstance(left, float):
        a, b = float.__float__(left), float.__float__(right)
        # The == test also covers two equal infinities, whose difference is NaN.
        return a == b or abs(a - b) <= tolerance or (math.isnan(a) and math.isnan(b))
    if isinstance(left, complex):
        return (_values_equal(left.real, right.real, 0.0)
                and _values_equal(left.imag, right.imag, 0.0))
    state = _state_type(type(left))

    def same(a: Any, b: Any) -> bool:
        # The built-in type's own rule, so an __eq__ in a user's subclass is ignored.
        result = a == b if state is None else state.__eq__(a, b)
        return result is not NotImplemented and bool(result)

    # A value that differs from itself is a NaN, for example Decimal("NaN").
    return same(left, right) or not (same(left, left) or same(right, right))


# ---------- The direct parts of a value ----------

def _fields_of(value: Any) -> dict[str, Any]:
    """Instance fields from __dict__ and from every __slots__ in the class tree."""
    try:
        fields = dict(object.__getattribute__(value, "__dict__"))
    except AttributeError:
        fields = {}
    for cls in type(value).__mro__:
        slots = vars(cls).get("__slots__", ())
        for name in (slots,) if isinstance(slots, str) else slots:
            if name in ("__dict__", "__weakref__"):
                continue
            if name.startswith("__") and not name.endswith("__"):
                owner = cls.__name__.lstrip("_")
                name = f"_{owner}{name}" if owner else name     # private-name rule
            try:
                # The descriptor avoids a user-defined __getattr__.
                fields.setdefault(name, vars(cls)[name].__get__(value, cls))
            except AttributeError:
                pass                                    # the slot was never set
    return fields


def _key_token(key: Any) -> tuple:
    """A hashable stand-in for a key that also tells 1, 1.0 and True apart."""
    token: list[tuple] = []
    stack = [key]
    while stack:
        item = stack.pop()
        if isinstance(item, tuple):
            token.append((type(item), len(item)))       # length makes it unambiguous
            stack.extend(reversed(item))
        elif _is_leaf(item) or (not isinstance(item, _CONTAINERS)
                                and _state_type(type(item)) is not None):
            if item != item:
                raise ValueError("NaN is not supported as a dict key or set member")
            token.append((type(item), item))
        else:
            raise ValueError(f"unsupported dict key or set member: {type(item).__name__}")
    return tuple(token)


def _child_pairs(left: Any, right: Any, ignored: frozenset[str] = frozenset(),
                 tolerance: float = 0.0) -> Optional[list[tuple[str, Any, Any]]]:
    """Pair the direct parts of two non-leaf values of one type.

    Each entry is (path step, left part, right part). None means that the two
    values already differ here, by length, keys, members, field names or the
    state of a built-in base type.
    """
    pairs: list[tuple[str, Any, Any]] = []
    if isinstance(left, _CONTAINERS):
        if len(left) != len(right):
            return None
        if isinstance(left, _SEQUENCES):
            pairs = [(f"[{i}]", a, b) for i, (a, b) in enumerate(zip(left, right))]
        elif isinstance(left, _SETS):
            if {_key_token(m) for m in left} != {_key_token(m) for m in right}:
                return None
        else:
            by_token = {_key_token(k): v for k, v in right.items()}
            for key, value in left.items():
                token = _key_token(key)
                if token not in by_token:
                    return None
                pairs.append((f"[{key!r}]", value, by_token[token]))
    elif _state_type(type(left)) and not _values_equal(left, right, tolerance):
        return None
    left_fields, right_fields = _fields_of(left), _fields_of(right)
    if left_fields.keys() - ignored != right_fields.keys() - ignored:
        return None
    pairs.extend((f".{name}", value, right_fields[name])
                 for name, value in left_fields.items() if name not in ignored)
    return pairs


# ---------- Which pairs were already taken care of? ----------

class _Groups:
    """Union-find over object ids. Valid only when equality is transitive."""

    def __init__(self) -> None:
        self._parent: dict[int, int] = {}
        self._size: dict[int, int] = {}

    def _find(self, node: int) -> int:
        parent = self._parent
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def visit(self, left: Any, right: Any) -> int:
        a, b = self._find(id(left)), self._find(id(right))
        if a == b:
            return _KNOWN
        size_a, size_b = self._size.get(a, 1), self._size.get(b, 1)
        if size_a < size_b:
            a, b = b, a
        self._parent[b] = a
        self._size[a] = size_a + size_b
        return _NEW


class _Pairs:
    """Remembers exact pairs. Works for any rule, also a non-transitive one."""

    def __init__(self) -> None:
        self._seen: set[tuple[int, int]] = set()

    def visit(self, left: Any, right: Any) -> int:
        if left is right:
            return _KNOWN
        pair = (id(left), id(right))
        if pair in self._seen:
            return _KNOWN
        self._seen.add(pair)
        return _NEW


class _OneToOne:
    """Each left object may match one right object only, and the reverse."""

    def __init__(self) -> None:
        self._to_right: dict[int, int] = {}
        self._to_left: dict[int, int] = {}
        self._tuples: set[tuple[int, int]] = set()

    def visit(self, left: Any, right: Any) -> int:
        a, b = id(left), id(right)
        if isinstance(left, (tuple, frozenset)):        # sharing these is not visible
            if (a, b) in self._tuples:
                return _KNOWN
            self._tuples.add((a, b))
            return _NEW
        if a in self._to_right or b in self._to_left:
            # Both maps are filled together, so one lookup settles the match.
            return _KNOWN if self._to_right.get(a) == b else _CONFLICT
        self._to_right[a], self._to_left[b] = b, a
        return _NEW


# ---------- The walk ----------

def _find_difference(left: Any, right: Any, seen: Any,
                     ignored: frozenset[str] = frozenset(),
                     tolerance: float = 0.0,
                     rules: Mapping[type, Callable[[Any, Any], bool]] = {},
                     ) -> Optional[str]:
    """Return the path of one difference, or None when there is none."""
    # A path is a linked list (parent path, step), so extending it costs O(1).
    stack: list[tuple[Any, Any, Any]] = [(left, right, None)]
    # A list subclass may build new parts on each read. Python can give the id of a
    # freed part to another one, so keep every visited object alive until the end.
    alive: list[tuple[Any, Any]] = []
    while stack:
        a, b, path = stack.pop()
        if type(a) is not type(b):
            return _render(path)
        rule = rules.get(type(a))
        if rule is not None:
            if a is not b and not rule(a, b):
                return _render(path)
            continue
        if _is_leaf(a):
            if not _values_equal(a, b, tolerance):
                return _render(path)
            continue
        state = seen.visit(a, b)            # mark first, so that a cycle stops here
        if state == _KNOWN:
            continue
        alive.append((a, b))
        pairs = _child_pairs(a, b, ignored, tolerance) if state == _NEW else None
        if pairs is None:
            return _render(path)
        stack.extend((x, y, (path, step)) for step, x, y in reversed(pairs))
    return None


def _render(path: Any) -> str:
    steps = []
    while path is not None:
        path, step = path
        steps.append(step)
    return "root" + "".join(reversed(steps))


# ---------- Public functions ----------

def deep_equal(left: Any, right: Any) -> bool:
    """Return True when both values have the same type and equal contents."""
    return _find_difference(left, right, _Groups()) is None


def first_difference(left: Any, right: Any) -> Optional[str]:
    """Return None when deep_equal is True, else the path of one difference.

    The path starts with "root" and adds ".field", "[index]" or "[repr(key)]".
    """
    return _find_difference(left, right, _Groups())


def shallow_equal(left: Any, right: Any) -> bool:
    """Return True when the types match and all direct parts match.

    Simple parts match by value. Nested parts must be the same object.
    """
    if left is right:
        return True
    if type(left) is not type(right):
        return False
    if _is_leaf(left):
        return _values_equal(left, right, 0.0)
    pairs = _child_pairs(left, right)
    return pairs is not None and all(
        a is b or (type(a) is type(b) and _is_leaf(a) and _values_equal(a, b, 0.0))
        for _, a, b in pairs)


def deep_equal_with(left: Any, right: Any, *,
                    ignored_fields: Iterable[str] = (),
                    float_tolerance: float = 0.0,
                    rules: Optional[Mapping[type, Callable[[Any, Any], bool]]] = None,
                    ) -> bool:
    """Return the deep_equal answer under a changed contract.

    ignored_fields names instance fields to skip. Two floats match when they
    differ by at most float_tolerance. rules maps an exact type to a function
    that decides equality for two values of that type.
    Raise ValueError for a malformed option.
    """
    if isinstance(ignored_fields, (str, bytes)):
        raise ValueError("ignored_fields must be a collection of names, not one string")
    ignored = frozenset(ignored_fields)
    if not all(isinstance(name, str) for name in ignored):
        raise ValueError("every ignored field name must be a string")
    if (isinstance(float_tolerance, bool) or not isinstance(float_tolerance, (int, float))
            or not 0 <= float_tolerance < math.inf):
        raise ValueError("float_tolerance must be a finite number of at least 0")
    rules = dict(rules or {})
    if not all(isinstance(kind, type) and callable(rule) for kind, rule in rules.items()):
        raise ValueError("rules must map types to functions")
    # "Close enough" is not transitive, and a custom rule may not be either.
    seen = _Pairs() if float_tolerance or rules else _Groups()
    return _find_difference(left, right, seen, ignored, float_tolerance, rules) is None


def same_structure(left: Any, right: Any) -> bool:
    """Return True when deep_equal is True and references are shared alike.

    Two places on the left hold the same object exactly when the two matching
    places on the right do. Tuples and frozensets are exempt from this rule.
    """
    return _find_difference(left, right, _OneToOne()) is None
