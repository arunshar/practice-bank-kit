"""r029: the product with the highest price per weight in a paginated catalog.

`fetch_page(brand, page)` returns {"total_pages": int, "data": [product, ...]},
and a product is {"productNumber": int, "variants": [{"price", "weight"}, ...]}.
This interface is a practice assumption, so tests pass a fake and stay offline.
"""
from __future__ import annotations

import heapq
import re
import time
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from typing import Any, Callable, Iterable, Iterator, Mapping

FetchPage = Callable[[str, int], Mapping[str, Any]]
Number = Callable[[Any, int], Any]

_DECIMAL = re.compile(r"[0-9]+(\.[0-9]+)?")


def _is_int(value: Any, minimum: int) -> bool:
    # bool is a subclass of int, so it has to be rejected by name.
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def _field(record: Any, key: str) -> Any:
    if not isinstance(record, Mapping) or key not in record:
        raise ValueError(f"missing field {key!r} in {record!r}")
    return record[key]


def _list_field(record: Any, key: str) -> list:
    value = _field(record, key)
    if not isinstance(value, list):
        raise ValueError(f"field {key!r} must be a list")
    return value


def _integer(value: Any, minimum: int) -> int:
    if not _is_int(value, minimum):
        raise ValueError(f"expected an integer >= {minimum}, got {value!r}")
    return value


def _decimal(value: Any, minimum: int) -> Fraction:
    # `minimum` is 1 for a weight, which here means "greater than zero".
    if _is_int(value, 0) or (isinstance(value, str) and _DECIMAL.fullmatch(value)):
        exact = Fraction(value)
        if exact > 0 or minimum == 0:
            return exact
    raise ValueError(f"bad decimal value {value!r}")


def _total_pages(first: Any) -> int:
    return _integer(_field(first, "total_pages"), 0)


def _pages(brand: str, fetch_page: FetchPage) -> Iterator[Mapping[str, Any]]:
    """Yield the pages one at a time. Page 1 also tells how many there are."""
    first = fetch_page(brand, 1)
    total = _total_pages(first)
    yield first
    for page in range(2, total + 1):
        yield fetch_page(brand, page)


def _variants(pages: Iterable[Any], number: Number) -> Iterator[tuple[int, Any, Any]]:
    """Yield (product number, price, weight) for every variant, after validation."""
    for page in pages:
        for product in _list_field(page, "data"):
            product_number = _integer(_field(product, "productNumber"), 1)
            for variant in _list_field(product, "variants"):
                price = number(_field(variant, "price"), 0)
                weight = number(_field(variant, "weight"), 1)
                yield product_number, price, weight


def _best(variants: Iterable[tuple[int, Any, Any]]) -> int | None:
    best: tuple[int, Any, Any] | None = None
    for product_number, price, weight in variants:
        if best is None:
            best = (product_number, price, weight)
            continue
        best_number, best_price, best_weight = best
        # Weights are positive, so p/w > P/W exactly when p*W > P*w.
        difference = price * best_weight - best_price * weight
        if difference > 0 or (difference == 0 and product_number < best_number):
            best = (product_number, price, weight)
    return None if best is None else best[0]


def costliest_product(brand: str, fetch_page: FetchPage) -> int | None:
    """Return the number of the brand's costliest product per unit of weight.

    Ties go to the smallest product number. Return None when there is no variant.
    """
    return _best(_variants(_pages(brand, fetch_page), _integer))


def costliest_products(brand: str, fetch_page: FetchPage, k: int) -> list[int]:
    """Return up to k product numbers, costliest first, ties by smaller number."""
    if not _is_int(k, 0):
        raise ValueError("k must be an integer >= 0")
    best: dict[int, Fraction] = {}
    for product_number, price, weight in _variants(_pages(brand, fetch_page), _integer):
        ratio = Fraction(price, weight)
        if product_number not in best or ratio > best[product_number]:
            best[product_number] = ratio
    return heapq.nsmallest(k, best, key=lambda n: (-best[n], n))


def costliest_product_concurrent(
    brand: str, fetch_page: FetchPage, max_workers: int = 8
) -> int | None:
    """Like costliest_product, with up to max_workers calls in flight at once."""
    if not _is_int(max_workers, 1):
        raise ValueError("max_workers must be an integer >= 1")
    first = fetch_page(brand, 1)
    total = _total_pages(first)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        rest = pool.map(lambda page: fetch_page(brand, page), range(2, total + 1))
        pages = [first, *rest]
    return _best(_variants(pages, _integer))


def with_retries(
    fetch_page: FetchPage,
    attempts: int = 3,
    base_delay: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
) -> FetchPage:
    """Return a fetch_page that tries each page up to `attempts` times.

    Only ConnectionError and TimeoutError are retried. The wait starts at
    base_delay seconds and doubles. The last error is raised to the caller.
    """
    if not _is_int(attempts, 1):
        raise ValueError("attempts must be an integer >= 1")
    if not base_delay >= 0:
        raise ValueError("base_delay must be >= 0")

    def fetch(brand: str, page: int) -> Mapping[str, Any]:
        for attempt in range(attempts - 1):
            try:
                return fetch_page(brand, page)
            except (ConnectionError, TimeoutError):
                sleep(base_delay * 2**attempt)
        return fetch_page(brand, page)  # The last try lets its error through.

    return fetch


def costliest_product_decimal(brand: str, fetch_page: FetchPage) -> int | None:
    """Like costliest_product, but values may also be decimal strings."""
    return _best(_variants(_pages(brand, fetch_page), _decimal))
