"""j026: reference solution for the Moshi-style bug squash.

This is a one-file typed JSON library written for practice, in the public style of Moshi. It is
a Python model and not Moshi's source code. Each repair carries a "Repair N" comment.

Read it in four layers: JsonReader, JsonWriter, the adapters, and the Moshi registry.
"""
from __future__ import annotations

import math
import re
import types
from collections.abc import Callable, Iterable
from dataclasses import MISSING, dataclass, fields, is_dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Annotated, Any, Optional, Union, get_args, get_origin, get_type_hints

MAX_DEPTH = 255  # the largest number of arrays and objects that may be open at one time
MIN_INT = -(2**63)
MAX_INT = 2**63 - 1


class JsonError(ValueError):
    """Base class. `path` is the place in the document, or None when a value is being written."""

    def __init__(self, message: str, path: Optional[str] = None) -> None:
        super().__init__(message if path is None else f"{message} at path {path}")
        self.path = path


class JsonEncodingError(JsonError):
    """The text is not valid JSON."""


class JsonDataError(JsonError):
    """The JSON is valid, but it does not match the type that the caller asked for."""


class Token(Enum):
    """The kinds of token that JsonReader.peek can return."""

    BEGIN_ARRAY = "BEGIN_ARRAY"
    END_ARRAY = "END_ARRAY"
    BEGIN_OBJECT = "BEGIN_OBJECT"
    END_OBJECT = "END_OBJECT"
    NAME = "NAME"
    STRING = "STRING"
    NUMBER = "NUMBER"
    BOOLEAN = "BOOLEAN"
    NULL = "NULL"
    END_DOCUMENT = "END_DOCUMENT"


class _Kind(Enum):
    DOCUMENT = "document"
    ARRAY = "array"
    OBJECT = "object"


@dataclass
class _Level:
    """One open container. The document itself is the outermost level."""

    kind: _Kind
    started: bool = False  # at least one value of this container is complete
    awaiting_value: bool = False  # inside an object, after a name
    name: Optional[str] = None
    index: int = 0  # the number of complete values, which is also the next array index


# ---------------------------------------------------------------- layer 1: reading

_WHITESPACE = " \t\r\n"
_LITERAL_RUN = re.compile(r'[^ \t\r\n,:\[\]{}"]*')
_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
_HEX4 = re.compile(r"[0-9a-fA-F]{4}")
_SIMPLE_ESCAPES = {
    '"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t",
}


