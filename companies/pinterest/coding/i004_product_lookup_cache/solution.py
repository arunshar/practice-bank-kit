"""i004: product lookups that call the repository less often. Standard library only."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional, Protocol

DEFAULT_TTL_SECONDS = 300


@dataclass(frozen=True)
class Product:
    """One product row. It is immutable, so callers can share one object safely."""

    product_id: str
    name: str


class ProductRepository(Protocol):
    """The source of truth. Any call may raise."""

    def get(self, product_id: str) -> Optional[Product]: ...

    def save(self, product: Product) -> None: ...

    def delete(self, product_id: str) -> None: ...


class Cache(Protocol):
    """A key-value store with expiry. Any call may raise."""

    def get(self, key: str) -> Optional[Product]: ...

    def set(self, key: str, value: Product, ttl_seconds: int) -> None: ...

    def delete(self, key: str) -> None: ...


class ProductLoadTimeout(TimeoutError):
    """A caller waited too long for a load that another caller had started."""


def _check_ttl(ttl_seconds: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as one second.
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise ValueError("ttl_seconds must be a positive integer")


def cache_key(product_id: str) -> str:
    """Return the text "product:" followed by product_id. Raise ValueError unless product_id is a non-empty string."""
    if not isinstance(product_id, str) or not product_id:
        raise ValueError("product_id must be a non-empty string")
    return f"product:{product_id}"


class InMemoryCache:
    """A Cache for one process. A value is gone once its age reaches ttl_seconds."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._entries: dict[str, tuple[Product, float]] = {}  # key -> (value, deadline)
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Product]:
        """Return the live value under key, or None."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            value, deadline = entry
            if self._clock() >= deadline:  # dead at the exact deadline
                del self._entries[key]
                return None
            return value

    def set(self, key: str, value: Product, ttl_seconds: int) -> None:
        """Store value under key for ttl_seconds. Raise ValueError unless ttl_seconds is a positive integer."""
        _check_ttl(ttl_seconds)
        with self._lock:
            self._entries[key] = (value, self._clock() + ttl_seconds)

    def delete(self, key: str) -> None:
        """Remove key. A missing key is not an error."""
        with self._lock:
            self._entries.pop(key, None)


class ProductService:
    """Base problem. Look up products, and stay correct when the cache is down."""

    def __init__(self, repository: ProductRepository, cache: Cache,
                 ttl_seconds: int = DEFAULT_TTL_SECONDS) -> None:
        _check_ttl(ttl_seconds)
        self._repository = repository
        self._cache = cache
        self._ttl_seconds = ttl_seconds
        self._stats = {"hits": 0, "misses": 0, "cache_errors": 0}
        self._stats_lock = threading.Lock()

    # ----- public API -----

    def get_product(self, product_id: str) -> Optional[Product]:
        """Return the product with this id, or None when it does not exist."""
        key = cache_key(product_id)
        cached = self._first_read(key)
        if cached is not None:
            return cached
        product = self._repository.get(product_id)  # its errors reach the caller
        if product is not None:
            self._write_cache(key, product)
        return product

    def update_product(self, product: Product) -> None:
        """Variant 1: Save the product so that later lookups see it."""
        cache_key(product.product_id)  # reject a bad id before any write
        try:
            self._repository.save(product)
        finally:
            # A failed save may still have committed (for example a lost reply), so the
            # old entry is dropped either way. An extra delete costs one extra miss.
            self.invalidate_product(product.product_id)

    def delete_product(self, product_id: str) -> None:
        """Variant 1: Delete the product so that later lookups return None."""
        cache_key(product_id)
        try:
            self._repository.delete(product_id)
        finally:
            self.invalidate_product(product_id)

    def invalidate_product(self, product_id: str) -> None:
        """Variant 1: Forget any stored copy of this product."""
        self._drop_from_cache(cache_key(product_id))

    def stats(self) -> dict[str, int]:
        """Return a dict with the integer counts "hits", "misses" and "cache_errors"."""
        with self._stats_lock:
            return dict(self._stats)

    # ----- cache access that never raises an ordinary error -----

    def _count(self, name: str) -> None:
        with self._stats_lock:
            self._stats[name] += 1

    def _read_cache(self, key: str) -> Optional[Product]:
        try:
            return self._cache.get(key)
        except Exception:  # the cache only saves work, so its failure is a miss
            self._count("cache_errors")
            return None

    def _first_read(self, key: str) -> Optional[Product]:
        cached = self._read_cache(key)
        # Compare with None. A product whose truth value is False is still a hit.
        self._count("misses" if cached is None else "hits")
        return cached

    def _write_cache(self, key: str, product: Product) -> None:
        try:
            self._cache.set(key, product, ttl_seconds=self._ttl_seconds)
        except Exception:  # the product is still a valid answer for this request
            self._count("cache_errors")

    def _drop_from_cache(self, key: str) -> None:
        try:
            self._cache.delete(key)
        except Exception:  # the TTL now bounds how long the old value can live
            self._count("cache_errors")


class _Flight:
    """One load in progress, shared by every caller that asks for the same key."""

    def __init__(self) -> None:
        self.done = threading.Event()
        self.product: Optional[Product] = None
        self.error: Optional[Exception] = None
        self.write_lock = threading.Lock()  # orders the cache write against cancel
        self.cancelled = False              # guarded by write_lock


class ConcurrentProductService(ProductService):
    """Variant 2. Same rules, for many threads that miss on the same product at once."""

    def __init__(self, repository: ProductRepository, cache: Cache,
                 ttl_seconds: int = DEFAULT_TTL_SECONDS, wait_timeout: float = 2.0) -> None:
        super().__init__(repository, cache, ttl_seconds)
        # A longer wait would raise OverflowError later. NaN fails this test too.
        if not 0 < wait_timeout <= threading.TIMEOUT_MAX:
            raise ValueError("wait_timeout must be positive and at most threading.TIMEOUT_MAX")
        self._wait_timeout = wait_timeout
        self._flights: dict[str, _Flight] = {}
        self._flights_lock = threading.Lock()  # never held during cache or repository calls

    def get_product(self, product_id: str) -> Optional[Product]:
        """Return the product with this id, or None when it does not exist."""
        key = cache_key(product_id)
        cached = self._first_read(key)
        if cached is not None:
            return cached
        with self._flights_lock:
            flight = self._flights.get(key)
            leading = flight is None
            if flight is None:
                flight = self._flights[key] = _Flight()
        if leading:
            return self._lead(key, product_id, flight)
        if not flight.done.wait(self._wait_timeout):
            raise ProductLoadTimeout(f"no result for {product_id!r} in {self._wait_timeout} s")
        if flight.error is not None:
            raise flight.error
        return flight.product

    def _drop_from_cache(self, key: str) -> None:
        """Forget any stored copy, including one that a running lookup is about to store."""
        # The first cancel stops a load that read the old row from storing it after the delete.
        self._cancel(key)
        super()._drop_from_cache(key)
        # A flight that began between those two steps may have picked up the old cached value.
        # The second cancel keeps callers that arrive after this method from joining it.
        self._cancel(key)

    def _lead(self, key: str, product_id: str, flight: _Flight) -> Optional[Product]:
        try:
            # Another flight may have finished between our miss and our registration.
            product = self._read_cache(key)
            if product is None:
                product = self._repository.get(product_id)
                if product is not None:
                    with flight.write_lock:
                        if not flight.cancelled:
                            self._write_cache(key, product)
            flight.product = product
            return product
        except BaseException as exc:
            flight.error = exc if isinstance(exc, Exception) else RuntimeError("the load was interrupted")
            raise
        finally:
            with self._flights_lock:
                if self._flights.get(key) is flight:  # a newer flight may own the key now
                    del self._flights[key]
            flight.done.set()

    def _cancel(self, key: str) -> None:
        with self._flights_lock:
            flight = self._flights.get(key)
        if flight is not None:
            with flight.write_lock:  # waits for a cache write that has already begun
                flight.cancelled = True
            # Unregister only now, so that a second update also finds this flight and waits.
            with self._flights_lock:
                if self._flights.get(key) is flight:
                    del self._flights[key]
