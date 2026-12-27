"""a115: check JSON-like data against a schema."""

from __future__ import annotations

import json
import math
import re
from abc import ABC, abstractmethod
from collections.abc import Callable, Generator, Mapping
from typing import Any, NamedTuple, Optional


class Violation(NamedTuple):
    """One place where the data breaks the schema.

    path is the location, such as $.lines[2].sku. code is one of the error
    codes listed in question.md.
    """

    path: str
    code: str


class PointerError(NamedTuple):
    """One error in the JSON Schema form of the problem.

    pointer is a JSON Pointer such as /lines/2/sku, and it is empty for the
    root. message is one of the messages listed in question.md.
    """

    pointer: str
    message: str


# ---------------------------------------------------------------------------
# Small private helpers
# ---------------------------------------------------------------------------

# A path is None for the root, or a pair (parent path, key or index). Sharing
# the parent makes one step cheap. Text is built only when an error is reported.
_Path = Optional[tuple]
_PLAIN_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _render(path: _Path) -> str:
    parts: list[str] = []
    while path is not None:
        path, key = path
        if isinstance(key, int):
            parts.append(f"[{key}]")
        elif _PLAIN_KEY.fullmatch(key):
            parts.append(f".{key}")
        else:
            parts.append(f"[{json.dumps(key)}]")
    return "$" + "".join(reversed(parts))


_MESSAGES = {
    "type": "wrong type",
    "missing": "required field is missing",
    "unexpected": "field is not allowed",
    "enum": "value is not one of the choices",
    "too_small": "number is too small",
    "too_large": "number is too large",
    "too_short": "value is too short",
    "too_long": "value is too long",
    "no_match": "value matches no branch",
}


def _pointer(path: _Path) -> str:
    # RFC 6901: "~" becomes "~0" first, and then "/" becomes "~1".
    parts: list[str] = []
    while path is not None:
        path, key = path
        parts.append("/" + str(key).replace("~", "~0").replace("/", "~1"))
    return "".join(reversed(parts))


def _is_integer(value: object) -> bool:
    # bool is a subclass of int in Python, but JSON keeps the two apart.
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return _is_integer(value) or (isinstance(value, float) and math.isfinite(value))


def _is_json_integer(value: object) -> bool:
    # Draft-07 counts a float with no fractional part, such as 1.0, as an integer.
    # is_integer() is False for NaN and for the infinities.
    return _is_integer(value) or (isinstance(value, float) and value.is_integer())


_BUILT_IN_SCALARS: dict[str, Callable[[object], bool]] = {
    "any": lambda value: True,
    "null": lambda value: value is None,
    "boolean": lambda value: isinstance(value, bool),
    "integer": _is_integer,
    "number": _is_number,
    "string": lambda value: isinstance(value, str),
}
_FORMS = ("type", "enum", "any_of", "ref")


def _read_bounds(
    definition: Mapping[str, Any], low_key: str, high_key: str, valid: Callable[[object], bool]
) -> tuple[Any, Any]:
    for key in (low_key, high_key):
        if key in definition and not valid(definition[key]):
            raise ValueError(f"bad value for {key}: {definition[key]!r}")
    low, high = definition.get(low_key), definition.get(high_key)
    if low is not None and high is not None and low > high:
        raise ValueError(f"{low_key} is larger than {high_key}")
    return low, high


def _is_length(value: object) -> bool:
    return _is_integer(value) and value >= 0  # type: ignore[operator]


# ---------------------------------------------------------------------------
# What a rule can ask the engine to do
# ---------------------------------------------------------------------------


class _Fail(NamedTuple):
    path: _Path
    code: str


class _Visit(NamedTuple):
    """Check value against rule. With probe=True, only answer True or False."""

    rule: "_Rule"
    value: object
    path: _Path
    probe: bool = False


_Steps = Generator[Any, Any, None]


# ---------------------------------------------------------------------------
# One class per schema form
# ---------------------------------------------------------------------------


