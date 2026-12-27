"""Lists every plate by filtering all strings over both alphabets and sorting them by group and count order."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Each config is (digit alphabet, letter alphabet, largest plate length the oracle lists).
# The two alphabets never share a character, so every plate splits in only one way.
CONFIGS = [
    (DIGITS, LETTERS, 3),
    ("01", "AB", 6),
    ("012", "XYZ", 5),
    ("7", "Q", 6),
    (DIGITS, "ABCDEFGHJKLMNPRSTUVWXYZ", 2),  # no I, O or Q
    ("0123", "ZMA", 4),  # letters listed out of sorted order on purpose
]

# The worked examples in question.md for L = 5 with the default alphabets.
TABLE_L5 = [
    (0, "00000"), (1, "00001"), (99999, "99999"), (100000, "0000A"), (100001, "0001A"),
    (109999, "9999A"), (110000, "0000B"), (359999, "9999Z"), (360000, "000AA"),
    (19244735, "ZZZZZ"),
]
TOTAL_L5 = 19244736

_PLATES: dict = {}
_ANY_LENGTH: dict = {}


def oracle_plates(length, digits_fast=True, digits=DIGITS, letters=LETTERS):
    """Return (plates in order, plate to index map) by brute-force listing."""
    key = (length, digits_fast, digits, letters)
    if key in _PLATES:
        return _PLATES[key]
    dpos = {c: i for i, c in enumerate(digits)}
    lpos = {c: i for i, c in enumerate(letters)}
    found = []
    for chars in itertools.product(digits + letters, repeat=length):
        for cut in range(length + 1):
            head, tail = chars[:cut], chars[cut:]
            if all(c in dpos for c in head) and all(c in lpos for c in tail):
                d_rank = tuple(dpos[c] for c in head)
                l_rank = tuple(lpos[c] for c in tail)
                if digits_fast:
                    sort_key = (len(tail), l_rank, d_rank)
                else:
                    sort_key = (len(tail), d_rank, l_rank)
                found.append((sort_key, "".join(chars)))
                break
    found.sort()
    plates = [p for _, p in found]
    result = (plates, {p: i for i, p in enumerate(plates)})
    _PLATES[key] = result
    return result


def letter_count(plate, letters):
    return sum(1 for c in plate if c in letters)


def oracle_plate_at(n, length, digits_fast=True, digits=DIGITS, letters=LETTERS):
    plates, _ = oracle_plates(length, digits_fast, digits, letters)
    if not 0 <= n < len(plates):
        raise IndexError(n)
    return plates[n]


def oracle_index_of(plate, digits_fast=True, digits=DIGITS, letters=LETTERS):
    _, where = oracle_plates(len(plate), digits_fast, digits, letters)
    if plate not in where:
        raise ValueError(plate)
    return where[plate]


def oracle_next_plate(plate, digits_fast=True, digits=DIGITS, letters=LETTERS):
    plates, where = oracle_plates(len(plate), digits_fast, digits, letters)
    i = where[plate] + 1
    if i == len(plates):
        raise IndexError(plate)
    return plates[i]


def oracle_group_sizes(length, digits=DIGITS, letters=LETTERS):
    plates, _ = oracle_plates(length, True, digits, letters)
    sizes = [0] * (length + 1)
    for p in plates:
        sizes[letter_count(p, letters)] += 1
    return sizes


def oracle_total(length, digits=DIGITS, letters=LETTERS):
    return len(oracle_plates(length, True, digits, letters)[0])


def oracle_plates_range(start, count, length, digits_fast=True):
    plates, _ = oracle_plates(length, digits_fast)
    return plates[start:start + count]


def oracle_plate_groups(length):
    plates, _ = oracle_plates(length, True)
    out = []
    for j in range(length + 1):
        members = [i for i, p in enumerate(plates) if letter_count(p, LETTERS) == j]
        out.append((j, members[0], len(members)))
    return out


def oracle_any_length(n, max_len, digits_fast=True, digits=DIGITS, letters=LETTERS):
    key = (max_len, digits_fast, digits, letters)
    if key not in _ANY_LENGTH:
        joined = []
        for length in range(1, max_len + 1):
            joined.extend(oracle_plates(length, digits_fast, digits, letters)[0])
        _ANY_LENGTH[key] = joined
    joined = _ANY_LENGTH[key]
    if not 0 <= n < len(joined):
        raise IndexError(n)
    return joined[n]


def pattern_pools(pattern, digits=DIGITS, letters=LETTERS):
    return [digits if c == "D" else letters if c == "L" else c for c in pattern]


def oracle_generate_pattern(pattern, digits=DIGITS, letters=LETTERS):
    return ["".join(t) for t in itertools.product(*pattern_pools(pattern, digits, letters))]


def oracle_count_pattern(pattern, digits=DIGITS, letters=LETTERS):
    return len(oracle_generate_pattern(pattern, digits, letters))


def oracle_pattern_at(pattern, k, digits=DIGITS, letters=LETTERS):
    every = oracle_generate_pattern(pattern, digits, letters)
    if not 0 <= k < len(every):
        raise IndexError(k)
    return every[k]


def oracle_pattern_at_far(pattern, k, digits=DIGITS, letters=LETTERS):
    """k-th pattern plate of a large pattern, found by stepping through the product."""
    return "".join(next(itertools.islice(
        itertools.product(*pattern_pools(pattern, digits, letters)), k, None)))


def outcome(fn, *args, **kwargs):
    try:
        value = fn(*args, **kwargs)
        if not isinstance(value, (str, int, list, tuple)) and hasattr(value, "__iter__"):
            value = list(value)
        return ("ok", value)
    except Exception as exc:  # the oracle and the solution are compared on the error type
        return ("err", exc)


def agree(got, want):
    if want[0] == "err":
        return got[0] == "err" and isinstance(got[1], type(want[1]))
    return got[0] == "ok" and got[1] == want[1]


def show(res):
    return res[1] if res[0] == "ok" else f"{type(res[1]).__name__}"


class LicensePlateDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def check(label, sol_fn, oracle_fn, *args, **kwargs):
            nonlocal checked
            got = outcome(sol_fn, *args, **kwargs)
            want = outcome(oracle_fn, *args, **kwargs)
            if not agree(got, want):
                self.fail(f"{label} seed {SEED} {(args, kwargs)!r}: got {show(got)!r} want {show(want)!r}")
            checked += 1

        def check_value(label, got_fn, want, *args, **kwargs):
            nonlocal checked
            got = outcome(got_fn, *args, **kwargs)
            ok = (isinstance(got[1], want) if isinstance(want, type) else got == ("ok", want))
            if not ok:
                self.fail(f"{label} seed {SEED} {(args, kwargs)!r}: got {show(got)!r} want {want!r}")
            checked += 1

        def alpha(digits, letters):
            if digits == DIGITS and letters == LETTERS:
                return {}
            return {"digits": digits, "letters": letters}

        # Edge samples: the L = 5 table from question.md, which is too long for the oracle to list.
        for n, plate in TABLE_L5:
            check_value("table plate_at", solution.plate_at, plate, n)
            check_value("table index_of", solution.index_of, n, plate)
        check_value("table total", solution.total_plates, TOTAL_L5, 5)
        check_value("table past end", solution.plate_at, IndexError, TOTAL_L5)
        check_value("table negative", solution.plate_at, IndexError, -1)
        check_value("table next last", solution.next_plate, IndexError, "ZZZZZ")
        check_value("table next 99999", solution.next_plate, "0000A", "99999")
        check_value("table next 9999Z", solution.next_plate, "000AA", "9999Z")

        # Edge samples: length 0, every group boundary, and the ends of every config.
        for digits, letters, top in CONFIGS:
            kw = alpha(digits, letters)
            for fast in (True, False):
                for n in (-1, 0, 1):
                    check("plate_at L0", solution.plate_at, oracle_plate_at, n, 0, fast, **kw)
                check("index_of empty", solution.index_of, oracle_index_of, "", fast, **kw)
                check("next_plate empty", solution.next_plate, oracle_next_plate, "", fast, **kw)
                plates, _ = oracle_plates(top, fast, digits, letters)
                total = len(plates)
                bounds = {-2, -1, 0, total - 1, total, total + 1}
                start = 0
                for size in oracle_group_sizes(top, digits, letters):
                    bounds.update({start, start + size - 1})
                    start += size
                for n in sorted(bounds):
                    check("plate_at bound", solution.plate_at, oracle_plate_at, n, top, fast, **kw)
                    if 0 <= n < total:
                        check("index_of bound", solution.index_of, oracle_index_of, plates[n], fast, **kw)
                        check("next_plate bound", solution.next_plate, oracle_next_plate,
                              plates[n], fast, **kw)
            for length in range(top + 1):
                check("group_sizes", solution.group_sizes, oracle_group_sizes, length, **kw)
                check("total_plates", solution.total_plates, oracle_total, length, **kw)

        for fast in (True, False):
            for plate in oracle_plates(1, fast)[0]:
                check("index_of L1", solution.index_of, oracle_index_of, plate, fast)
            for n in range(37):
                check("plate_at L1", solution.plate_at, oracle_plate_at, n, 1, fast)

        for bad in ("A0", "0a", "-", "0A0", "a", "00 ", "A0A", "0-A", "ZZ9"):
            check("index_of bad", solution.index_of, oracle_index_of, bad)
        for bad in ("02", "0C", "A0", "B1A", "0a"):
            check("index_of bad small", solution.index_of, oracle_index_of, bad,
                  True, digits="01", letters="AB")

        for length in range(4):
            total = oracle_total(length)
            check("plate_groups", solution.plate_groups, oracle_plate_groups, length)
            for start, count in ((0, 0), (0, 40), (max(total - 2, 0), 10), (total, 5), (total + 7, 3)):
                for fast in (True, False):
                    check("plates_range", solution.plates_range, oracle_plates_range,
                          start, count, length, fast)

        for digits, letters in ((DIGITS, LETTERS), ("01", "AB"), ("9", "XY")):
            kw = alpha(digits, letters)
            for pattern in ("", "D", "L", "-", "LD", "DL", "L-D", "x", "DD", "LL", "DLD"):
                check("generate_pattern", solution.generate_pattern, oracle_generate_pattern, pattern, **kw)
                check("count_pattern", solution.count_pattern, oracle_count_pattern, pattern, **kw)
                count = oracle_count_pattern(pattern, digits, letters)
                for k in sorted({-1, 0, count - 1, count, count + 1}):
                    check("pattern_at", solution.pattern_at, oracle_pattern_at, pattern, k, **kw)

        for max_len in range(4):
            for fast in (True, False):
                ends = [0]
                for length in range(1, max_len + 1):
                    ends.append(ends[-1] + oracle_total(length))
                probes = {-1, 0}
                for e in ends:
                    probes.update({e - 1, e, e + 1})
                for n in sorted(probes):
                    check("any_length bound", solution.plate_at_any_length, oracle_any_length,
                          n, max_len, fast)

        edges = checked

        # Random small inputs.
        while checked - edges < 500:
            digits, letters, top = rng.choice(CONFIGS)
            kw = alpha(digits, letters)
            length = rng.randint(0, top)
            fast = rng.random() < 0.5
            plates, _ = oracle_plates(length, fast, digits, letters)
            total = len(plates)

            if rng.random() < 0.85:
                n = rng.randrange(total)
            else:
                n = rng.choice([-3, -1, total, total + 1, total + 9])
            check("plate_at", solution.plate_at, oracle_plate_at, n, length, fast, **kw)

            plate = plates[rng.randrange(total)]
            check("index_of", solution.index_of, oracle_index_of, plate, fast, **kw)
            check("next_plate", solution.next_plate, oracle_next_plate, plate, fast, **kw)

            pool = digits + letters + "a-"
            noisy = "".join(rng.choice(pool) for _ in range(length))
            check("index_of noisy", solution.index_of, oracle_index_of, noisy, fast, **kw)

            if rng.random() < 0.3:
                check("group_sizes", solution.group_sizes, oracle_group_sizes, length, **kw)
                check("total_plates", solution.total_plates, oracle_total, length, **kw)

            if not kw:
                start = rng.randint(0, total + 3)
                count = rng.randint(0, 60)
                check("plates_range", solution.plates_range, oracle_plates_range,
                      start, count, length, fast)
                check("plate_groups", solution.plate_groups, oracle_plate_groups, length)

            max_len = rng.randint(0, min(top, 4))
            joined_total = sum(oracle_total(m, digits, letters) for m in range(1, max_len + 1))
            if rng.random() < 0.85 and joined_total:
                n = rng.randrange(joined_total)
            else:
                n = rng.choice([-1, joined_total, joined_total + 2])
            check("any_length", solution.plate_at_any_length, oracle_any_length,
                  n, max_len, fast, **kw)

            short_top = 3 if not kw else 5
            pattern = "".join(rng.choice("DDLL-x0") for _ in range(rng.randint(0, short_top)))
            check("generate_pattern", solution.generate_pattern, oracle_generate_pattern, pattern, **kw)
            check("count_pattern", solution.count_pattern, oracle_count_pattern, pattern, **kw)
            count = oracle_count_pattern(pattern, digits, letters)
            k = rng.randrange(count) if rng.random() < 0.85 else rng.choice([-1, count, count + 4])
            check("pattern_at", solution.pattern_at, oracle_pattern_at, pattern, k, **kw)

            if rng.random() < 0.2:
                long_pattern = "".join(rng.choice("DL-") for _ in range(rng.randint(5, 8)))
                size = 1
                for pool in pattern_pools(long_pattern, digits, letters):
                    size *= len(pool)
                k = rng.randrange(min(3000, size))
                want = oracle_pattern_at_far(long_pattern, k, digits, letters)
                check_value("pattern_at far", solution.pattern_at, want, long_pattern, k, **kw)


if __name__ == "__main__":
    unittest.main()
