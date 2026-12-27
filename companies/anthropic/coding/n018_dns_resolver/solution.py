"""Reference solution for n018: a simulated DNS resolver built in steps."""

from __future__ import annotations

import time
from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Future
from dataclasses import dataclass
from threading import Lock

MAX_NAME_LENGTH = 253
MAX_LABEL_LENGTH = 63


class DnsError(Exception):
    """Base class of every resolution failure. `name` is the name that failed."""

    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.name = name


class NameNotFound(DnsError):
    """A source answered, and it says that the name does not exist."""


class NoRecord(DnsError):
    """The name exists, but it has no record of the asked type and no alias."""


class SourceFailure(DnsError):
    """A source could not answer. The resolver raises it when every source failed."""


class AliasLoop(DnsError):
    """The alias chain came back to a name that this query already visited."""


def normalize_name(name: str) -> str:
    """Return the name in lower case without its one optional trailing dot.

    Raise ValueError when the name is not a valid name under the stated rules.
    """
    if not isinstance(name, str):
        raise ValueError(f"name must be a string, got {name!r}")
    # "!" to "~" is printable ASCII without the space. Checking this before
    # lower() keeps Unicode case rules out of the picture.
    if not all("!" <= char <= "~" for char in name):
        raise ValueError(f"name has a character that is not allowed: {name!r}")
    normalized = name.lower().removesuffix(".")
    if len(normalized) > MAX_NAME_LENGTH:
        raise ValueError(f"name is too long: {len(normalized)} characters")
    for label in normalized.split("."):
        if not 1 <= len(label) <= MAX_LABEL_LENGTH:
            raise ValueError(f"name has an empty or too long label: {name!r}")
    return normalized


def _normalize_type(rtype: str) -> str:
    if not isinstance(rtype, str) or not rtype.isascii() or not rtype.isalnum():
        raise ValueError(f"record type must be ASCII letters and digits: {rtype!r}")
    return rtype.upper()


@dataclass(frozen=True)
class Record:
    """One DNS record: a type, a text value and a TTL in whole seconds.

    The type is stored in upper case, and a CNAME value is stored as a
    normalized name. Raise ValueError for a bad type, value or TTL.
    """

    rtype: str
    value: str
    ttl: int

    def __post_init__(self) -> None:
        # The dataclass is frozen, so the cleaned fields go in this way.
        # The type rule is written out here, so that the class stands alone.
        if not isinstance(self.rtype, str) or not self.rtype.isascii() or not self.rtype.isalnum():
            raise ValueError(f"record type must be ASCII letters and digits: {self.rtype!r}")
        object.__setattr__(self, "rtype", self.rtype.upper())
        if not isinstance(self.value, str) or not self.value:
            raise ValueError("value must be a non-empty string")
        if self.rtype == "CNAME":
            object.__setattr__(self, "value", normalize_name(self.value))
        if type(self.ttl) is not int or self.ttl < 0:
            raise ValueError(f"ttl must be an int of 0 or more, got {self.ttl!r}")


# A source takes a normalized name and returns every record at that name.
# It raises NameNotFound or SourceFailure when it has no answer.
Source = Callable[[str], Sequence[Record]]


class StaticSource:
    """A source over a fixed {name: records} map."""

    def __init__(self, zone: Mapping[str, Sequence[Record]]) -> None:
        """Copy the map. Keys that normalize to one name join in map order."""
        self._zone: dict[str, list[Record]] = {}
        for name, records in zone.items():
            self._zone.setdefault(normalize_name(name), []).extend(records)

    def __call__(self, name: str) -> list[Record]:
        """Return all records at a normalized name, or raise NameNotFound."""
        if name not in self._zone:
            raise NameNotFound(name)
        return list(self._zone[name])


def _select(records: Sequence[Record], rtype: str) -> tuple[Record, ...]:
    """Pick what answers the question: the asked type, else the first alias."""
    direct = tuple(record for record in records if record.rtype == rtype)
    if direct:
        return direct
    return tuple(record for record in records if record.rtype == "CNAME")[:1]


