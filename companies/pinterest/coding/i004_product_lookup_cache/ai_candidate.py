"""Read-through product cache.

InMemoryCache is a thread-safe TTL cache, ProductService adds caching and invalidation
on top of a repository, and ConcurrentProductService also shares one repository load
between callers that miss on the same product at the same time.
"""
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


def _validate_ttl(ttl_seconds: int) -> None:
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise ValueError("ttl_seconds must be a positive integer")


def cache_key(product_id: str) -> str:
    """Return the cache key for a product id."""
    if not isinstance(product_id, str) or not product_id:
        raise ValueError("product_id must be a non-empty string")
    return f"product:{product_id}"


@dataclass(frozen=True)
class _Entry:
    value: Product
    expires_at: float


class InMemoryCache:
    """Thread-safe in-process cache with a TTL per entry."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._entries: dict[str, _Entry] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Product]:
        """Return the cached value, or None when it is absent or expired."""
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            if self._clock() > entry.expires_at:
                del self._entries[key]
                return None
            return entry.value

    def set(self, key: str, value: Product, ttl_seconds: int) -> None:
        """Store a value for ttl_seconds."""
        _validate_ttl(ttl_seconds)
        with self._lock:
            self._entries[key] = _Entry(value, self._clock() + ttl_seconds)

    def delete(self, key: str) -> None:
        """Remove a key if it is present."""
        with self._lock:
            self._entries.pop(key, None)


class ProductService:
    """Product lookups backed by a cache, with invalidation on every write."""

    def __init__(self, repository: ProductRepository, cache: Cache,
                 ttl_seconds: int = DEFAULT_TTL_SECONDS) -> None:
        _validate_ttl(ttl_seconds)
        self._repository = repository
        self._cache = cache
        self._ttl_seconds = ttl_seconds
        self._stats = {"hits": 0, "misses": 0, "cache_errors": 0}
        self._stats_lock = threading.Lock()

    def get_product(self, product_id: str) -> Optional[Product]:
        """Return the product, or None when it does not exist."""
        key = cache_key(product_id)
        cached = self._lookup(key)
        if cached is not None:
            return cached
        product = self._repository.get(product_id)
        if product is not None:
            self._cache_set(key, product)
        return product

    def update_product(self, product: Product) -> None:
        """Save the product and invalidate its cached copy."""
        cache_key(product.product_id)
        try:
            self._repository.save(product)
        finally:
            self.invalidate_product(product.product_id)

    def delete_product(self, product_id: str) -> None:
        """Delete the product and invalidate its cached copy."""
        cache_key(product_id)
        self._repository.delete(product_id)
        self.invalidate_product(product_id)

    def invalidate_product(self, product_id: str) -> None:
        """Remove any cached copy of the product."""
        self._evict(cache_key(product_id))

    def stats(self) -> dict[str, int]:
        """Return a snapshot of the hit, miss and cache error counts."""
        with self._stats_lock:
            return dict(self._stats)

    def _increment(self, name: str) -> None:
        with self._stats_lock:
            self._stats[name] += 1

    def _lookup(self, key: str) -> Optional[Product]:
        cached = self._cache_get(key)
        self._increment("misses" if cached is None else "hits")
        return cached

    def _cache_get(self, key: str) -> Optional[Product]:
        try:
            return self._cache.get(key)
        except Exception:
            self._increment("cache_errors")
            return None

    def _cache_set(self, key: str, product: Product) -> None:
        try:
            self._cache.set(key, product, ttl_seconds=self._ttl_seconds)
        except Exception:
            self._increment("cache_errors")

    def _evict(self, key: str) -> None:
        try:
            self._cache.delete(key)
        except Exception:
            self._increment("cache_errors")


class _InFlightLoad:
    """A repository load that is shared by every caller waiting on the same key."""

    def __init__(self) -> None:
        self.done = threading.Event()
        self.product: Optional[Product] = None
        self.error: Optional[Exception] = None
        self.store_lock = threading.Lock()
        self.cancelled = False


class ConcurrentProductService(ProductService):
    """ProductService that collapses concurrent misses on one product into one load."""

    def __init__(self, repository: ProductRepository, cache: Cache,
                 ttl_seconds: int = DEFAULT_TTL_SECONDS, wait_timeout: float = 2.0) -> None:
        super().__init__(repository, cache, ttl_seconds)
        if not 0 < wait_timeout <= threading.TIMEOUT_MAX:
            raise ValueError("wait_timeout must be positive and at most threading.TIMEOUT_MAX")
        self._wait_timeout = wait_timeout
        self._loads: dict[str, _InFlightLoad] = {}
        self._loads_lock = threading.Lock()

    def get_product(self, product_id: str) -> Optional[Product]:
        """Return the product, or None when it does not exist."""
        key = cache_key(product_id)
        cached = self._lookup(key)
        if cached is not None:
            return cached

        with self._loads_lock:
            load = self._loads.get(key)
            is_leader = load is None
            if load is None:
                load = self._loads[key] = _InFlightLoad()

        if is_leader:
            return self._run_load(key, product_id, load)
        if not load.done.wait(self._wait_timeout):
            raise ProductLoadTimeout(f"timed out after {self._wait_timeout} s waiting for {product_id!r}")
        if load.error is not None:
            raise load.error
        return load.product

    def _run_load(self, key: str, product_id: str, load: _InFlightLoad) -> Optional[Product]:
        """Load the product, publish the result to the waiters and cache it."""
        try:
            product = self._cache_get(key)
            if product is None:
                product = self._repository.get(product_id)
                if product is not None:
                    with load.store_lock:
                        if not load.cancelled:
                            self._cache_set(key, product)
            load.product = product
            return product
        except BaseException as exc:
            load.error = exc if isinstance(exc, Exception) else RuntimeError("the load was interrupted")
            raise
        finally:
            with self._loads_lock:
                self._loads.pop(key, None)
            load.done.set()

    def _evict(self, key: str) -> None:
        """Remove the cached copy and detach any load that may hold an older row."""
        self._cancel_load(key)
        super()._evict(key)
        self._cancel_load(key)

    def _cancel_load(self, key: str) -> None:
        with self._loads_lock:
            load = self._loads.get(key)
        if load is not None:
            with load.store_lock:
                load.cancelled = True
            with self._loads_lock:
                if self._loads.get(key) is load:
                    del self._loads[key]