class JsonReader:
    """Reads one JSON document from left to right, one token at a time."""

    def __init__(self, text: str) -> None:
        if not isinstance(text, str):
            raise TypeError("text must be a str")
        self._text = text
        self._pos = 0
        self._levels = [_Level(_Kind.DOCUMENT)]
        self._peeked: Optional[Token] = None
        self._literal = ""  # the text of the peeked number, boolean or null

    @property
    def path(self) -> str:
        """Return the place of the next value, such as $.users[2].name."""
        parts = ["$"]
        for level in self._levels:
            if level.kind is _Kind.ARRAY:
                parts.append(f"[{level.index}]")
            elif level.kind is _Kind.OBJECT and level.name is not None:
                parts.append(f".{level.name}")
        return "".join(parts)

    def peek(self) -> Token:
        """Return the next token without consuming it."""
        if self._peeked is None:
            self._peeked = self._scan()
        return self._peeked

    def has_next(self) -> bool:
        """Return True when the current array or object has another element."""
        return self.peek() not in (Token.END_ARRAY, Token.END_OBJECT, Token.END_DOCUMENT)

    def begin_array(self) -> None:
        """Consume the start of an array."""
        self._expect(Token.BEGIN_ARRAY)
        self._push(_Kind.ARRAY)

    def end_array(self) -> None:
        """Consume the end of the current array."""
        self._expect(Token.END_ARRAY)
        self._levels.pop()
        self._finish_value()

    def begin_object(self) -> None:
        """Consume the start of an object."""
        self._expect(Token.BEGIN_OBJECT)
        self._push(_Kind.OBJECT)

    def end_object(self) -> None:
        """Consume the end of the current object."""
        self._expect(Token.END_OBJECT)
        self._levels.pop()
        self._finish_value()

    def next_name(self) -> str:
        """Consume and return the next member name of the current object."""
        self._expect(Token.NAME)
        level = self._levels[-1]
        level.name = self._read_string()
        level.awaiting_value = True
        self._peeked = None
        return level.name

    def next_string(self) -> str:
        """Consume and return a string."""
        self._expect(Token.STRING)
        value = self._read_string()
        self._finish_value()
        return value

    def next_int(self) -> int:
        """Consume and return a whole number. 30.0 and 3e1 count as 30."""
        self._expect(Token.NUMBER)
        try:
            number = Decimal(self._literal)
        except InvalidOperation:  # the exponent is outside the range of Decimal
            raise self._mismatch("a whole number") from None
        # Check the range first, because 1e999999999 would be a huge int.
        if not MIN_INT <= number <= MAX_INT or number != number.to_integral_value():
            raise self._mismatch("a whole number of 64 bits")
        self._finish_value()
        return int(number)

    def next_float(self) -> float:
        """Consume and return a number as a float."""
        self._expect(Token.NUMBER)
        number = float(self._literal)
        if math.isinf(number):
            raise JsonEncodingError(f"The number {self._literal} is out of range", self.path)
        self._finish_value()
        return number

    def next_boolean(self) -> bool:
        """Consume and return a boolean."""
        self._expect(Token.BOOLEAN)
        value = self._literal == "true"
        self._finish_value()
        return value

    def next_null(self) -> None:
        """Consume a null."""
        self._expect(Token.NULL)
        self._finish_value()  # Repair 2: a null is an element too, so it must be counted

    def skip_value(self) -> None:
        """Consume the next value, including everything inside it."""
        depth = 0  # Repair 3: count the open containers, because they can be nested
        while True:
            token = self.peek()
            if token is Token.BEGIN_ARRAY:
                self.begin_array()
                depth += 1
            elif token is Token.BEGIN_OBJECT:
                self.begin_object()
                depth += 1
            elif depth == 0 and token in _NOT_A_VALUE:
                raise self._mismatch("a value")
            elif token is Token.END_ARRAY:
                self.end_array()
                depth -= 1
            elif token is Token.END_OBJECT:
                self.end_object()
                depth -= 1
            elif token is Token.NAME:
                self.next_name()
            elif token is Token.STRING:
                self.next_string()
            else:
                self._finish_value()  # a number, a boolean or a null
            if depth == 0:
                return

    # ---- helpers

    def _scan(self) -> Token:
        level = self._levels[-1]
        char = self._next_char()
        if level.kind is _Kind.DOCUMENT:
            if not level.started:
                return self._scan_value()
            if char:
                raise JsonEncodingError("Unexpected text after the document", self.path)
            return Token.END_DOCUMENT
        if level.kind is _Kind.ARRAY:
            if char == "]":
                self._pos += 1
                return Token.END_ARRAY
            if level.started:
                self._take(",")
            return self._scan_value()
        if level.awaiting_value:
            self._take(":")
            return self._scan_value()
        if char == "}":
            self._pos += 1
            level.name = None  # from here on, the path names the object itself
            return Token.END_OBJECT
        if level.started:
            self._take(",")
        if self._next_char() != '"':
            raise JsonEncodingError("Expected a name in double quotes", self.path)
        return Token.NAME

    def _scan_value(self) -> Token:
        char = self._next_char()
        if char == "[":
            self._pos += 1
            return Token.BEGIN_ARRAY
        if char == "{":
            self._pos += 1
            return Token.BEGIN_OBJECT
        if char == '"':
            return Token.STRING
        match = _LITERAL_RUN.match(self._text, self._pos)
        self._literal = match.group() if match else ""
        if self._literal in ("true", "false"):
            token = Token.BOOLEAN
        elif self._literal == "null":
            token = Token.NULL
        elif _NUMBER.fullmatch(self._literal):
            token = Token.NUMBER
        else:
            raise JsonEncodingError("Expected a value", self.path)
        self._pos += len(self._literal)
        return token

    def _next_char(self) -> str:
        """Move past whitespace. Return the character there, or "" at the end of the text."""
        while self._pos < len(self._text) and self._text[self._pos] in _WHITESPACE:
            self._pos += 1
        return self._text[self._pos:self._pos + 1]

    def _take(self, wanted: str) -> None:
        if self._next_char() != wanted:
            raise JsonEncodingError(f"Expected {wanted!r}", self.path)
        self._pos += 1

    def _read_string(self) -> str:
        """Read a quoted string. The position is at the opening quote."""
        text = self._text
        pieces: list[str] = []
        self._pos += 1
        start = self._pos
        while self._pos < len(text):
            char = text[self._pos]
            if char == '"':
                pieces.append(text[start:self._pos])
                self._pos += 1
                return "".join(pieces)
            if char < " ":
                raise JsonEncodingError("Unescaped control character", self.path)
            if char == "\\":
                pieces.append(text[start:self._pos])
                pieces.append(self._read_escape())
                start = self._pos
            else:
                self._pos += 1
        raise JsonEncodingError("Unterminated string", self.path)

    def _read_escape(self) -> str:
        """Read one escape sequence. The position is at the backslash."""
        kind = self._text[self._pos + 1:self._pos + 2]
        if kind in _SIMPLE_ESCAPES:
            self._pos += 2
            return _SIMPLE_ESCAPES[kind]
        if kind != "u":
            raise JsonEncodingError("Invalid escape sequence", self.path)
        code = self._hex4(self._pos + 2)
        if code is None:
            raise JsonEncodingError("Invalid \\u escape", self.path)
        self._pos += 6  # Repair 1: a backslash, the letter u and four hex digits
        if 0xD800 <= code < 0xDC00 and self._text.startswith("\\u", self._pos):
            low = self._hex4(self._pos + 2)
            if low is not None and 0xDC00 <= low < 0xE000:  # two escapes make one character
                self._pos += 6
                code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
        return chr(code)

    def _hex4(self, start: int) -> Optional[int]:
        match = _HEX4.match(self._text, start)
        return int(match.group(), 16) if match else None

    def _expect(self, wanted: Token) -> None:
        if self.peek() is not wanted:
            raise self._mismatch(wanted.value)

    def _mismatch(self, wanted: str) -> JsonDataError:
        actual = self.peek()
        shown = self._literal if actual is Token.NUMBER else actual.value
        return JsonDataError(f"Expected {wanted} but was {shown}", self.path)

    def _push(self, kind: _Kind) -> None:
        if len(self._levels) > MAX_DEPTH:
            raise JsonDataError("Nesting too deep", self.path)
        self._levels.append(_Level(kind))
        self._peeked = None

    def _finish_value(self) -> None:
        """Record that the current container has one more complete value."""
        level = self._levels[-1]
        level.started = True
        level.awaiting_value = False
        level.index += 1
        self._peeked = None