class Resolver:
    """A thread-safe resolver over an ordered list of sources."""

    def __init__(
        self,
        sources: Sequence[Source],
        clock: Callable[[], float] = time.monotonic,
        capacity: int | None = None,
    ) -> None:
        """Set the sources, the clock in seconds and the limit on kept names.

        A capacity of None means no limit. Raise ValueError when there is no
        source or when the capacity is not None and not an int of 1 or more.
        """
        if not sources:
            raise ValueError("at least one source is needed")
        if capacity is not None and (type(capacity) is not int or capacity < 1):
            raise ValueError("capacity must be None or an int of 1 or more")
        self._sources = tuple(sources)
        self._clock = clock
        self._capacity = capacity
        # One lock guards both maps, so "not cached and nobody is fetching"
        # is a single atomic decision.
        self._lock = Lock()
        self._cache: OrderedDict[str, tuple[float, tuple[Record, ...]]] = OrderedDict()
        self._flights: dict[str, Future[tuple[Record, ...]]] = {}

    def resolve(self, name: str, rtype: str = "A") -> list[str]:
        """Return the values of the asked type for the name, in source order.

        Aliases are followed as the problem states. Raise a DnsError subclass
        when there is no answer, and ValueError for a bad name or type.
        """
        current = normalize_name(name)
        wanted = _normalize_type(rtype)
        visited: set[str] = set()  # local to this call, never shared
        while True:
            if current in visited:
                raise AliasLoop(current)
            visited.add(current)
            answer = self._records_for(current, wanted)
            if not answer:
                raise NoRecord(current)
            if answer[0].rtype == wanted:
                return [record.value for record in answer]
            current = answer[0].value

    def _records_for(self, name: str, rtype: str) -> tuple[Record, ...]:
        """Answer one hop from the cache, from a running fetch, or by fetching."""
        with self._lock:
            cached = self._read_cache(name, rtype)
            if cached:
                return cached
            flight = self._flights.get(name)
            is_leader = flight is None
            if flight is None:
                flight = self._flights[name] = Future()
        if not is_leader:
            # The leader is inside one source call and never waits for another
            # flight, so this wait cannot be part of a circular wait.
            return _select(flight.result(), rtype)

        try:
            records = self._ask_sources(name)
            fetched_at = self._clock()
        except BaseException as error:
            # Every exit must release the waiting threads, even on a bug.
            with self._lock:
                del self._flights[name]
            flight.set_exception(error)
            raise
        with self._lock:
            # Store and unregister together. A gap here would let a late
            # caller see neither the cache entry nor the running fetch.
            self._write_cache(name, fetched_at, records)
            del self._flights[name]
        flight.set_result(records)
        return _select(records, rtype)

    def _ask_sources(self, name: str) -> tuple[Record, ...]:
        """Try the sources in order. Only SourceFailure moves to the next one."""
        last_failure: SourceFailure | None = None
        for source in self._sources:
            try:
                return tuple(source(name))
            except SourceFailure as failure:
                last_failure = failure
        raise SourceFailure(name) from last_failure

    def _read_cache(self, name: str, rtype: str) -> tuple[Record, ...]:
        """Return the live answer or (). The caller holds the lock."""
        if name not in self._cache:
            return ()
        fetched_at, records = self._cache[name]
        answer = _select(records, rtype)
        now = self._clock()
        if not answer or any(now >= fetched_at + record.ttl for record in answer):
            return ()
        self._cache.move_to_end(name)
        return answer

    def _write_cache(
        self, name: str, fetched_at: float, records: tuple[Record, ...]
    ) -> None:
        """Keep the newest answer for the name. The caller holds the lock."""
        self._cache[name] = (fetched_at, records)
        self._cache.move_to_end(name)
        if self._capacity is not None and len(self._cache) > self._capacity:
            self._cache.popitem(last=False)


def resolve_first(resolver: Resolver, names: Sequence[str], rtype: str = "A") -> list[str]:
    """Return the answer of the first name in the list that resolves.

    When every name fails with a DnsError, raise the error of the first name.
    Raise ValueError for an empty list. Other errors are not hidden.
    """
    if not names:
        raise ValueError("at least one name is needed")
    first_error: DnsError | None = None
    for name in names:
        try:
            return resolver.resolve(name, rtype)
        except DnsError as error:
            first_error = first_error or error
    assert first_error is not None
    raise first_error
