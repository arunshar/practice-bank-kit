"""s026: count subarrays whose product has an odd number of divisors.

A product has an odd number of divisors exactly when it is a perfect square, so
each prefix is reduced to the exponents of its primes modulo 2 (or modulo
`power`). Two equal prefix states mark one matching subarray, and a hash map
counts them in a single pass.
"""

from __future__ import annotations

import random
from typing import Sequence

MAX_VALUE = 200
MAX_LARGE_VALUE = 1_000_000
DIGIT_BITS = 3
DIGIT_MASK = (1 << DIGIT_BITS) - 1


def _validate(arr: Sequence[int], largest: int) -> None:
    """Raise ValueError unless every item is an integer from 1 to `largest`."""
    for value in arr:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("every value must be an integer")
        if not 1 <= value <= largest:
            raise ValueError(f"every value must be from 1 to {largest}")


def _prime_exponents(value: int) -> dict[int, int]:
    """Factor a small positive integer by trial division: {prime: exponent}."""
    exponents: dict[int, int] = {}
    divisor = 2
    while divisor * divisor < value:
        while value % divisor == 0:
            exponents[divisor] = exponents.get(divisor, 0) + 1
            value //= divisor
        divisor += 1
    if value > 1:
        exponents[value] = exponents.get(value, 0) + 1
    return exponents


def _parity_masks(arr: Sequence[int]) -> dict[int, int]:
    """Map each distinct value to a mask with one bit per odd-exponent prime."""
    bit_of_prime: dict[int, int] = {}
    masks: dict[int, int] = {}
    for value in set(arr):
        mask = 0
        for prime, exponent in _prime_exponents(value).items():
            if exponent % 2 == 1:
                mask |= 1 << bit_of_prime.setdefault(prime, len(bit_of_prime))
        masks[value] = mask
    return masks


def count_special_subarrays(arr: Sequence[int]) -> int:
    """Return how many nonempty subarrays have a product with an odd number of divisors.

    Raise ValueError if a value is not an integer from 1 to MAX_VALUE.
    """
    _validate(arr, MAX_VALUE)
    masks = _parity_masks(arr)
    seen = {0: 1}
    prefix = 0
    total = 0
    for value in arr:
        prefix ^= masks[value]
        matches = seen.get(prefix, 0)
        total += matches
        seen[prefix] = matches + 1
    return total


def longest_special_subarray(arr: Sequence[int]) -> int:
    """Return the length of the longest special subarray, or 0 if there is none.

    Raise ValueError if a value is not an integer from 1 to MAX_VALUE.
    """
    _validate(arr, MAX_VALUE)
    masks = _parity_masks(arr)
    position = {0: 0}
    prefix = 0
    best = 0
    for length, value in enumerate(arr, start=1):
        prefix ^= masks[value]
        if prefix in position:
            best = max(best, length - position[prefix])
        position[prefix] = length
    return best


def count_power_subarrays(arr: Sequence[int], power: int) -> int:
    """Return how many nonempty subarrays have a product equal to x ** power.

    Here x may be any positive integer.
    Raise ValueError if power is not an integer of at least 1, or if a value is
    not an integer from 1 to MAX_VALUE.
    """
    if not isinstance(power, int) or isinstance(power, bool) or power < 1:
        raise ValueError("power must be an integer of at least 1")
    _validate(arr, MAX_VALUE)
    # The state packs one digit per prime: its exponent modulo `power`.
    shift_of_prime: dict[int, int] = {}
    steps: dict[int, list[tuple[int, int]]] = {}
    for value in set(arr):
        steps[value] = [
            (shift_of_prime.setdefault(prime, DIGIT_BITS * len(shift_of_prime)), exponent)
            for prime, exponent in _prime_exponents(value).items()
        ]
    seen = {0: 1}
    state = 0
    total = 0
    for value in arr:
        for shift, exponent in steps[value]:
            old_digit = (state >> shift) & DIGIT_MASK
            new_digit = (old_digit + exponent) % power
            state += (new_digit - old_digit) << shift
        matches = seen.get(state, 0)
        total += matches
        seen[state] = matches + 1
    return total


def count_special_subarrays_large(arr: Sequence[int]) -> int:
    """Return the same count as count_special_subarrays, for larger values.

    Raise ValueError if a value is not an integer from 1 to MAX_LARGE_VALUE.
    """
    _validate(arr, MAX_LARGE_VALUE)
    if not arr:
        return 0
    limit = max(arr)
    some_prime = [0] * (limit + 1)
    for candidate in range(2, limit + 1):
        if some_prime[candidate] == 0:
            some_prime[candidate::candidate] = [candidate] * (limit // candidate)

    # Each prime gets a random 128-bit token, and XOR combines them.
    source = random.SystemRandom()
    token_of_prime: dict[int, int] = {}
    tokens: dict[int, int] = {}
    for value in set(arr):
        token = 0
        rest = value
        while rest > 1:
            prime = some_prime[rest]
            if prime not in token_of_prime:
                token_of_prime[prime] = source.getrandbits(128)
            token ^= token_of_prime[prime]
            rest //= prime
        tokens[value] = token

    seen = {0: 1}
    prefix = 0
    total = 0
    for value in arr:
        prefix ^= tokens[value]
        matches = seen.get(prefix, 0)
        total += matches
        seen[prefix] = matches + 1
    return total