class _Rule(ABC):
    """A compiled schema node.

    check is a generator. It yields a _Visit for each child and a _Fail for
    each error, so no rule calls another rule and the Python stack stays flat.
    """

    nullable = False

    def child_definitions(self) -> list[Any]:
        return []

    def link(self, rule_for: Callable[[Any], "_Rule"]) -> None:
        """Replace the child definitions with compiled rules."""

    def same_value_rules(self) -> list["_Rule"]:
        """Return the rules that this rule applies to the very same value."""
        return []

    @abstractmethod
    def check(self, value: object, path: _Path) -> _Steps: ...


class _Scalar(_Rule):
    def __init__(self, accepts: Callable[[object], bool]) -> None:
        self._accepts = accepts

    def check(self, value: object, path: _Path) -> _Steps:
        if not self._accepts(value):
            yield _Fail(path, "type")


class _Number(_Rule):
    def __init__(self, accepts: Callable[[object], bool], low: Any, high: Any) -> None:
        self._accepts, self._low, self._high = accepts, low, high

    def check(self, value: Any, path: _Path) -> _Steps:
        if not self._accepts(value):
            yield _Fail(path, "type")
        elif self._low is not None and value < self._low:
            yield _Fail(path, "too_small")
        elif self._high is not None and value > self._high:
            yield _Fail(path, "too_large")


class _Sized(_Rule):
    """Shared length check for strings and arrays."""

    def __init__(self, low: Optional[int], high: Optional[int]) -> None:
        self._low, self._high = low, high

    def _length_failures(self, value: Any, path: _Path) -> _Steps:
        if self._low is not None and len(value) < self._low:
            yield _Fail(path, "too_short")
        elif self._high is not None and len(value) > self._high:
            yield _Fail(path, "too_long")


class _String(_Sized):
    def check(self, value: object, path: _Path) -> _Steps:
        if not isinstance(value, str):
            yield _Fail(path, "type")
            return
        yield from self._length_failures(value, path)


class _Array(_Sized):
    def __init__(self, items: Any, low: Optional[int], high: Optional[int]) -> None:
        super().__init__(low, high)
        self._items = items

    def child_definitions(self) -> list[Any]:
        return [self._items]

    def link(self, rule_for: Callable[[Any], _Rule]) -> None:
        self._items = rule_for(self._items)

    def check(self, value: object, path: _Path) -> _Steps:
        if not isinstance(value, list):
            yield _Fail(path, "type")
            return
        yield from self._length_failures(value, path)
        for index, element in enumerate(value):
            yield _Visit(self._items, element, (path, index))


class _Object(_Rule):
    def __init__(self, properties: Any, required: Any, allow_extra: Any) -> None:
        if not isinstance(properties, Mapping) or not all(isinstance(k, str) for k in properties):
            raise ValueError("properties must map field names to schemas")
        if not isinstance(required, list) or not all(isinstance(k, str) for k in required):
            raise ValueError("required must be a list of field names")
        if len(set(required)) != len(required):
            raise ValueError("required repeats a field")
        undeclared = [name for name in required if name not in properties]
        if undeclared:
            raise ValueError(f"required fields are not declared: {undeclared}")
        if not isinstance(allow_extra, bool):
            raise ValueError("allow_extra must be True or False")
        self._properties = dict(properties)
        self._required = frozenset(required)
        self._allow_extra = allow_extra

    def child_definitions(self) -> list[Any]:
        return list(self._properties.values())

    def link(self, rule_for: Callable[[Any], _Rule]) -> None:
        self._properties = {name: rule_for(d) for name, d in self._properties.items()}

    def check(self, value: object, path: _Path) -> _Steps:
        if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
            yield _Fail(path, "type")
            return
        for name, rule in self._properties.items():
            # Test membership, because a present None is not a missing field.
            if name in value:
                yield _Visit(rule, value[name], (path, name))
            elif name in self._required:
                yield _Fail((path, name), "missing")
        if not self._allow_extra:
            for name in value:
                if name not in self._properties:
                    yield _Fail((path, name), "unexpected")