_NOT_A_VALUE = (Token.END_ARRAY, Token.END_OBJECT, Token.NAME, Token.END_DOCUMENT)


# ---------------------------------------------------------------- layer 2: writing

_MUST_ESCAPE = re.compile('["\\\\\x00-\x1f\u2028\u2029\ud800-\udfff]')
_SHORT_ESCAPES = {
    '"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t",
}


def _quote(text: str) -> str:
    def escape(match: re.Match[str]) -> str:
        char = match.group()
        return _SHORT_ESCAPES.get(char) or f"\\u{ord(char):04x}"

    return f'"{_MUST_ESCAPE.sub(escape, text)}"'


class JsonWriter:
    """Writes one compact JSON document, one token at a time."""

    def __init__(self, serialize_nulls: bool = False) -> None:
        self._serialize_nulls = serialize_nulls
        self._parts: list[str] = []
        self._levels = [_Level(_Kind.DOCUMENT)]

    def begin_array(self) -> None:
        """Start an array."""
        self._open("[", _Kind.ARRAY)

    def end_array(self) -> None:
        """Finish the current array."""
        self._close("]", _Kind.ARRAY)

    def begin_object(self) -> None:
        """Start an object."""
        self._open("{", _Kind.OBJECT)

    def end_object(self) -> None:
        """Finish the current object."""
        self._close("}", _Kind.OBJECT)

    def name(self, name: str) -> None:
        """Set the member name of the next value."""
        level = self._levels[-1]
        if level.kind is not _Kind.OBJECT or level.awaiting_value:
            raise RuntimeError("a name is not allowed here")
        if not isinstance(name, str):
            raise JsonDataError(f"Expected a name of type str but was {type(name).__name__}")
        level.name = name  # the name is written later, because a null member can drop it
        level.awaiting_value = True

    def string(self, value: str) -> None:
        """Write a string."""
        self._write(_quote(value))

    def number(self, value: Union[int, float]) -> None:
        """Write an int of 64 bits or a finite float."""
        if isinstance(value, bool):
            raise JsonDataError("A boolean is not a number")
        if isinstance(value, float):
            if not math.isfinite(value):
                raise JsonDataError(f"JSON has no form for {value}")
        elif not MIN_INT <= value <= MAX_INT:
            raise JsonDataError("The number does not fit in 64 bits")
        self._write(repr(value))

    def boolean(self, value: bool) -> None:
        """Write true or false."""
        self._write("true" if value else "false")

    def null(self) -> None:
        """Write null. Inside an object, leave out the member unless serialize_nulls is set."""
        level = self._levels[-1]
        if level.kind is _Kind.OBJECT and level.awaiting_value and not self._serialize_nulls:
            level.awaiting_value = False
            return
        self._write("null")

    def result(self) -> str:
        """Return the finished document. Raise RuntimeError when it is not complete."""
        if len(self._levels) != 1 or not self._levels[0].started:
            raise RuntimeError("the document is not complete")
        return "".join(self._parts)

    # ---- helpers

    def _write(self, text: str) -> None:
        level = self._levels[-1]
        if level.kind is _Kind.DOCUMENT and level.started:
            raise RuntimeError("the document is already complete")
        if level.kind is _Kind.OBJECT and not level.awaiting_value:
            raise RuntimeError("a value inside an object needs a name first")
        if level.started:
            self._parts.append(",")
        if level.kind is _Kind.OBJECT:
            self._parts.append(_quote(level.name or "") + ":")
        self._parts.append(text)
        level.started = True
        level.awaiting_value = False

    def _open(self, bracket: str, kind: _Kind) -> None:
        if len(self._levels) > MAX_DEPTH:
            raise JsonDataError("Nesting too deep")
        self._write(bracket)
        self._levels.append(_Level(kind))

    def _close(self, bracket: str, kind: _Kind) -> None:
        level = self._levels[-1]
        if level.kind is not kind or level.awaiting_value:
            raise RuntimeError(f"{bracket} is not allowed here")
        self._levels.pop()
        self._parts.append(bracket)


