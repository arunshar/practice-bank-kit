"""s068: Dictionary with arbitrary key and value types.

GenericDictionary    base answer: copies every pair into one block of bytes
ComparerDictionary   variant 1: keeps references, with a caller-supplied hash and equality rule
to_bytes, from_bytes turn a supported item into bytes and back
make_byte_hash       draws a random hash function for bytes

No class here stores its entries in a dict, a set or any other built-in hash table.
"""

import random
import struct
from typing import Any, Callable, Optional

INITIAL_BUCKETS = 16
WASTE_ALLOWANCE = 1024

_PRIME = 2**61 - 1
_CHUNK = 7  # seven bytes are below 2**56, so each chunk is smaller than _PRIME
_WORD_MASK = 2**64 - 1
_END = -1  # no next entry
_REMOVED = -2  # the entry itself is dead

ByteHash = Callable[[bytes], int]


# ---------------------------------------------------------------- items to bytes

_CONTAINER_TAGS = {tuple: b"(", list: b"[", dict: b"{"}


def _append_count(out: bytearray, number: int) -> None:
    """Append a non-negative integer, seven bits per byte, lowest bits first."""
    while number >= 128:
        out.append(number % 128 + 128)
        number //= 128
    out.append(number)


def _encode(item: Any, as_key: bool) -> bytes:
    out = bytearray()
    open_containers: set[int] = set()  # containers around the current item, to detect a cycle
    stack: list[tuple[bool, Any]] = [(False, item)]
    while stack:
        leaving, current = stack.pop()
        if leaving:
            open_containers.remove(id(current))
            continue
        kind = type(current)
        if current is None:
            out += b"N"
        elif kind is bool:
            out += b"T" if current else b"F"
        elif kind is int:
            body = current.to_bytes(current.bit_length() // 8 + 1, "big", signed=True)
            out += b"I"
            _append_count(out, len(body))
            out += body
        elif kind is float:
            if as_key:
                if current != current:
                    current = float("nan")  # every NaN becomes one key
                elif current == 0.0:
                    current = 0.0  # -0.0 becomes 0.0
            out += b"D" + struct.pack(">d", current)
        elif kind is str or kind is bytes:
            # "surrogatepass" keeps lone surrogates, which Python strings may hold.
            body = current if kind is bytes else current.encode("utf-8", "surrogatepass")
            out += b"B" if kind is bytes else b"S"
            _append_count(out, len(body))
            out += body
        elif kind is tuple or (kind in (list, dict) and not as_key):
            if id(current) in open_containers:
                raise ValueError("an item must not contain itself")
            open_containers.add(id(current))
            stack.append((True, current))
            out += _CONTAINER_TAGS[kind]
            _append_count(out, len(current))
            children = current
            if kind is dict:
                children = [part for pair in current.items() for part in pair]
            stack.extend((False, child) for child in reversed(children))
        else:
            role = "key" if as_key else "value"
            raise TypeError(f"unsupported {role} type: {kind.__name__}")
    return bytes(out)


def to_bytes(item: Any) -> bytes:
    """Return bytes from which from_bytes rebuilds an equal item of the same type.

    Raise TypeError for an unsupported type and ValueError for an item that contains itself.
    """
    return _encode(item, as_key=False)


def from_bytes(data: bytes) -> Any:
    """Return the item that to_bytes turned into data. Raise ValueError when data is malformed."""
    position = 0

    def take(length: int) -> bytes:
        nonlocal position
        if length > len(data) - position:
            raise ValueError("the data ends too early")
        position += length
        return bytes(data[position - length:position])

    def take_count() -> int:
        number, shift = 0, 0
        while True:
            byte = take(1)[0]
            number |= (byte & 127) << shift
            if byte < 128:
                return number
            shift += 7

    def close(tag: bytes, children: list[Any]) -> Any:
        if tag == b"[":
            return children
        if tag == b"(":
            return tuple(children)
        try:
            mapping = dict(zip(children[::2], children[1::2]))
        except TypeError as error:
            raise ValueError("a mapping has an unhashable key") from error
        if 2 * len(mapping) != len(children):
            raise ValueError("a mapping has the same key twice")
        return mapping

    open_items: list[tuple[bytes, int, list[Any]]] = []  # tag, children expected, children read
    while True:
        tag = take(1)
        if tag == b"N":
            item: Any = None
        elif tag == b"T" or tag == b"F":
            item = tag == b"T"
        elif tag == b"I":
            item = int.from_bytes(take(take_count()), "big", signed=True)
        elif tag == b"D":
            item = struct.unpack(">d", take(8))[0]
        elif tag == b"S":
            item = take(take_count()).decode("utf-8", "surrogatepass")
        elif tag == b"B":
            item = take(take_count())
        elif tag in (b"(", b"[", b"{"):
            expected = take_count() * (2 if tag == b"{" else 1)
            if expected:
                open_items.append((tag, expected, []))
                continue
            item = close(tag, [])
        else:
            raise ValueError(f"unknown tag {tag!r}")
        # The item is complete, so it may complete the containers around it too.
        while open_items:
            tag, expected, children = open_items[-1]
            children.append(item)
            if len(children) < expected:
                break
            open_items.pop()
            item = close(tag, children)
        else:
            if position != len(data):
                raise ValueError("there is extra data after the item")
            return item


# ---------------------------------------------------------------- hashing


def make_byte_hash(rng: Optional[random.Random] = None) -> ByteHash:
    """Return a function from bytes to an integer in 0 to 2**61 - 2.

    Equal inputs give equal results. The same seeded rng gives the same function.
    """
    source = rng if rng is not None else random.SystemRandom()
    base = source.randrange(_PRIME)
    factor = source.randrange(1, _PRIME)
    shift = source.randrange(_PRIME)

    def byte_hash(data: bytes) -> int:
        # The length and the chunks are the coefficients of a polynomial in base.
        total = len(data)
        for start in range(0, len(data), _CHUNK):
            chunk = int.from_bytes(data[start:start + _CHUNK], "big")
            total = (total * base + chunk) % _PRIME
        return (factor * total + shift) % _PRIME

    return byte_hash


# ---------------------------------------------------------------- base problem


class GenericDictionary:
    """A dictionary that keeps its own copy of every key and value.

    hash_function, when given, maps the bytes of a key to an integer. It exists for tests.
    """

    # Layout of one record in _log: header, key bytes, value bytes.
    # Header: offset of the next record in the bucket, hash, key length, value length.
    _HEADER = struct.Struct("<qQQQ")
    _NEXT = struct.Struct("<q")

    def __init__(self, hash_function: Optional[ByteHash] = None) -> None:
        self._hash = hash_function if hash_function is not None else make_byte_hash()
        self._heads = [_END] * INITIAL_BUCKETS  # offset of the first record in each bucket
        self._log = bytearray()
        self._size = 0
        self._live = 0

    def __len__(self) -> int:
        """Return the number of keys."""
        return self._size

    def bucket_count(self) -> int:
        """Return the current number of buckets."""
        return len(self._heads)

    def live_bytes(self) -> int:
        """Return the number of bytes that the present entries take."""
        return self._live

    def storage_bytes(self) -> int:
        """Return the number of bytes held for entries, with the space that removals left."""
        return len(self._log)

    def put(self, key: Any, value: Any) -> None:
        """Store a copy of the pair, and replace the old value when the key is present."""
        # Both conversions come first, so a refused call changes nothing.
        key_bytes = _encode(key, as_key=True)
        value_bytes = _encode(value, as_key=False)
        code, previous, offset = self._find(key_bytes)
        if offset != _END:
            self._unlink(code, previous, offset)
        bucket = code % len(self._heads)
        header = self._HEADER.pack(self._heads[bucket], code, len(key_bytes), len(value_bytes))
        self._heads[bucket] = len(self._log)
        self._log += header
        self._log += key_bytes
        self._log += value_bytes
        self._size += 1
        self._live += len(header) + len(key_bytes) + len(value_bytes)
        # Integer form of size / buckets > 3/4. Exactly 3/4 full does not grow.
        if self._size * 4 > len(self._heads) * 3:
            self._double()
        self._compact_if_wasteful()

    def get(self, key: Any, default: Any = None) -> Any:
        """Return a copy of the value stored under key, or default when the key is absent."""
        _, _, offset = self._find(_encode(key, as_key=True))
        if offset == _END:
            return default
        return from_bytes(self._parts(offset)[1])

    def contains(self, key: Any) -> bool:
        """Return True when the key is present."""
        return self._find(_encode(key, as_key=True))[2] != _END

    def remove(self, key: Any) -> bool:
        """Delete the key. Return True when it was present and False otherwise."""
        code, previous, offset = self._find(_encode(key, as_key=True))
        if offset == _END:
            return False
        self._unlink(code, previous, offset)
        self._compact_if_wasteful()
        return True

    def items(self) -> list[tuple[Any, Any]]:
        """Return copies of all pairs, in the order of the latest put of each key."""
        pairs = []
        offset = 0
        while offset < len(self._log):
            following, _, key_length, value_length = self._HEADER.unpack_from(self._log, offset)
            if following != _REMOVED:
                key_bytes, value_bytes = self._parts(offset)
                pairs.append((from_bytes(key_bytes), from_bytes(value_bytes)))
            offset += self._HEADER.size + key_length + value_length
        return pairs

    def _parts(self, offset: int) -> tuple[bytes, bytes]:
        _, _, key_length, value_length = self._HEADER.unpack_from(self._log, offset)
        key_start = offset + self._HEADER.size
        value_start = key_start + key_length
        return (
            bytes(self._log[key_start:value_start]),
            bytes(self._log[value_start:value_start + value_length]),
        )

    def _find(self, key_bytes: bytes) -> tuple[int, int, int]:
        """Return the hash, the record before the match in its bucket, and the match or _END."""
        code = self._hash(key_bytes) & _WORD_MASK
        previous, offset = _END, self._heads[code % len(self._heads)]
        while offset != _END:
            following, stored_code, key_length, _ = self._HEADER.unpack_from(self._log, offset)
            # The two integer checks skip almost every byte-by-byte comparison.
            if (
                stored_code == code
                and key_length == len(key_bytes)
                and self._log.startswith(key_bytes, offset + self._HEADER.size)
            ):
                break
            previous, offset = offset, following
        return code, previous, offset

    def _unlink(self, code: int, previous: int, offset: int) -> None:
        following, _, key_length, value_length = self._HEADER.unpack_from(self._log, offset)
        if previous == _END:
            self._heads[code % len(self._heads)] = following
        else:
            self._NEXT.pack_into(self._log, previous, following)
        self._NEXT.pack_into(self._log, offset, _REMOVED)
        self._size -= 1
        self._live -= self._HEADER.size + key_length + value_length

    def _double(self) -> None:
        """Relink every record. The records stay in place, so no key or value bytes move."""
        old_heads = self._heads
        self._heads = [_END] * (2 * len(old_heads))
        for offset in old_heads:
            while offset != _END:
                following, code, _, _ = self._HEADER.unpack_from(self._log, offset)
                self._link(offset, code)
                offset = following

    def _link(self, offset: int, code: int) -> None:
        bucket = code % len(self._heads)
        self._NEXT.pack_into(self._log, offset, self._heads[bucket])
        self._heads[bucket] = offset

    def _compact_if_wasteful(self) -> None:
        if len(self._log) <= 2 * self._live + WASTE_ALLOWANCE:
            return
        old_log = self._log
        self._log = bytearray()
        # Clear only the buckets in use. A new slot table would cost time in proportion to the
        # largest size so far, even when few keys are left.
        offset = 0
        while offset < len(old_log):
            following, code, key_length, value_length = self._HEADER.unpack_from(old_log, offset)
            if following != _REMOVED:
                self._heads[code % len(self._heads)] = _END
            offset += self._HEADER.size + key_length + value_length
        offset = 0
        while offset < len(old_log):
            following, code, key_length, value_length = self._HEADER.unpack_from(old_log, offset)
            end = offset + self._HEADER.size + key_length + value_length
            if following != _REMOVED:
                new_offset = len(self._log)
                self._log += old_log[offset:end]
                self._link(new_offset, code)
            offset = end


# ---------------------------------------------------------------- variant 1


def _default_equals(left: Any, right: Any) -> bool:
    return left is right or left == right


class ComparerDictionary:
    """A dictionary that keeps the caller's own key and value objects.

    hash_function and equals decide which keys are the same. They default to Python's rules.
    """

    def __init__(
        self,
        hash_function: Callable[[Any], int] = hash,
        equals: Optional[Callable[[Any, Any], bool]] = None,
    ) -> None:
        self._hash = hash_function
        self._equals = _default_equals if equals is None else equals
        self._heads = [_END] * INITIAL_BUCKETS  # index of the first entry in each bucket
        # Entry i is (codes[i], next[i], keys[i], values[i]).
        self._codes: list[int] = []
        self._next: list[int] = []
        self._keys: list[Any] = []
        self._values: list[Any] = []
        self._free: list[int] = []  # entries that a removal left empty

    def __len__(self) -> int:
        """Return the number of keys."""
        return len(self._keys) - len(self._free)

    def bucket_count(self) -> int:
        """Return the current number of buckets."""
        return len(self._heads)

    def put(self, key: Any, value: Any) -> None:
        """Store the pair. When an equal key is present, keep that key and replace its value."""
        code, _, index = self._find(key)
        if index != _END:
            self._values[index] = value
            return
        bucket = code % len(self._heads)
        if self._free:
            index = self._free.pop()
        else:
            index = len(self._keys)
            for column in (self._codes, self._next, self._keys, self._values):
                column.append(None)
        self._codes[index] = code
        self._next[index] = self._heads[bucket]
        self._keys[index] = key
        self._values[index] = value
        self._heads[bucket] = index
        if len(self) * 4 > len(self._heads) * 3:
            self._double()

    def get(self, key: Any, default: Any = None) -> Any:
        """Return the stored value object, or default when the key is absent."""
        index = self._find(key)[2]
        return default if index == _END else self._values[index]

    def contains(self, key: Any) -> bool:
        """Return True when an equal key is present."""
        return self._find(key)[2] != _END

    def remove(self, key: Any) -> bool:
        """Delete the key. Return True when it was present and False otherwise."""
        code, previous, index = self._find(key)
        if index == _END:
            return False
        if previous == _END:
            self._heads[code % len(self._heads)] = self._next[index]
        else:
            self._next[previous] = self._next[index]
        self._next[index] = _REMOVED
        # Drop the references, or the garbage collector could never free these objects.
        self._keys[index] = self._values[index] = None
        self._free.append(index)
        return True

    def items(self) -> list[tuple[Any, Any]]:
        """Return all pairs in no promised order."""
        return [
            (self._keys[index], self._values[index])
            for index, following in enumerate(self._next)
            if following != _REMOVED
        ]

    def _find(self, key: Any) -> tuple[int, int, int]:
        code = self._hash(key) & _WORD_MASK
        previous, index = _END, self._heads[code % len(self._heads)]
        while index != _END:
            if self._codes[index] == code and self._equals(self._keys[index], key):
                break
            previous, index = index, self._next[index]
        return code, previous, index

    def _double(self) -> None:
        self._heads = [_END] * (2 * len(self._heads))
        # A put fills free entries first, so none is left when the size reaches a new record.
        for index, code in enumerate(self._codes):
            bucket = code % len(self._heads)
            self._next[index] = self._heads[bucket]
            self._heads[bucket] = index
