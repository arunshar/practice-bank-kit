"""g068: Target expressions from ordered digits.

Base problem: given digits in a fixed order and a target, list every distinct
expression that uses every digit once, in order, with + and * between neighbors
and any parentheses, and that evaluates to the target.

Distinctness rule: two expressions are the same when they print the same after
removing every redundant pair of parentheses. So "2 + 3 + 4" and "(2 + 3) + 4"
count once. Each expression is printed in that minimal form, with spaces around
each operator, for example "2 * (3 + 4)".

Main tool: an interval DP. For each interval [l, r) of digits we keep a map
from value to the set of (text, kind) pairs that cover exactly that interval.
The kind is "atom", "sum" or "prod" and tells us whether the text needs
parentheses when it becomes an operand of "*".
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from typing import Dict, FrozenSet, List, Sequence, Set, Tuple

ATOM, SUM, PROD = "atom", "sum", "prod"

# One printed expression together with its top-level operator kind.
Expr = Tuple[str, str]
# value -> set of expressions with that value
Bucket = Dict[int, Set[Expr]]


def _atoms(digits: Sequence[int], l: int, r: int, allow_concat: bool) -> List[int]:
    """Return the numbers that the digit run [l, r) can form as one operand."""
    if r - l == 1:
        return [digits[l]]
    if not allow_concat or digits[l] == 0:
        # A multi-digit operand is only legal with concatenation on and no leading zero.
        return []
    return [int("".join(str(d) for d in digits[l:r]))]


def _wrap_for_product(expr: Expr) -> str:
    """Parenthesize an operand of * only when its top operator is +."""
    text, kind = expr
    return f"({text})" if kind == SUM else text


def _expression_table(digits: Tuple[int, ...], allow_concat: bool):
    """Build the memoized interval function for one digit tuple."""

    @lru_cache(maxsize=None)
    def solve(l: int, r: int) -> Dict[int, FrozenSet[Expr]]:
        bucket: Bucket = defaultdict(set)
        for value in _atoms(digits, l, r, allow_concat):
            bucket[value].add((str(value), ATOM))
        for m in range(l + 1, r):
            left, right = solve(l, m), solve(m, r)
            for lv, lexprs in left.items():
                for rv, rexprs in right.items():
                    for le in lexprs:
                        for re_ in rexprs:
                            # + has the lowest precedence and is associative, so no
                            # parentheses are ever needed around its operands.
                            bucket[lv + rv].add((f"{le[0]} + {re_[0]}", SUM))
                            # * binds tighter, so only sum operands need parentheses.
                            bucket[lv * rv].add(
                                (f"{_wrap_for_product(le)} * {_wrap_for_product(re_)}", PROD)
                            )
        return {v: frozenset(s) for v, s in bucket.items()}

    return solve


def target_expressions(
    digits: Sequence[int], target: int, allow_concat: bool = False
) -> List[str]:
    """Base problem and the concatenation variant.

    Returns the sorted list of distinct minimal-parentheses expressions that use
    every digit once, in order, and evaluate to target. With allow_concat=True a
    run of adjacent digits may also form one multi-digit operand (no leading zero).
    """
    digits = tuple(int(d) for d in digits)
    if any(d < 0 or d > 9 for d in digits):
        raise ValueError("each digit must be in 0..9")
    if not digits:
        return []
    solve = _expression_table(digits, allow_concat)
    return sorted(text for text, _ in solve(0, len(digits)).get(target, frozenset()))


def three_digit_expressions(a: int, b: int, c: int, target: int) -> List[str]:
    """First version from the interview: three digits, enumerated directly.

    There are two operator slots and, for mixed operators, two groupings. With
    minimal parentheses that gives exactly six distinct shapes.
    """
    candidates = {
        f"{a} + {b} + {c}": a + b + c,
        f"{a} * {b} * {c}": a * b * c,
        f"{a} + {b} * {c}": a + b * c,
        f"{a} * {b} + {c}": a * b + c,
        f"({a} + {b}) * {c}": (a + b) * c,
        f"{a} * ({b} + {c})": a * (b + c),
    }
    return sorted(text for text, value in candidates.items() if value == target)


def count_target_expressions(digits: Sequence[int], target: int) -> int:
    """Count-only follow-up: count distinct expressions without building strings.

    A minimal-parentheses expression is an ordered tree. A sum node has two or
    more children that are not sums, and a product node has two or more children
    that are not products. Per interval I and per value we count:
      A(I)  atoms (one digit)
      S(I)  sums     = chains of 2+ parts, each part an atom or a product
      P(I)  products = chains of 2+ parts, each part an atom or a sum
    Split each chain at its first part:
      S(l, r) = sum over m of  (A + P)(l, m)  (+)  (A + P + S)(m, r)
      P(l, r) = sum over m of  (A + S)(l, m)  (*)  (A + S + P)(m, r)
    The tail term (A + P + S) for sums reads as "a chain of one or more
    non-sum parts", which is (A + P) for one part plus S for two or more parts.
    Every canonical expression has exactly one first part, so nothing is
    counted twice.
    """
    digits = tuple(int(d) for d in digits)
    n = len(digits)
    if n == 0:
        return 0

    @lru_cache(maxsize=None)
    def table(l: int, r: int) -> Tuple[Dict[int, int], Dict[int, int], Dict[int, int]]:
        """Return (atom, sum, prod) counts by value for the interval [l, r)."""
        atom: Dict[int, int] = {digits[l]: 1} if r - l == 1 else {}
        sums: Dict[int, int] = defaultdict(int)
        prods: Dict[int, int] = defaultdict(int)
        for m in range(l + 1, r):
            la, ls, lp = table(l, m)
            ra, rs, rp = table(m, r)
            head_s = _merge(la, lp)          # first part of a sum: not a sum
            tail_s = _merge(ra, rp, rs)      # one or more non-sum parts
            head_p = _merge(la, ls)          # first part of a product: not a product
            tail_p = _merge(ra, rs, rp)      # one or more non-product parts
            for a, ca in head_s.items():
                for b, cb in tail_s.items():
                    sums[a + b] += ca * cb
            for a, ca in head_p.items():
                for b, cb in tail_p.items():
                    prods[a * b] += ca * cb
        return atom, dict(sums), dict(prods)

    atom, sums, prods = table(0, n)
    return atom.get(target, 0) + sums.get(target, 0) + prods.get(target, 0)


def _merge(*maps: Dict[int, int]) -> Dict[int, int]:
    """Add value-count maps together."""
    out: Dict[int, int] = defaultdict(int)
    for d in maps:
        for k, v in d.items():
            out[k] += v
    return dict(out)


def reachable_values(digits: Sequence[int]) -> Set[int]:
    """Existence variant: the set of values reachable using every digit in order.

    The sets per interval are much smaller than the expression lists, so a yes or
    no question ("can we hit target?") is answered by `target in reachable_values`.
    """
    digits = tuple(int(d) for d in digits)
    n = len(digits)
    if n == 0:
        return set()

    @lru_cache(maxsize=None)
    def vals(l: int, r: int) -> FrozenSet[int]:
        if r - l == 1:
            return frozenset({digits[l]})
        out: Set[int] = set()
        for m in range(l + 1, r):
            for a in vals(l, m):
                for b in vals(m, r):
                    out.add(a + b)
                    out.add(a * b)
        return frozenset(out)

    return set(vals(0, n))


def can_reach(digits: Sequence[int], target: int) -> bool:
    """Yes or no version of the base problem."""
    return target in reachable_values(digits)


def target_expressions_with_skips(digits: Sequence[int], target: int) -> List[str]:
    """Variant: digits may be skipped, but the kept digits stay in order.

    Every nonempty subsequence is solved with the base routine. Output is the
    sorted union of the resulting strings (a string can come from two different
    subsequences when digits repeat, and the set removes that duplicate).
    """
    digits = tuple(int(d) for d in digits)
    found: Set[str] = set()
    for k in range(1, len(digits) + 1):
        for idx in combinations(range(len(digits)), k):
            found.update(target_expressions([digits[i] for i in idx], target))
    return sorted(found)
