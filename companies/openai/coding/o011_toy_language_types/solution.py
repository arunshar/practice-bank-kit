"""o011: a type system for a toy language, with generic inference at a call.

Main problem: Node, Function and get_return_type, with the interface that the source reports.

The rest is the bank's own practice version, with one class per kind of type:
Practice base: infer_return.
Variant 1: format_type, parse_type and infer_return_text (types written as text).
Variant 2: function types nested inside other types (the same functions handle them).
Variant 3: infer_return_open (the arguments may contain the caller's own generics).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

PRIMITIVES = ("bool", "char", "float", "int", "str")


# ---------------------------------------------------------------------------
# Main problem, Part 1: types and their text
# ---------------------------------------------------------------------------
# The methods and helpers below recurse once or twice per nesting level. They handle the 200
# levels that question.md allows, and much deeper types reach Python's recursion limit.

class ConflictError(TypeError):
    """One generic stands for two different types in the same call."""


class Node:
    """One type: a name such as int or T1, or a tuple of other nodes.

    base is the name, or None for a tuple. children is the list of items, or None for a name.
    """

    def __init__(self, node_type: str | list[Node]) -> None:
        """Raise ValueError for a name that is not an identifier and for a list with a non-Node."""
        self.base: str | None = None
        self.children: list[Node] | None = None
        if isinstance(node_type, str):
            if not node_type.isidentifier():
                raise ValueError(f"bad type name {node_type!r}")
            self.base = node_type
        elif isinstance(node_type, list) and all(isinstance(c, Node) for c in node_type):
            self.children = list(node_type)
        else:
            raise ValueError("a node holds a name or a list of nodes")

    def to_str(self, comma: str = ",") -> str:
        """Return the name, or the items between square brackets with comma between them."""
        if self.children is None:
            return self.base
        return "[" + comma.join([child.to_str(comma) for child in self.children]) + "]"

    def __str__(self) -> str:
        return self.to_str()

    def __repr__(self) -> str:
        return f"Node({self})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Node) and str(self) == str(other)

    def clone(self) -> Node:
        """Return an equal node that shares no Node object with this one."""
        if self.children is None:
            return Node(self.base)
        return Node([child.clone() for child in self.children])


class Function:
    """A signature: a list of parameter nodes and one output node."""

    def __init__(self, parameters: list[Node], output_type: Node) -> None:
        """Raise ValueError when a parameter or the output is not a Node."""
        if not all(isinstance(node, Node) for node in (*parameters, output_type)):
            raise ValueError("every parameter and the output must be a Node")
        self.parameters = list(parameters)
        self.output_type = output_type

    def to_str(self, comma: str = ",") -> str:
        """Return text such as (T1,int) -> T1, with comma between the parameters and the items."""
        parameters = comma.join([node.to_str(comma) for node in self.parameters])
        return f"({parameters}) -> {self.output_type.to_str(comma)}"

    def __str__(self) -> str:
        return self.to_str()


# ---------------------------------------------------------------------------
# Main problem, Part 2: the type of a call
# ---------------------------------------------------------------------------

def is_generic_type(node: Node) -> bool:
    """Return True when the node is a generic or has a generic anywhere inside it."""
    if node.children is None:
        return node.base not in PRIMITIVES
    return any(is_generic_type(child) for child in node.children)


def bind_generics(func_param: Node, actual_param: Node, binding_map: dict[str, Node]) -> None:
    """Match one parameter with its concrete type, and add each new generic to binding_map.

    Raise ConflictError when a generic already stands for another type, and TypeError when the
    two types cannot match.
    """
    if func_param.children is None and func_param.base not in PRIMITIVES:
        # This case comes first, so a generic is never compared like a primitive.
        bound = binding_map.setdefault(func_param.base, actual_param)
        if bound != actual_param:
            raise ConflictError(f"{func_param.base} cannot be both {bound} and {actual_param}")
        return
    if func_param.children is None or actual_param.children is None:
        if func_param.base == actual_param.base:  # two equal primitives
            return
    elif len(func_param.children) == len(actual_param.children):
        for expected, actual in zip(func_param.children, actual_param.children):
            bind_generics(expected, actual, binding_map)
        return
    raise TypeError(f"expected {func_param} but received {actual_param}")


def substitute_generics(node: Node, binding_map: dict[str, Node]) -> Node:
    """Return a new node in which each generic is replaced by a copy of its type.

    The result shares no Node object with node or with binding_map. Raise TypeError when
    binding_map has no entry for a generic.
    """
    if node.children is not None:
        return Node([substitute_generics(child, binding_map) for child in node.children])
    if node.base in PRIMITIVES:
        return node.clone()
    if node.base not in binding_map:
        raise TypeError(f"the parameters do not determine {node.base}")
    return binding_map[node.base].clone()


def get_return_type(parameters: list[Node], function: Function) -> Node:
    """Return the concrete type of calling function with parameters of these concrete types.

    Raise TypeError when the number of parameters is wrong, when a type does not match, or when
    the output uses a generic that no parameter determines. Raise its subclass ConflictError
    when one generic would stand for two types. Raise ValueError when a given parameter
    contains a generic.
    """
    if len(parameters) != len(function.parameters):
        raise TypeError(f"expected {len(function.parameters)} parameters, got {len(parameters)}")
    if any(is_generic_type(node) for node in parameters):
        raise ValueError("the actual parameters must be concrete")
    binding_map: dict[str, Node] = {}
    for position, (expected, actual) in enumerate(zip(function.parameters, parameters), start=1):
        try:
            bind_generics(expected, actual, binding_map)
        except TypeError as error:
            raise type(error)(f"parameter {position}: {error}") from None
    return substitute_generics(function.output_type, binding_map)


# ===========================================================================
# The bank's own practice version, with one class per kind of type
# ===========================================================================
MAX_DEPTH = 200  # deepest type allowed, where a primitive or a generic has depth 1


class InferenceError(ValueError):
    """The call does not type check."""


class Type:
    """Common parent of the four kinds of type."""

    depth: int = 1


@dataclass(frozen=True)
class Primitive(Type):
    """A built-in type, named by one entry of PRIMITIVES."""

    name: str

    def __post_init__(self) -> None:
        if self.name not in PRIMITIVES:
            raise ValueError(f"unknown primitive {self.name!r}")


@dataclass(frozen=True)
class Generic(Type):
    """A type parameter such as T1: the letter T, then a positive number with no leading zero."""

    name: str

    def __post_init__(self) -> None:
        # The explicit [0-9] matters, because str.isdigit accepts non-ASCII digits.
        if not isinstance(self.name, str) or not re.fullmatch(r"T[1-9][0-9]*", self.name):
            raise ValueError(f"bad generic name {self.name!r}")


@dataclass(frozen=True)
class TupleType(Type):
    """A tuple of zero or more item types."""

    items: tuple[Type, ...]

    def __post_init__(self) -> None:
        items = tuple(self.items)
        if not all(isinstance(item, Type) for item in items):
            raise ValueError("every tuple item must be a Type")
        depth = 1 + max((item.depth for item in items), default=0)
        if depth > MAX_DEPTH:
            raise ValueError("the type is nested too deeply")
        # The dataclass is frozen, so the two attributes are set through object.
        object.__setattr__(self, "items", items)
        object.__setattr__(self, "depth", depth)


@dataclass(frozen=True)
class FunctionType(Type):
    """A function with zero or more parameter types and one return type."""

    params: tuple[Type, ...]
    returns: Type

    def __post_init__(self) -> None:
        params = tuple(self.params)
        if not all(isinstance(t, Type) for t in (*params, self.returns)):
            raise ValueError("every parameter and the return must be a Type")
        depth = 1 + max(t.depth for t in (*params, self.returns))
        if depth > MAX_DEPTH:
            raise ValueError("the type is nested too deeply")
        object.__setattr__(self, "params", params)
        object.__setattr__(self, "depth", depth)


# ---------------------------------------------------------------------------
# Practice base
# ---------------------------------------------------------------------------
# The helpers below recurse. MAX_DEPTH keeps them far below Python's recursion limit.

def _has_generic(t: Type) -> bool:
    if isinstance(t, Generic):
        return True
    if isinstance(t, TupleType):
        return any(_has_generic(item) for item in t.items)
    if isinstance(t, FunctionType):
        return any(_has_generic(p) for p in t.params) or _has_generic(t.returns)
    return False


def _check_call(function: FunctionType, args: Sequence[Type]) -> None:
    if not isinstance(function, FunctionType):
        raise ValueError("only a function can be called")
    if not all(isinstance(arg, Type) for arg in args):
        raise ValueError("every argument must be a Type")
    if len(args) != len(function.params):
        raise InferenceError(f"expected {len(function.params)} arguments, got {len(args)}")


def _match(pattern: Type, arg: Type, bindings: dict[str, Type]) -> None:
    """Walk both trees together and record what each generic of the pattern stands for."""
    if isinstance(pattern, Generic):
        # The first sighting binds the generic. Every later sighting must agree with it.
        bound = bindings.setdefault(pattern.name, arg)
        if bound != arg:
            raise InferenceError(
                f"{pattern.name} is both {format_type(bound)} and {format_type(arg)}")
        return
    if isinstance(pattern, TupleType) and isinstance(arg, TupleType):
        if len(pattern.items) == len(arg.items):
            for p, a in zip(pattern.items, arg.items):
                _match(p, a, bindings)
            return
    elif isinstance(pattern, FunctionType) and isinstance(arg, FunctionType):
        if len(pattern.params) == len(arg.params):
            for p, a in zip(pattern.params, arg.params):
                _match(p, a, bindings)
            _match(pattern.returns, arg.returns, bindings)
            return
    elif pattern == arg:  # two equal primitives
        return
    raise InferenceError(f"expected {format_type(pattern)}, got {format_type(arg)}")


def _substitute(t: Type, bindings: dict[str, Type]) -> Type:
    if isinstance(t, Generic):
        if t.name not in bindings:
            raise InferenceError(f"the arguments do not determine {t.name}")
        return bindings[t.name]
    if isinstance(t, TupleType):
        return TupleType(tuple(_substitute(item, bindings) for item in t.items))
    if isinstance(t, FunctionType):
        return FunctionType(tuple(_substitute(p, bindings) for p in t.params),
                            _substitute(t.returns, bindings))
    return t


def infer_return(function: FunctionType, args: Sequence[Type]) -> Type:
    """Return the concrete type of calling function with arguments of the given concrete types.

    Raise InferenceError when the call does not type check, and ValueError when an argument
    contains a generic."""
    _check_call(function, args)
    if any(_has_generic(arg) for arg in args):
        raise ValueError("argument types must be concrete")
    bindings: dict[str, Type] = {}
    for param, arg in zip(function.params, args):
        _match(param, arg, bindings)
    return _substitute(function.returns, bindings)


# ---------------------------------------------------------------------------
# Variant 1: types written as text
# ---------------------------------------------------------------------------

def format_type(t: Type) -> str:
    """Return the text of a type, such as '[int, T1]' or '(T1, [T2]) -> T2'."""
    if isinstance(t, (Primitive, Generic)):
        return t.name
    if isinstance(t, TupleType):
        return "[" + ", ".join(format_type(item) for item in t.items) + "]"
    if isinstance(t, FunctionType):
        params = ", ".join(format_type(p) for p in t.params)
        return f"({params}) -> {format_type(t.returns)}"
    raise ValueError("not a Type")


_TOKEN = re.compile(r"[a-z]+|T[0-9]+|->|[\[\](),]")


def _tokenize(text: str) -> list[str]:
    tokens, i = [], 0
    while i < len(text):
        if text[i] == " ":
            i += 1
            continue
        found = _TOKEN.match(text, i)
        if found is None:
            raise ValueError(f"unexpected character at position {i}")
        tokens.append(found.group())
        i = found.end()
    return tokens


def parse_type(text: str) -> Type:
    """Return the type that the text describes. Raise ValueError when the text is malformed."""
    tokens = _tokenize(text)
    pos = 0

    def take(expected: str | None = None) -> str:
        nonlocal pos
        token = tokens[pos] if pos < len(tokens) else ""
        if not token or (expected is not None and token != expected):
            raise ValueError(f"expected {expected or 'a type'}, got {token or 'the end'}")
        pos += 1
        return token

    def parse_list(close: str, depth: int) -> tuple[Type, ...]:
        """Read comma separated types up to and including the closing bracket."""
        nonlocal pos
        if pos < len(tokens) and tokens[pos] == close:
            pos += 1
            return ()
        found = [parse_one(depth)]
        while pos < len(tokens) and tokens[pos] == ",":
            pos += 1
            found.append(parse_one(depth))
        take(close)
        return tuple(found)

    def parse_one(depth: int) -> Type:
        if depth > MAX_DEPTH:  # stop before the recursion itself gets too deep
            raise ValueError("the type is nested too deeply")
        token = take()
        if token == "[":
            return TupleType(parse_list("]", depth + 1))
        if token == "(":
            params = parse_list(")", depth + 1)
            take("->")
            return FunctionType(params, parse_one(depth + 1))
        if token[0] == "T":
            return Generic(token)
        return Primitive(token)  # rejects brackets, commas and unknown words

    result = parse_one(1)
    if pos != len(tokens):
        raise ValueError(f"unexpected {tokens[pos]} after the type")
    return result


def infer_return_text(function: str, args: Sequence[str]) -> str:
    """Return the text of the type of the call, where every type is given as text."""
    signature = parse_type(function)
    return format_type(infer_return(signature, [parse_type(arg) for arg in args]))


# ---------------------------------------------------------------------------
# Variant 3: the arguments may contain the caller's own generics
# ---------------------------------------------------------------------------
# T1 in the signature and T1 in an argument are different unknowns, so each unknown is a pair
# (side, name). A type is read together with the side that it came from.

_CALLEE, _CALLER = 0, 1
_Var = tuple[int, str]
_Sided = tuple[int, Type]


def _walk(side: int, t: Type, bindings: dict[_Var, _Sided]) -> _Sided:
    """Follow bindings until reaching a free generic or a type that is not a generic."""
    while isinstance(t, Generic) and (side, t.name) in bindings:
        side, t = bindings[(side, t.name)]
    return side, t


def _occurs(var: _Var, side: int, t: Type, bindings: dict[_Var, _Sided]) -> bool:
    """Tell whether var appears inside t once the bindings are applied."""
    stack, seen = [(side, t)], set()
    while stack:
        side, t = stack.pop()
        if isinstance(t, Generic):
            key = (side, t.name)
            if key == var:
                return True
            if key not in seen:
                seen.add(key)
                if key in bindings:
                    stack.append(bindings[key])
        elif isinstance(t, TupleType):
            stack.extend((side, item) for item in t.items)
        elif isinstance(t, FunctionType):
            stack.extend((side, part) for part in (*t.params, t.returns))
    return False


def _unify(pairs: list[tuple[_Sided, _Sided]], bindings: dict[_Var, _Sided]) -> None:
    while pairs:
        left, right = pairs.pop()
        (ls, lt), (rs, rt) = _walk(*left, bindings), _walk(*right, bindings)
        if isinstance(rt, Generic) and not isinstance(lt, Generic):
            (ls, lt), (rs, rt) = (rs, rt), (ls, lt)  # put the free generic on the left
        if isinstance(lt, Generic):
            var = (ls, lt.name)
            if isinstance(rt, Generic) and var == (rs, rt.name):
                continue
            if _occurs(var, rs, rt, bindings):
                raise InferenceError("a generic would have to contain itself")
            bindings[var] = (rs, rt)
        elif isinstance(lt, TupleType) and isinstance(rt, TupleType):
            if len(lt.items) != len(rt.items):
                raise InferenceError("tuple lengths differ")
            pairs.extend(((ls, a), (rs, b)) for a, b in zip(lt.items, rt.items))
        elif isinstance(lt, FunctionType) and isinstance(rt, FunctionType):
            if len(lt.params) != len(rt.params):
                raise InferenceError("parameter counts differ")
            pairs.extend(((ls, a), (rs, b)) for a, b in zip(lt.params, rt.params))
            pairs.append(((ls, lt.returns), (rs, rt.returns)))
        elif lt != rt:
            raise InferenceError("the types do not match")


def infer_return_open(function: FunctionType, args: Sequence[Type]) -> Type:
    """Variant 3. Return the most general type of the call when arguments may contain generics.

    Generics left in the result are named T1, T2, ... in order of first appearance.
    Raise InferenceError when the call does not type check."""
    _check_call(function, args)
    bindings: dict[_Var, _Sided] = {}
    _unify([((_CALLEE, p), (_CALLER, a)) for p, a in zip(function.params, args)], bindings)

    finished: dict[_Var, Type] = {}  # each unknown is expanded once and then shared
    free_count = 0

    def resolve(side: int, t: Type, depth: int) -> Type:
        nonlocal free_count
        if depth > MAX_DEPTH:
            raise ValueError("the type is nested too deeply")
        if isinstance(t, Generic):
            # Name the unknown by the end of its chain, so that equal unknowns share one entry.
            var = (side, t.name)
            while var in bindings and isinstance(bindings[var][1], Generic):
                var = (bindings[var][0], bindings[var][1].name)
            if var not in finished:
                if var in bindings:
                    finished[var] = resolve(*bindings[var], depth)
                else:
                    free_count += 1
                    finished[var] = Generic(f"T{free_count}")
            return finished[var]
        if isinstance(t, TupleType):
            return TupleType(tuple(resolve(side, item, depth + 1) for item in t.items))
        if isinstance(t, FunctionType):
            params = tuple(resolve(side, p, depth + 1) for p in t.params)
            return FunctionType(params, resolve(side, t.returns, depth + 1))
        return t

    return resolve(_CALLEE, function.returns, 1)
