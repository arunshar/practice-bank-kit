"""x025: create one shared object on first use, safely, for many threads.

LazyShared is the answer to the base question. The other classes are the
simple version and the two alternatives that the follow-ups ask about.
"""

import threading
from typing import Any, Callable, Generic, Optional, TypeVar

T = TypeVar("T")

# A private marker for "nothing is published yet". None cannot play this role,
# because a factory is allowed to return None.
_MISSING: Any = object()


def _require_callable(value: object, name: str) -> None:
    if not callable(value):
        raise TypeError(f"{name} must be callable")


class SimpleShared(Generic[T]):
    """The simplest correct version, with no limit on locking.

    get_instance() returns the one object that factory() makes.
    """

    def __init__(self, factory: Callable[[], T]) -> None:
        """Store factory. Raise TypeError when it is not callable."""
        _require_callable(factory, "factory")
        self._factory = factory
        self._lock = threading.Lock()
        self._value: Any = _MISSING
        self._builder: Optional[int] = None

    def get_instance(self) -> T:
        """Return the shared object and create it on the first call.

        An exception from factory reaches the caller, and a later call tries
        again. Raise RuntimeError when factory calls get_instance() on this
        same object.
        """
        if self._builder == threading.get_ident():
            raise RuntimeError("the factory asked for the object it is building")
        with self._lock:  # Every call pays for this lock.
            if self._value is _MISSING:
                self._builder = threading.get_ident()
                try:
                    self._value = self._factory()
                finally:
                    self._builder = None
            return self._value


class LazyShared(Generic[T]):
    """Hold one shared object that is created on the first request."""

    def __init__(self, factory: Callable[[], T]) -> None:
        """Store factory without calling it.

        Raise TypeError when factory is not callable.
        """
        _require_callable(factory, "factory")
        self._factory: Optional[Callable[[], T]] = factory
        self._lock = threading.Lock()
        self._value: Any = _MISSING
        self._builder: Optional[int] = None  # id of the thread that is building

    def get_instance(self) -> T:
        """Return the shared object and create it on the first call.

        factory succeeds at most once. An exception from factory reaches the
        caller that ran it, and a later call tries again. Raise RuntimeError
        when factory calls get_instance() on this same object. Calls that
        start after the object exists acquire no lock.
        """
        # First check, without the lock. Read the field once into a local name,
        # so the value that is tested is the value that is returned.
        value = self._value
        if value is not _MISSING:
            return value

        # Only this thread ever writes its own id here, so this unlocked test
        # cannot be fooled by another thread.
        me = threading.get_ident()
        if self._builder == me:
            raise RuntimeError("the factory asked for the object it is building")

        with self._lock:
            # Second check. Another thread may have built the object while this
            # thread waited for the lock.
            if self._value is _MISSING:
                assert self._factory is not None
                self._builder = me
                try:
                    built = self._factory()  # Build completely first.
                finally:
                    self._builder = None
                self._value = built  # Publish last, with one assignment.
                self._factory = None  # Free whatever the factory captured.
            return self._value


class EagerShared(Generic[T]):
    """Hold one shared object that is created at construction time."""

    def __init__(self, factory: Callable[[], T]) -> None:
        """Call factory once, now. An exception from factory reaches the caller.

        Raise TypeError when factory is not callable.
        """
        _require_callable(factory, "factory")
        self._value: T = factory()

    def get_instance(self) -> T:
        """Return the shared object. This never calls factory."""
        return self._value


class _AtomicReference:
    """A small model of an atomic reference.

    Python's standard library has no public compare-and-set, so a lock stands
    in for the hardware instruction. Reads take no lock.
    """

    def __init__(self, value: Any) -> None:
        self._value = value
        self._lock = threading.Lock()

    def get(self) -> Any:
        return self._value

    def compare_and_set(self, expected: Any, new: Any) -> bool:
        with self._lock:
            if self._value is expected:
                self._value = new
                return True
            return False


class FirstPublishedShared(Generic[T]):
    """Hold one shared object when factory may safely run more than once.

    Several first callers may each run factory at the same time. Exactly one
    result is kept, and every caller receives that one.
    """

    def __init__(
        self,
        factory: Callable[[], T],
        on_discard: Optional[Callable[[T], None]] = None,
    ) -> None:
        """Store factory without calling it.

        on_discard, when given, is called once with each extra object that was
        built and not kept. It is not called with the kept object, even when
        factory returns that object again. An exception from on_discard reaches
        the caller whose object was discarded. Raise TypeError when an argument that is given is
        not callable.
        """
        _require_callable(factory, "factory")
        if on_discard is not None:
            _require_callable(on_discard, "on_discard")
        self._factory = factory
        self._on_discard = on_discard
        self._ref = _AtomicReference(_MISSING)
        self._local = threading.local()  # Marks threads that are inside factory.

    def get_instance(self) -> T:
        """Return the shared object and create it when none is kept yet.

        No caller waits for another caller's factory. An exception from factory
        reaches only its own caller. Raise RuntimeError when factory calls
        get_instance() on this same object and no object is kept yet.
        """
        value = self._ref.get()
        if value is not _MISSING:
            return value
        if getattr(self._local, "building", False):
            raise RuntimeError("the factory asked for the object it is building")
        self._local.building = True
        try:
            candidate = self._factory()
        finally:
            self._local.building = False
        if self._ref.compare_and_set(_MISSING, candidate):
            return candidate
        winner = self._ref.get()  # It is published and never changes.
        # A factory may return one existing object twice. That object is kept,
        # so it must not be discarded.
        if self._on_discard is not None and candidate is not winner:
            self._on_discard(candidate)
        return winner