class _Enum(_Rule):
    def __init__(self, choices: Any) -> None:
        if not isinstance(choices, list) or not choices:
            raise ValueError("enum must be a non-empty list")
        for choice in choices:
            if not (choice is None or isinstance(choice, (str, bool)) or _is_number(choice)):
                raise ValueError(f"enum choices must be JSON scalars: {choice!r}")
        # The type is part of the key, because 1 == True == 1.0 in Python.
        self._choices = {(type(choice), choice) for choice in choices}
        self._types = {type(choice) for choice in choices}

    def check(self, value: object, path: _Path) -> _Steps:
        # The type test comes first, so a list or dict is never hashed.
        if type(value) not in self._types or (type(value), value) not in self._choices:
            yield _Fail(path, "enum")


class _AnyOf(_Rule):
    def __init__(self, branches: Any) -> None:
        if not isinstance(branches, list) or not branches:
            raise ValueError("any_of must be a non-empty list")
        self._branches = list(branches)

    def child_definitions(self) -> list[Any]:
        return self._branches

    def link(self, rule_for: Callable[[Any], _Rule]) -> None:
        self._branches = [rule_for(d) for d in self._branches]

    def same_value_rules(self) -> list[_Rule]:
        return self._branches

    def check(self, value: object, path: _Path) -> _Steps:
        for branch in self._branches:
            if (yield _Visit(branch, value, path, probe=True)):
                return
        yield _Fail(path, "no_match")


class _Ref(_Rule):
    def __init__(self, target: Any) -> None:
        self._target = target

    def child_definitions(self) -> list[Any]:
        return [self._target]

    def link(self, rule_for: Callable[[Any], _Rule]) -> None:
        self._target = rule_for(self._target)

    def same_value_rules(self) -> list[_Rule]:
        return [self._target]

    def check(self, value: object, path: _Path) -> _Steps:
        yield _Visit(self._target, value, path)


class _Frame:
    """One unfinished check on the explicit stack."""

    __slots__ = ("steps", "key", "probing", "probe_root")

    def __init__(self, steps: _Steps, key: Any, probing: bool, probe_root: bool) -> None:
        self.steps, self.key = steps, key
        self.probing, self.probe_root = probing, probe_root


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------