# ---------------------------------------------------------------- layer 3: adapters

class JsonAdapter:
    """Converts one type to and from JSON. A subclass defines read and write."""

    def read(self, reader: JsonReader) -> Any:
        """Consume exactly one value from the reader and return it as a Python value."""
        raise NotImplementedError

    def write(self, writer: JsonWriter, value: Any) -> None:
        """Write exactly one value."""
        raise NotImplementedError

    def from_json(self, text: str) -> Any:
        """Return the value for a whole JSON document."""
        reader = JsonReader(text)
        value = self.read(reader)
        reader.peek()  # this raises when more text follows the document
        return value

    def to_json(self, value: Any, serialize_nulls: bool = False) -> str:
        """Return the compact JSON text for a value."""
        writer = JsonWriter(serialize_nulls)
        self.write(writer, value)
        return writer.result()

    def null_safe(self) -> "JsonAdapter":
        """Return an adapter that maps null to None, and does everything else as this one does."""
        return _NullSafeAdapter(self)


class _NullSafeAdapter(JsonAdapter):
    def __init__(self, inner: JsonAdapter) -> None:
        self._inner = inner

    def read(self, reader: JsonReader) -> Any:
        if reader.peek() is Token.NULL:
            return reader.next_null()
        return self._inner.read(reader)

    def write(self, writer: JsonWriter, value: Any) -> None:
        if value is None:
            writer.null()
        else:
            self._inner.write(writer, value)


def _check(value: Any, wanted: type) -> None:
    """Reject a value of the wrong type. A bool is not an int here."""
    if not isinstance(value, wanted) or (isinstance(value, bool) and wanted is not bool):
        # Name the type only, because the repr of a value can be huge or can fail.
        raise JsonDataError(f"Expected {wanted.__name__} but was {type(value).__name__}")


class _StringAdapter(JsonAdapter):
    def read(self, reader: JsonReader) -> str:
        return reader.next_string()

    def write(self, writer: JsonWriter, value: Any) -> None:
        _check(value, str)
        writer.string(value)


class _IntAdapter(JsonAdapter):
    def read(self, reader: JsonReader) -> int:
        return reader.next_int()

    def write(self, writer: JsonWriter, value: Any) -> None:
        _check(value, int)
        writer.number(int(value))


