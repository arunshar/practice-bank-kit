"""s081: Maximum XOR product."""
from __future__ import annotations

MOD = 1_000_000_007  # Every returned product is reduced by this number.


def _check(name: str, value: int) -> None:
    """Raise ValueError unless value is a non-negative int (bool is refused)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def max_xor_product(a: int, b: int, n: int) -> int:
    """Return the largest (a ^ x) * (b ^ x) over 0 <= x < 2**n, modulo MOD.

    The true product is what is made largest. The modulus applies to that maximum.
    Raise ValueError when an argument is negative or is not an integer.
    """
    x = smallest_best_x(a, b, n)
    return (a ^ x) % MOD * ((b ^ x) % MOD) % MOD


def smallest_best_x(a: int, b: int, n: int) -> int:
    """Return the smallest x with 0 <= x < 2**n that makes (a ^ x) * (b ^ x) largest.

    Raise ValueError when an argument is negative or is not an integer.
    """
    _check("a", a)
    _check("b", b)
    _check("n", n)
    left, right = a >> n, b >> n  # Prefixes of a ^ x and b ^ x decided so far.
    x = 0
    for bit in range(n - 1, -1, -1):
        a_bit, b_bit = (a >> bit) & 1, (b >> bit) & 1
        if a_bit == b_bit:
            flip = 1 - a_bit  # Both results can have a 1 here.
        elif left == right:
            flip = 0  # Either side may take the 1, so keep x small.
        elif left < right:
            flip = 1 - a_bit  # The smaller side, left, takes the 1.
        else:
            flip = 1 - b_bit  # The smaller side, right, takes the 1.
        left = (left << 1) | (a_bit ^ flip)
        right = (right << 1) | (b_bit ^ flip)
        x = (x << 1) | flip
    return x


def _best_pair(a: int, b: int, n: int) -> tuple[int, int]:
    """Return the two factors of the largest product, using whole-word operations."""
    mask = (1 << n) - 1
    differ = (a ^ b) & mask
    common = mask ^ differ  # Positions where both results get a 1.
    left, right = (a & ~mask) | common, (b & ~mask) | common
    if left == right:
        # One side takes the top differing bit. The other takes all the rest.
        top = (1 << differ.bit_length()) >> 1
        return left | top, right | (differ ^ top)
    if left < right:
        return left | differ, right
    return left, right | differ


def max_xor_product_no_loop(a: int, b: int, n: int) -> int:
    """Return the same value as max_xor_product, with no loop or recursion over bits.

    Raise ValueError when an argument is negative or is not an integer.
    """
    _check("a", a)
    _check("b", b)
    _check("n", n)
    left, right = _best_pair(a, b, n)
    return left % MOD * (right % MOD) % MOD


def max_xor_product_up_to(a: int, b: int, limit: int) -> int:
    """Return the largest (a ^ x) * (b ^ x) over 0 <= x <= limit, modulo MOD.

    The bound limit is included, and it can be any non-negative integer.
    Raise ValueError when an argument is negative or is not an integer.
    """
    _check("a", a)
    _check("b", b)
    _check("limit", limit)
    end = limit + 1  # Work with the half-open range [0, end).
    best = 0
    for bit in range(end.bit_length()):
        if (end >> bit) & 1:
            # x copies end above this bit, has 0 here, and is free below it.
            prefix = (end >> (bit + 1)) << (bit + 1)
            left, right = _best_pair(a ^ prefix, b ^ prefix, bit)
            best = max(best, left * right)  # Compare true products.
    return best % MOD


def solve_line(line: str) -> str:
    """Return the text to print for one input line of the form "a b n".

    Raise ValueError unless the line holds exactly three runs of ASCII digits.
    """
    parts = line.split()
    if len(parts) != 3 or any(c not in "0123456789" for part in parts for c in part):
        raise ValueError("expected three non-negative integers: a b n")
    a, b, n = (int(part) for part in parts)
    return str(max_xor_product(a, b, n))
