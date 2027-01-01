"""u134: the square root of a whole number, rounded down."""


def _check_whole(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0")


def integer_square_root(x: int) -> int:
    """Return the largest integer whose square is at most x.

    Raise ValueError when x is negative or not an integer.
    """
    _check_whole(x, "x")
    # Invariant: low * low <= x < high * high.
    low, high = 0, x + 1
    while high - low > 1:
        middle = low + (high - low) // 2  # at least 1, so the division is safe
        # The same test as middle * middle <= x, without the large product.
        if middle <= x // middle:
            low = middle
        else:
            high = middle
    return low


def integer_square_root_second_method(x: int) -> int:
    """Return the same answer as integer_square_root by a different method.

    Raise ValueError when x is negative or not an integer.
    """
    _check_whole(x, "x")
    if x == 0:
        return 0  # the loop below divides by the guess
    guess = x
    while guess > x // guess:  # the same test as guess * guess > x
        guess = (guess + x // guess) // 2
    return guess


def is_perfect_square(x: int) -> bool:
    """Variant 1: Return True when x is the square of an integer.

    Raise ValueError when x is negative or not an integer.
    """
    root = integer_square_root(x)
    return root * root == x


def square_root_digits(x: int, places: int) -> str:
    """Variant 2: Return the square root of x as text with a fixed number of decimals.

    Later digits are cut off. With 0 places there is no decimal point. Raise
    ValueError when x is not an integer from 0 to 2147483647, or when places
    is not an integer from 0 to 1000.
    """
    _check_whole(x, "x")
    _check_whole(places, "places")
    if x > 2147483647:
        raise ValueError("x must be at most 2147483647")
    if places > 1000:
        raise ValueError("places must be at most 1000")
    scaled = x
    for _ in range(places):
        scaled *= 100  # two more digits in x give one more digit in the root
    digits = str(integer_square_root(scaled))
    if places == 0:
        return digits
    digits = digits.zfill(places + 1)  # keep one digit before the point
    return f"{digits[:-places]}.{digits[-places:]}"
