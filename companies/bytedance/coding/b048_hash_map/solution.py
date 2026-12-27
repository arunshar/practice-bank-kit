"""b048: Build a hash map from scratch.

MyHashMap             base answer: separate chaining, a random hash and doubling
LinearProbingHashMap  variant 1: open addressing, with deletion that leaves no markers
IncrementalHashMap    variant 2: chaining whose resize is spread over later calls
DirectAddressMap      variant 3: one array slot for each possible key
run_commands          console form of the base problem

No class here uses a dict, a set or any other built-in hash table.
"""

import random
from typing import Callable, Optional

MAX_KEY = 10**6
MAX_VALUE = 10**6
MISSING = -1  # returned by get for an absent key, never a legal value
INITIAL_BUCKETS = 16
HASH_PRIME = 2**61 - 1  # a prime far above MAX_KEY

HashFunction = Callable[[int], int]


def _check_key(key: int) -> None:
    if type(key) is not int or not 0 <= key <= MAX_KEY:
        raise ValueError(f"key must be an integer from 0 to {MAX_KEY}")


def _check_value(value: int) -> None:
    if type(value) is not int or not 0 <= value <= MAX_VALUE:
        raise ValueError(f"value must be an integer from 0 to {MAX_VALUE}")


def make_universal_hash(rng: Optional[random.Random] = None) -> HashFunction:
    """Draw h(key) = (a * key + b) mod p at random, with a != 0.

    After a final "mod m", two different keys collide with probability at most 1/m.
    """
    source = rng if rng is not None else random.SystemRandom()
    a = source.randrange(1, HASH_PRIME)
    b = source.randrange(HASH_PRIME)
    return lambda key: (a * key + b) % HASH_PRIME


class MyHashMap:
    """Separate chaining. Each bucket is a short list of [key, value] pairs."""

    def __init__(self, hash_function: Optional[HashFunction] = None) -> None:
        self._hash = hash_function if hash_function is not None else make_universal_hash()
        self._buckets: list[list[list[int]]] = [[] for _ in range(INITIAL_BUCKETS)]
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def bucket_count(self) -> int:
        return len(self._buckets)

    def _bucket(self, key: int) -> list[list[int]]:
        return self._buckets[self._hash(key) % len(self._buckets)]

    def get(self, key: int) -> int:
        _check_key(key)
        for stored_key, stored_value in self._bucket(key):
            if stored_key == key:
                return stored_value
        return MISSING

    def put(self, key: int, value: int) -> None:
        _check_key(key)
        _check_value(value)
        bucket = self._bucket(key)
        for pair in bucket:
            if pair[0] == key:
                pair[1] = value
                return
        bucket.append([key, value])
        self._size += 1
        # Integer form of size / buckets > 3/4. Exactly 3/4 full does not grow.
        if self._size * 4 > len(self._buckets) * 3:
            self._double()

    def remove(self, key: int) -> None:
        _check_key(key)
        bucket = self._bucket(key)
        for position, pair in enumerate(bucket):
            if pair[0] == key:
                # Order inside a bucket does not matter, so the last pair fills the gap.
                bucket[position] = bucket[-1]
                bucket.pop()
                self._size -= 1
                return

    def _double(self) -> None:
        old_buckets = self._buckets
        self._buckets = [[] for _ in range(2 * len(old_buckets))]
        for bucket in old_buckets:
            for pair in bucket:
                # The bucket count changed, so every index must be computed again.
                self._bucket(pair[0]).append(pair)


class LinearProbingHashMap:
    """Open addressing. Each slot holds one pair, and a full slot sends the search one step right.

    Invariant: no slot is empty between the home slot of a stored key and the slot that holds it.
    """

    def __init__(self, hash_function: Optional[HashFunction] = None) -> None:
        self._hash = hash_function if hash_function is not None else make_universal_hash()
        self._slots: list[Optional[tuple[int, int]]] = [None] * INITIAL_BUCKETS
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def bucket_count(self) -> int:
        return len(self._slots)

    def _home(self, key: int) -> int:
        return self._hash(key) % len(self._slots)

    def _find(self, key: int) -> int:
        """Return the slot that holds key, or the empty slot where the search ends.

        The table is at most half full, so an empty slot exists and the loop ends.
        """
        slot = self._home(key)
        while True:
            entry = self._slots[slot]
            if entry is None or entry[0] == key:
                return slot
            slot = (slot + 1) % len(self._slots)

    def get(self, key: int) -> int:
        _check_key(key)
        entry = self._slots[self._find(key)]
        return MISSING if entry is None else entry[1]

    def put(self, key: int, value: int) -> None:
        _check_key(key)
        _check_value(value)
        slot = self._find(key)
        is_new = self._slots[slot] is None
        self._slots[slot] = (key, value)
        if is_new:
            self._size += 1
            if self._size * 2 > len(self._slots):  # exactly half full does not grow
                self._double()

    def remove(self, key: int) -> None:
        _check_key(key)
        hole = self._find(key)
        if self._slots[hole] is None:
            return
        self._size -= 1
        count = len(self._slots)
        slot = hole
        while True:
            slot = (slot + 1) % count
            entry = self._slots[slot]
            if entry is None:
                break
            # The entry may move into the hole when its home is at or before the hole,
            # measured backward around the circle from its present slot.
            if (slot - self._home(entry[0])) % count >= (slot - hole) % count:
                self._slots[hole] = entry
                hole = slot
        self._slots[hole] = None

    def _double(self) -> None:
        old_slots = self._slots
        self._slots = [None] * (2 * len(old_slots))
        for entry in old_slots:
            if entry is not None:
                self._slots[self._find(entry[0])] = entry