class _FloatAdapter(JsonAdapter):
    def read(self, reader: JsonReader) -> float:
        return reader.next_float()

    def write(self, writer: JsonWriter, value: Any) -> None:
        if not isinstance(value, float):
            _check(value, int)
        try:
            writer.number(float(value))
        except OverflowError:
            raise JsonDataError("The number is too large for a float") from None


class _BoolAdapter(JsonAdapter):
    def read(self, reader: JsonReader) -> bool:
        return reader.next_boolean()

    def write(self, writer: JsonWriter, value: Any) -> None:
        _check(value, bool)
        writer.boolean(value)


class _ListAdapter(JsonAdapter):
    def __init__(self, element: JsonAdapter) -> None:
        self._element = element

    def read(self, reader: JsonReader) -> list[Any]:
        values = []
        reader.begin_array()
        while reader.has_next():
            values.append(self._element.read(reader))
        reader.end_array()
        return values

    def write(self, writer: JsonWriter, value: Any) -> None:
        _check(value, list)
        writer.begin_array()
        for element in value:
            self._element.write(writer, element)
        writer.end_array()


class _DictAdapter(JsonAdapter):
    def __init__(self, element: JsonAdapter) -> None:
        self._element = element

    def read(self, reader: JsonReader) -> dict[str, Any]:
        values: dict[str, Any] = {}
        reader.begin_object()
        while reader.has_next():
            name = reader.next_name()
            if name in values:
                raise JsonDataError(f"The key {name!r} appears twice", reader.path)
            values[name] = self._element.read(reader)
        reader.end_object()
        return values

    def write(self, writer: JsonWriter, value: Any) -> None:
        _check(value, dict)
        writer.begin_object()
        for name, element in value.items():
            writer.name(name)
            self._element.write(writer, element)
        writer.end_object()


@dataclass(frozen=True)
class _Binding:
    """Connects one dataclass field to one JSON member."""

    attribute: str  # the name in Python
    json_name: str  # the name in the document
    required: bool
    adapter: JsonAdapter


class _ClassAdapter(JsonAdapter):
    def __init__(self, cls: type, bindings: list[_Binding]) -> None:
        self._cls = cls
        self._bindings = bindings
        self._by_json_name = {binding.json_name: binding for binding in bindings}
        if len(self._by_json_name) != len(bindings):
            raise ValueError(f"two fields of {cls.__name__} share one JSON name")

    def read(self, reader: JsonReader) -> Any:
        values: dict[str, Any] = {}
        reader.begin_object()
        while reader.has_next():
            binding = self._by_json_name.get(reader.next_name())
            if binding is None:
                reader.skip_value()
            else:
                values[binding.attribute] = binding.adapter.read(reader)
        for binding in self._bindings:
            if binding.required and binding.attribute not in values:
                raise JsonDataError(f"Required value {binding.json_name!r} missing", reader.path)
        reader.end_object()
        return self._cls(**values)

    def write(self, writer: JsonWriter, value: Any) -> None:
        _check(value, self._cls)
        writer.begin_object()
        for binding in self._bindings:
            writer.name(binding.json_name)  # Repair 4: use the document's name, as read does
            binding.adapter.write(writer, getattr(value, binding.attribute))
        writer.end_object()


class _DeferredAdapter(JsonAdapter):
    """Stands in for an adapter that is still being built, so that a type can contain itself."""

    def __init__(self) -> None:
        self.target: Optional[JsonAdapter] = None

    def _ready(self) -> JsonAdapter:
        if self.target is None:
            raise RuntimeError("the adapter was used before it was complete")
        return self.target

    def read(self, reader: JsonReader) -> Any:
        return self._ready().read(reader)

    def write(self, writer: JsonWriter, value: Any) -> None:
        self._ready().write(writer, value)


# ---------------------------------------------------------------- layer 4: the registry

Qualifiers = frozenset[str]
Factory = Callable[[Any, Qualifiers, "Moshi"], Optional[JsonAdapter]]

_SCALARS: dict[Any, JsonAdapter] = {
    str: _StringAdapter(), int: _IntAdapter(), float: _FloatAdapter(), bool: _BoolAdapter(),
}


def _scalar_factory(type_: Any, qualifiers: Qualifiers, moshi: "Moshi") -> Optional[JsonAdapter]:
    if qualifiers or not isinstance(type_, type):
        return None
    return _SCALARS.get(type_)


