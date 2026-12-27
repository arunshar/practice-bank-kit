"""s026: count subarrays whose product has an odd number of divisors."""

from __future__ import annotations

import random
from typing import Sequence

MAX_VALUE = 200
MAX_LARGE_VALUE = 1_000_000


def _validate(arr: Sequence[int], largest: int) -> None:
    """Raise ValueError unless every item is an integer from 1 to `largest`."""
    for value in arr:
        # bool is a subclass of int, so it needs its own test.
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("every value must be an integer")
        if not 1 <= value <= largest:
            raise ValueError(f"every value must be from 1 to {largest}")


def _prime_exponents(value: int) -> dict[int, int]:
    """Factor a small positive integer by trial division: {prime: exponent}."""
    exponents: dict[int, int] = {}
    divisor = 2
    while divisor * divisor <= value:
        while value % divisor == 0:
            exponents[divisor] = exponents.get(divisor, 0) + 1
            value //= divisor
        divisor += 1
    if value > 1:  # what is left is one prime
        exponents[value] = exponents.get(value, 0) + 1
    return exponents


def _parity_masks(arr: Sequence[int]) -> dict[int, int]:
    """Map each distinct value to a mask with one bit per odd-exponent prime."""
    bit_of_prime: dict[int, int] = {}  # a prime gets the next free bit when seen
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
    seen = {0: 1}  # the empty prefix has product 1, so its mask is 0
    prefix = 0
    total = 0
    for value in arr:
        prefix ^= masks[value]  # adding exponents adds parities modulo 2
        matches = seen.get(prefix, 0)
        total += matches  # each earlier equal prefix starts one special subarray
        seen[prefix] = matches + 1
    return total


def longest_special_subarray(arr: Sequence[int]) -> int:
    """Return the length of the longest special subarray, or 0 if there is none.

    Raise ValueError if a value is not an integer from 1 to MAX_VALUE.
    """
    _validate(arr, MAX_VALUE)
    masks = _parity_masks(arr)
    first_seen = {0: 0}  # mask -> length of the shortest prefix that has it
    prefix = 0
    best = 0
    for length, value in enumerate(arr, start=1):
        prefix ^= masks[value]
        # setdefault stores only the first position and returns it afterwards.
        best = max(best, length - first_seen.setdefault(prefix, length))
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
    # The state is a number in base `power`. Digit i is the exponent of prime i,
    # modulo `power`, in the product of the prefix.
    weight_of_prime: dict[int, int] = {}
    steps: dict[int, list[tuple[int, int]]] = {}  # value -> [(weight, exponent)]
    for value in set(arr):
        steps[value] = [
            (weight_of_prime.setdefault(prime, power ** len(weight_of_prime)), exponent)
            for prime, exponent in _prime_exponents(value).items()
        ]
    seen = {0: 1}
    state = 0
    total = 0
    for value in arr:
        for weight, exponent in steps[value]:
            old_digit = state // weight % power
            new_digit = (old_digit + exponent) % power
            state += (new_digit - old_digit) * weight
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
    # some_prime[v] ends as the largest prime factor of v, for every v >= 2.
    some_prime = [0] * (limit + 1)
    for candidate in range(2, limit + 1):
        if some_prime[candidate] == 0:  # no smaller prime divides it
            some_prime[candidate::candidate] = [candidate] * (limit // candidate)

    # There can be too many primes for a short mask, so each prime gets a random
    # 128-bit token. XOR of tokens stands for the set of odd-exponent primes.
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
            token ^= token_of_prime[prime]  # an even number of XORs cancels out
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