class SchemaValidator:
    """Checks many documents against one schema.

    schema and definitions use the format in question.md. custom_types maps a
    new type name to a function that returns True for an accepted value. Raise
    ValueError when the schema, the definitions or the custom types are
    malformed. Later changes to the inputs do not affect the validator.
    """

    def __init__(
        self,
        schema: Mapping[str, Any],
        definitions: Optional[Mapping[str, Any]] = None,
        custom_types: Optional[Mapping[str, Callable[[Any], bool]]] = None,
    ) -> None:
        for name, table in (("definitions", definitions), ("custom_types", custom_types)):
            if table is not None and not isinstance(table, Mapping):
                raise ValueError(f"{name} must be a mapping")
        self._definitions = dict(definitions or {})
        self._custom = dict(custom_types or {})
        for name in self._definitions:
            if not isinstance(name, str):
                raise ValueError("definition names must be strings")
        for name, accepts in self._custom.items():
            if not isinstance(name, str) or not callable(accepts):
                raise ValueError("custom_types must map names to functions")
            if name in _BUILT_IN_SCALARS or name in ("object", "array"):
                raise ValueError(f"custom type hides a built-in type: {name}")
        self._root = self._compile(schema)

    def is_valid(self, data: Any) -> bool:
        """Return True when data conforms to the schema, and False otherwise.

        Raise ValueError when the check runs into data that contains itself.
        """

        def start() -> _Steps:
            if not (yield _Visit(self._root, data, None, probe=True)):
                yield _Fail(None, "no_match")

        return not self._run(start(), limit=1)

    def errors(self, data: Any, limit: Optional[int] = None) -> list[Violation]:
        """Return the violations in the order that question.md defines.

        Return an empty list for conforming data. With a limit, return at most
        that many of the first violations. Raise ValueError when limit is not a
        positive integer, or when the check runs into data that contains itself.
        """
        return [Violation(_render(f.path), f.code) for f in self._failures(data, limit)]

    def _failures(self, data: Any, limit: Optional[int]) -> list[_Fail]:
        if limit is not None and (not _is_integer(limit) or limit < 1):
            raise ValueError("limit must be a positive integer")

        def start() -> _Steps:
            yield _Visit(self._root, data, None)

        return self._run(start(), limit)

    # -- building ----------------------------------------------------------

    def _compile(self, schema: Any) -> _Rule:
        # Phase 1 parses each definition once. Phase 2 connects the rules. Two
        # phases let a rule refer to a rule that has not been built yet.
        rules: dict[int, _Rule] = {}
        todo = [schema, *self._definitions.values()]
        while todo:
            definition = todo.pop()
            if id(definition) not in rules:
                rule = rules[id(definition)] = self._parse(definition)
                todo.extend(rule.child_definitions())
        for rule in rules.values():
            rule.link(lambda definition: rules[id(definition)])
        self._reject_endless_rules(list(rules.values()))
        return rules[id(schema)]

    def _parse(self, definition: Any) -> _Rule:
        if not isinstance(definition, Mapping):
            raise ValueError(f"a schema must be a mapping, got {type(definition).__name__}")
        forms = [form for form in _FORMS if form in definition]
        if len(forms) != 1:
            raise ValueError(f"a schema needs exactly one of {', '.join(_FORMS)}")
        form = forms[0]
        rule, extra_keys = self._parse_form(form, definition)
        unknown = set(definition) - {form, "nullable"} - set(extra_keys)
        if unknown:
            raise ValueError(f"unknown schema keys: {sorted(map(str, unknown))}")
        nullable = definition.get("nullable", False)
        if not isinstance(nullable, bool):
            raise ValueError("nullable must be True or False")
        rule.nullable = nullable
        return rule

    def _parse_form(self, form: str, definition: Mapping[str, Any]) -> tuple[_Rule, tuple[str, ...]]:
        body = definition[form]
        if form == "enum":
            return _Enum(body), ()
        if form == "any_of":
            return _AnyOf(body), ()
        if not isinstance(body, str):
            raise ValueError(f"{form} must be a string")
        if form == "ref":
            if body not in self._definitions:
                raise ValueError(f"unknown definition: {body}")
            return _Ref(self._definitions[body]), ()
        if body == "object":
            rule = _Object(
                definition.get("properties", {}),
                definition.get("required", []),
                definition.get("allow_extra", True),
            )
            return rule, ("properties", "required", "allow_extra")
        if body in ("string", "array"):
            low, high = _read_bounds(definition, "min_length", "max_length", _is_length)
            if body == "string":
                return _String(low, high), ("min_length", "max_length")
            items = definition.get("items", _ANYTHING)
            return _Array(items, low, high), ("items", "min_length", "max_length")
        if body in ("integer", "number"):
            low, high = _read_bounds(definition, "minimum", "maximum", _is_number)
            return _Number(_BUILT_IN_SCALARS[body], low, high), ("minimum", "maximum")
        accepts = _BUILT_IN_SCALARS.get(body) or self._custom.get(body)
        if accepts is None:
            raise ValueError(f"unknown type: {body}")
        return _Scalar(accepts), ()

    @staticmethod
    def _reject_endless_rules(rules: list[_Rule]) -> None:
        # A loop of refs and unions that never moves to a child value would
        # never finish. Depth-first search finds it: an open rule seen again.
        state: dict[int, str] = {}
        for start in rules:
            if id(start) in state:
                continue
            state[id(start)] = "open"
            stack = [(start, iter(start.same_value_rules()))]
            while stack:
                rule, followers = stack[-1]
                follower = next(followers, None)
                if follower is None:
                    state[id(rule)] = "done"
                    stack.pop()
                elif state.get(id(follower)) == "open":
                    raise ValueError("a definition refers to itself without a nested value")
                elif id(follower) not in state:
                    state[id(follower)] = "open"
                    stack.append((follower, iter(follower.same_value_rules())))

    # -- running -----------------------------------------------------------

    @staticmethod
    def _run(first: _Steps, limit: Optional[int]) -> list[_Fail]:
        """Drive the generators with an explicit stack and return the failures.

        Outside a probe, failures are collected. Inside a probe, the first
        failure settles the answer, so the stack unwinds to the probe's start.
        """
        failures: list[_Fail] = []
        # Probes may try one (rule, value) pair many times, so keep the answer.
        # The data stays alive during the run, which keeps every id unique.
        verdicts: dict[tuple[int, int], bool] = {}
        active: set[Any] = {None}
        stack = [_Frame(first, None, False, False)]
        reply: Optional[bool] = None
        while stack:
            frame = stack[-1]
            try:
                step = frame.steps.send(reply)
            except StopIteration:
                stack.pop()
                active.discard(frame.key)
                if frame.probing:
                    verdicts[frame.key] = True
                # A finished collecting frame ignores the reply, and a finished
                # probe has succeeded, so True is right in both cases.
                reply = True
                continue
            reply = None

            if isinstance(step, _Fail):
                if not frame.probing:
                    failures.append(step)
                    if limit is not None and len(failures) >= limit:
                        return failures
                    continue
            else:
                if step.value is None and step.rule.nullable:
                    reply = True
                    continue
                probing = frame.probing or step.probe
                key = (id(step.rule), id(step.value))
                verdict = verdicts.get(key) if probing else None
                if verdict is None:
                    if key in active:
                        raise ValueError("the data contains itself")
                    active.add(key)
                    steps = step.rule.check(step.value, step.path)
                    stack.append(_Frame(steps, key, probing, step.probe))
                    continue
                if verdict or step.probe:
                    reply = verdict
                    continue

            # Something failed inside a probe. Every rule from here up to the
            # start of that probe needed it to pass, so all of them fail.
            while True:
                failed = stack.pop()
                active.discard(failed.key)
                verdicts[failed.key] = False
                if failed.probe_root:
                    break
            reply = False
        return failures