class IncrementalHashMap:
    """Chaining in which each call moves at most two old buckets, so no call moves every key.

    Invariant: while a move is in progress, old buckets before _next_old are already moved. A key
    whose old bucket is not moved yet belongs to the old table, and any other key belongs to the
    new one. Every key therefore has exactly one bucket at any moment.
    """

    BUCKETS_PER_CALL = 2

    def __init__(self, hash_function: Optional[HashFunction] = None) -> None:
        self._hash = hash_function if hash_function is not None else make_universal_hash()
        # A bucket is created on first use, so a new table is only a block of None.
        self._buckets: list[Optional[list[list[int]]]] = [None] * INITIAL_BUCKETS
        self._old: Optional[list[Optional[list[list[int]]]]] = None
        self._next_old = 0
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def bucket_count(self) -> int:
        """Return the size of the newest table."""
        return len(self._buckets)

    def _move_some(self) -> None:
        if self._old is None:
            return
        stop = min(self._next_old + self.BUCKETS_PER_CALL, len(self._old))
        while self._next_old < stop:
            for pair in self._old[self._next_old] or []:
                index = self._hash(pair[0]) % len(self._buckets)
                if self._buckets[index] is None:
                    self._buckets[index] = []
                self._buckets[index].append(pair)
            self._old[self._next_old] = None
            self._next_old += 1
        if self._next_old == len(self._old):
            self._old = None

    def _bucket(self, key: int) -> list[list[int]]:
        code = self._hash(key)
        table = self._buckets
        if self._old is not None and code % len(self._old) >= self._next_old:
            table = self._old
        index = code % len(table)
        if table[index] is None:
            table[index] = []
        return table[index]

    def get(self, key: int) -> int:
        _check_key(key)
        self._move_some()
        for stored_key, stored_value in self._bucket(key):
            if stored_key == key:
                return stored_value
        return MISSING

    def put(self, key: int, value: int) -> None:
        _check_key(key)
        _check_value(value)
        self._move_some()
        bucket = self._bucket(key)
        for pair in bucket:
            if pair[0] == key:
                pair[1] = value
                return
        bucket.append([key, value])
        self._size += 1
        if self._size * 4 > len(self._buckets) * 3:
            # With m old buckets, the move ends within m/2 calls. The next doubling needs at
            # least 3m/4 more puts, so _old is None here.
            self._old = self._buckets
            self._next_old = 0
            self._buckets = [None] * (2 * len(self._old))

    def remove(self, key: int) -> None:
        _check_key(key)
        self._move_some()
        bucket = self._bucket(key)
        for position, pair in enumerate(bucket):
            if pair[0] == key:
                bucket[position] = bucket[-1]
                bucket.pop()
                self._size -= 1
                return


class DirectAddressMap:
    """One slot for each possible key. This works only because the key range is small."""

    def __init__(self) -> None:
        self._values = [MISSING] * (MAX_KEY + 1)

    def get(self, key: int) -> int:
        _check_key(key)
        return self._values[key]

    def put(self, key: int, value: int) -> None:
        _check_key(key)
        _check_value(value)
        self._values[key] = value

    def remove(self, key: int) -> None:
        _check_key(key)
        self._values[key] = MISSING


def _parse_number(token: str) -> int:
    # str.isdigit accepts digits from other scripts, so compare with the ten ASCII digits.
    if not token or any(character not in "0123456789" for character in token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def run_commands(text: str) -> str:
    """Run the console form and return one line for each get, joined by newlines."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 1:
        raise ValueError("the first line must hold the number of calls")
    calls = lines[1:]
    if _parse_number(lines[0][0]) != len(calls):
        raise ValueError("the number of calls does not match the first line")
    table = MyHashMap()
    output: list[str] = []
    for name, *tokens in calls:
        numbers = [_parse_number(token) for token in tokens]
        if name == "put" and len(numbers) == 2:
            table.put(numbers[0], numbers[1])
        elif name == "get" and len(numbers) == 1:
            output.append(str(table.get(numbers[0])))
        elif name == "remove" and len(numbers) == 1:
            table.remove(numbers[0])
        else:
            raise ValueError(f"unknown call: {name} with {len(numbers)} numbers")
    return "\n".join(output)
