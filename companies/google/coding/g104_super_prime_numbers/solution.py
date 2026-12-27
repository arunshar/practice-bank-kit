"""Super primes: a prime that stays prime as its last digit is deleted."""


def _require_int(value: int, minimum: int, name: str) -> None:
    """Raise ValueError unless value is a plain integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _is_prime(n: int) -> bool:
    """Trial division by 2, 3 and then the numbers of the form 6k - 1 and 6k + 1."""
    if n < 4:
        return n >= 2
    if n % 2 == 0 or n % 3 == 0:
        return False
    divisor = 5
    while divisor * divisor <= n:
        if n % divisor == 0 or n % (divisor + 2) == 0:
            return False
        divisor += 6
    return True


def list_super_primes(limit: int) -> list[int]:
    """Return every super prime that is at most limit, in ascending order."""
    _require_int(limit, 0, "limit")
    found: list[int] = []
    # All super primes with the current number of digits, in ascending order.
    level = [p for p in (2, 3, 5, 7) if p <= limit]
    while level:
        found.extend(level)
        longer = []
        for parent in level:
            # An appended even digit or 5 gives a multiple of 2 or 5.
            for digit in (1, 3, 7, 9):
                child = parent * 10 + digit
                if child <= limit and _is_prime(child):
                    longer.append(child)
        level = longer
    return found


def count_super_primes(n: int) -> int:
    """Return how many super primes lie between 1 and n, both ends included."""
    _require_int(n, 1, "n")
    return len(list_super_primes(n))


def is_super_prime(n: int) -> bool:
    """Return True if n is a super prime and False otherwise."""
    _require_int(n, 1, "n")
    prefixes = []
    while n:
        prefixes.append(n)
        n //= 10
    # Shortest first. A long input then fails before any very large number is tested.
    return all(_is_prime(prefix) for prefix in reversed(prefixes))


def format_super_primes(limit: int) -> str:
    """Return the super primes up to limit joined by single spaces, or "" if none."""
    return " ".join(str(p) for p in list_super_primes(limit))


def format_check(n: int) -> str:
    """Return "true" if n is a super prime and "false" otherwise."""
    return "true" if is_super_prime(n) else "false"