_ANYTHING: dict[str, Any] = {"type": "any"}


def conforms(data: Any, schema: Mapping[str, Any]) -> bool:
    """Return True when data conforms to schema, and False otherwise.

    Raise ValueError when the schema is malformed.
    """
    return SchemaValidator(schema).is_valid(data)


# ---------------------------------------------------------------------------
# Variant 6: the JSON Schema draft-07 spelling
# ---------------------------------------------------------------------------


class _JsonSchemaValidator(SchemaValidator):
    """Reads draft-07 keywords into the same rules, so the engine is unchanged."""

    _JSON_FORMS = ("type", "enum", "anyOf", "$ref")

    def __init__(self, schema: Any, documents: Any) -> None:
        if not isinstance(documents, (list, tuple)):
            raise ValueError("documents must be a list of schemas")
        self._custom = {}
        # Every entry here is checked at load time, even when nothing uses it.
        self._definitions: dict[Any, Any] = {}
        self._by_id: dict[Optional[str], Mapping[str, Any]] = {}
        self._roots: set[int] = set()
        self._home: dict[int, Mapping[str, Any]] = {}  # subschema -> its document
        for position, document in enumerate([schema, *documents]):
            self._add_document(document, needs_id=position > 0)
        self._root = self._compile(schema)

    def _add_document(self, document: Any, needs_id: bool) -> None:
        if not isinstance(document, Mapping):
            raise ValueError("a schema document must be a mapping")
        name = document.get("$id")
        if name is None and needs_id:
            raise ValueError("every extra document needs an $id")
        if name is not None and (not isinstance(name, str) or not name or "#" in name):
            raise ValueError(f"bad $id: {name!r}")
        if name in self._by_id:
            raise ValueError(f"two documents share the $id {name!r}")
        definitions = document.get("definitions", {})
        if not isinstance(definitions, Mapping):
            raise ValueError("definitions must be a mapping")
        self._by_id[name] = document
        self._roots.add(id(document))
        for key, subschema in [(None, document), *definitions.items()]:
            self._definitions[(name, key)] = subschema
            self._home[id(subschema)] = document

    def _resolve(self, reference: Any, home: Mapping[str, Any]) -> Any:
        if not isinstance(reference, str) or not reference:
            raise ValueError("$ref must be a non-empty string")
        name, _, fragment = reference.partition("#")
        document = home if reference.startswith("#") else self._by_id.get(name)
        if document is not None:
            if not fragment:
                return document
            prefix = "/definitions/"
            definitions = document.get("definitions", {})
            if fragment.startswith(prefix) and fragment[len(prefix):] in definitions:
                return definitions[fragment[len(prefix):]]
        raise ValueError(f"unknown $ref: {reference}")

    def _parse(self, definition: Any) -> _Rule:
        if not isinstance(definition, Mapping):
            raise ValueError(f"a schema must be a mapping, got {type(definition).__name__}")
        if definition is _ANYTHING:  # an array without items accepts any element
            return _Scalar(_BUILT_IN_SCALARS["any"])
        ignored = {"title", "description"}
        if id(definition) in self._roots:
            ignored |= {"$schema", "$id", "definitions"}
        keywords = {k: v for k, v in definition.items() if k not in ignored}
        forms = [form for form in self._JSON_FORMS if form in keywords]
        if len(forms) != 1:
            raise ValueError(f"a schema needs exactly one of {', '.join(self._JSON_FORMS)}")
        form = forms[0]
        body = keywords.pop(form)
        nullable = keywords.pop("nullable", False)
        if not isinstance(nullable, bool):
            raise ValueError("nullable must be True or False")
        home = self._home[id(definition)]
        rule: _Rule
        if form == "$ref":
            rule = _Ref(self._resolve(body, home))
        elif form == "enum":
            rule = _Enum(body)
        elif form == "anyOf":
            rule = _AnyOf(body)
        else:
            # ["string", "null"] is the draft-07 way to allow None.
            if isinstance(body, list):
                others = [name for name in body if name != "null"]
                if len(body) != 2 or len(others) != 1:
                    raise ValueError("a type list must be one type and null")
                body, nullable = others[0], True
            rule = self._parse_type(body, keywords)
        if keywords:
            raise ValueError(f"unsupported keywords: {sorted(map(str, keywords))}")
        rule.nullable = nullable
        for child in rule.child_definitions():
            self._home.setdefault(id(child), home)
        return rule

    @staticmethod
    def _parse_type(body: Any, keywords: dict[str, Any]) -> _Rule:
        """Build the rule for one type and remove the keywords that it used."""
        if body == "object":
            return _Object(
                keywords.pop("properties", {}),
                keywords.pop("required", []),
                keywords.pop("additionalProperties", True),
            )
        if body in ("string", "array"):
            low_key, high_key = (
                ("minLength", "maxLength") if body == "string" else ("minItems", "maxItems")
            )
            low, high = _read_bounds(keywords, low_key, high_key, _is_length)
            keywords.pop(low_key, None)
            keywords.pop(high_key, None)
            if body == "string":
                return _String(low, high)
            return _Array(keywords.pop("items", _ANYTHING), low, high)
        if body in ("integer", "number"):
            low, high = _read_bounds(keywords, "minimum", "maximum", _is_number)
            keywords.pop("minimum", None)
            keywords.pop("maximum", None)
            accepts = _is_json_integer if body == "integer" else _is_number
            return _Number(accepts, low, high)
        if body in ("null", "boolean"):
            return _Scalar(_BUILT_IN_SCALARS[body])
        raise ValueError(f"unknown type: {body!r}")


def validate(data: Any, schema: Mapping[str, Any], documents: Any = ()) -> bool:
    """Return True when data conforms to the JSON Schema style schema.

    documents lists other schemas that carry an $id. Raise ValueError when a
    schema is malformed, or when the check runs into data that contains itself.
    """
    return _JsonSchemaValidator(schema, documents).is_valid(data)


def pointer_errors(
    data: Any, schema: Mapping[str, Any], documents: Any = (), limit: Optional[int] = None
) -> list[PointerError]:
    """Return the errors in the order that question.md defines.

    Return an empty list for conforming data. With a limit, return at most that
    many of the first errors. Raise ValueError as validate does, and also when
    limit is not a positive integer.
    """
    failures = _JsonSchemaValidator(schema, documents)._failures(data, limit)
    return [PointerError(_pointer(f.path), _MESSAGES[f.code]) for f in failures]