def _optional_factory(type_: Any, qualifiers: Qualifiers, moshi: "Moshi") -> Optional[JsonAdapter]:
    if get_origin(type_) not in (Union, types.UnionType):
        return None
    others = [arg for arg in get_args(type_) if arg is not type(None)]
    if len(others) != 1:
        return None
    return moshi.adapter(others[0], qualifiers).null_safe()


def _collection_factory(type_: Any, qualifiers: Qualifiers, moshi: "Moshi") -> Optional[JsonAdapter]:
    args = get_args(type_)
    if qualifiers:
        return None
    if get_origin(type_) is list and len(args) == 1:
        return _ListAdapter(moshi.adapter(args[0]))
    if get_origin(type_) is dict and len(args) == 2 and args[0] is str:
        return _DictAdapter(moshi.adapter(args[1]))
    return None


def _class_factory(type_: Any, qualifiers: Qualifiers, moshi: "Moshi") -> Optional[JsonAdapter]:
    if qualifiers or not isinstance(type_, type) or not is_dataclass(type_):
        return None
    hints = get_type_hints(type_, include_extras=True)
    bindings = []
    for item in fields(type_):
        if item.init:
            bindings.append(_Binding(
                attribute=item.name,
                json_name=item.metadata.get("json", item.name),
                required=item.default is MISSING and item.default_factory is MISSING,
                adapter=moshi.adapter(hints[item.name]),
            ))
    return _ClassAdapter(type_, bindings)


_BUILT_IN: tuple[Factory, ...] = (
    _scalar_factory, _optional_factory, _collection_factory, _class_factory,
)


class Moshi:
    """Finds the adapter for a type. Earlier factories win, and the built-in ones come last."""

    def __init__(self, factories: Iterable[Factory] = ()) -> None:
        self._factories: tuple[Factory, ...] = (*factories, *_BUILT_IN)
        self._cache: dict[Any, JsonAdapter] = {}
        self._pending: dict[Any, _DeferredAdapter] = {}  # lookups that have not finished
        self._completed: dict[Any, JsonAdapter] = {}  # finished parts of the outermost lookup

    def adapter(self, type_: Any, qualifiers: Iterable[str] = ()) -> JsonAdapter:
        """Return the adapter for a type and a set of qualifiers. Raise ValueError if none fits."""
        type_, wanted = _split(type_, qualifiers)
        key = (type_, wanted)  # Repair 5: the qualifiers are part of the identity
        for known in (self._cache, self._completed, self._pending):
            if key in known:
                return known[key]
        deferred = self._pending[key] = _DeferredAdapter()
        try:
            created = self._create(0, type_, wanted)
        except BaseException:
            self._completed.clear()  # these may point at the adapter that failed
            raise
        finally:
            del self._pending[key]
        deferred.target = created
        self._completed[key] = created
        if not self._pending:
            self._cache.update(self._completed)
            self._completed.clear()
        return created

    def next_adapter(self, skip_past: Factory, type_: Any,
                     qualifiers: Iterable[str] = ()) -> JsonAdapter:
        """Return the adapter from the factories that come after `skip_past`.

        Raise ValueError when `skip_past` is not registered, or when no later factory fits.
        """
        type_, wanted = _split(type_, qualifiers)
        for position, factory in enumerate(self._factories):
            if factory is skip_past:
                return self._create(position + 1, type_, wanted)  # Repair 6: start after it
        raise ValueError("skip_past is not a registered factory")

    def _create(self, start: int, type_: Any, qualifiers: Qualifiers) -> JsonAdapter:
        for factory in self._factories[start:]:
            created = factory(type_, qualifiers, self)
            if created is not None:
                return created
        suffix = f" with qualifiers {sorted(qualifiers)}" if qualifiers else ""
        raise ValueError(f"no adapter for {type_!r}{suffix}")


def _split(type_: Any, qualifiers: Iterable[str]) -> tuple[Any, Qualifiers]:
    """Separate Annotated[int, "hex"] into int and {"hex"}, and add the given qualifiers."""
    if isinstance(qualifiers, str):
        raise ValueError("qualifiers must be a collection of str")
    found = set(qualifiers)
    if get_origin(type_) is Annotated:
        found.update(extra for extra in type_.__metadata__ if isinstance(extra, str))
        type_ = type_.__origin__
    return type_, frozenset(found)
