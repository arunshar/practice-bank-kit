"""Filter a product list with one category and price rule."""
from __future__ import annotations

import json
from typing import Any, Callable

Product = dict[str, Any]
Rule = dict[str, Any]


def _combiner(operator: str) -> Callable[..., bool]:
    """Map the operator name to the matching built-in."""
    if operator == "AND":
        return all
    if operator == "OR":
        return any
    raise ValueError(f"operator must be 'AND' or 'OR', not {operator!r}")


def _compile(rule: Rule) -> Callable[[Product], bool]:
    """Do the per-rule work once and return a test for one product."""
    combine = _combiner(rule.get("operator"))
    tags = rule.get("categoryTags")
    low = rule.get("minPrice")
    high = rule.get("maxPrice")
    if low is not None and high is not None and low > high:
        raise ValueError("minPrice must not exceed maxPrice")

    checks: list[Callable[[Product], bool]] = []
    # "is not None" matters: an empty list and a bound of 0 are both real tests.
    if tags is not None:
        wanted = {tag.casefold() for tag in tags}
        checks.append(lambda p: any(t.casefold() in wanted for t in p["categoryTags"]))
    if low is not None or high is not None:
        # Both bounds belong to one test, so OR cannot split them.
        checks.append(lambda p: (low is None or p["price"] >= low)
                      and (high is None or p["price"] <= high))

    # all([]) is True and any([]) is False, which is the rule for "no test is on".
    return lambda product: combine(check(product) for check in checks)


def filter_products(products: list[Product], rule: Rule) -> list[str]:
    """Return the ids of the products that pass the rule."""
    passes = _compile(rule)
    return [product["id"] for product in products if passes(product)]


def run_filter(text: str) -> str:
    """Return the JSON text of the matching ids for one JSON request."""
    request = json.loads(text)
    return json.dumps(filter_products(request["products"], request["rule"]))


def filter_by_rules(products: list[Product], rules: list[Rule], joiner: str) -> list[str]:
    """Return the ids of the products that pass the joined rules."""
    combine = _combiner(joiner)
    tests = [_compile(rule) for rule in rules]
    return [p["id"] for p in products if combine(test(p) for test in tests)]


if __name__ == "__main__":
    import sys

    print(run_filter(sys.stdin.read()))
