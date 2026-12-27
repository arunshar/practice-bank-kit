"""The brute-force oracle lists every integer with its depth and checks each string against a small grammar parser."""
from __future__ import annotations

import copy
import random
import sys
import unittest
from itertools import product

SEED = 20261211

SPACE = " "
DIGITS = "0123456789"
SWEEP_ALPHABET = "[],-1 "
SWEEP_MAX_LEN = 7
MUTATION_CHARS = "[],- 0123456789+a"
LIST_SOLVERS = ("depth_sum_dfs", "depth_sum_iterative", "depth_sum_bfs")


def int_depths(nested, depth=1):
    """Return every integer in the nested list paired with its depth. The outermost list is depth 1."""
    pairs = []
    for item in nested:
        if isinstance(item, list):
            pairs.extend(int_depths(item, depth + 1))
        else:
            pairs.append((item, depth))
    return pairs


def oracle_depth_sum(nested):
    return sum(value * depth for value, depth in int_depths(nested))


def oracle_inverse(nested):
    """Return the inverse sum. The weight is deepest - depth + 1, where deepest is the deepest level that holds an integer."""
    pairs = int_depths(nested)
    if not pairs:
        return 0
    deepest = max(depth for _, depth in pairs)
    return sum(value * (deepest - depth + 1) for value, depth in pairs)


class _Malformed(Exception):
    pass


def oracle_parse(text):
    """Return the nested list that a well-formed string describes, or None when the string is malformed.

    The grammar is: optional spaces, one list, optional spaces. A list is '[' followed by zero
    or more values separated by commas and then ']'. Spaces may sit around any token. A value
    is a list or a number, and a number is an optional '-' followed directly by digits.
    """
    pos = 0

    def peek():
        return text[pos] if pos < len(text) else ""

    def skip_spaces():
        nonlocal pos
        while peek() == SPACE:
            pos += 1

    def parse_value():
        nonlocal pos
        if peek() == "[":
            return parse_list()
        start = pos
        if peek() == "-":
            pos += 1
        digits_start = pos
        while peek() != "" and peek() in DIGITS:
            pos += 1
        if pos == digits_start:
            raise _Malformed
        return int(text[start:pos])

    def parse_list():
        nonlocal pos
        if peek() != "[":
            raise _Malformed
        pos += 1
        skip_spaces()
        items = []
        if peek() == "]":
            pos += 1
            return items
        while True:
            items.append(parse_value())
            skip_spaces()
            ch = peek()
            pos += 1
            if ch == ",":
                skip_spaces()
            elif ch == "]":
                return items
            else:
                raise _Malformed

    try:
        skip_spaces()
        result = parse_list()
        skip_spaces()
    except _Malformed:
        return None
    return result if pos == len(text) else None


def random_value(rng):
    if rng.random() < 0.05:
        return rng.choice((10**18, -(10**18), 10**30, -(10**30)))
    return rng.randint(-20, 20)


def random_nested(rng, depth=1, max_depth=5):
    out = []
    for _ in range(rng.randint(0, 4)):
        if depth < max_depth and rng.random() < 0.35:
            out.append(random_nested(rng, depth + 1, max_depth))
        else:
            out.append(random_value(rng))
    return out


def serialize(nested, rng):
    """Write the nested list as text with random spaces between tokens and an occasional leading zero."""

    def spaces():
        return SPACE * rng.choice((0, 0, 0, 1, 2))

    def number(value):
        body = str(abs(value))
        if rng.random() < 0.1:
            body = "0" + body
        sign = "-" if value < 0 or (value == 0 and rng.random() < 0.2) else ""
        return sign + body

    def write(items):
        if not items:
            return "[" + spaces() + "]"
        parts = [spaces() + (write(x) if isinstance(x, list) else number(x)) + spaces() for x in items]
        return "[" + ",".join(parts) + "]"

    return spaces() + write(nested) + spaces()


def mutate(text, rng):
    """Apply one or two random character edits, which may or may not keep the string well formed."""
    chars = list(text)
    for _ in range(rng.randint(1, 2)):
        op = rng.randrange(4)
        if op == 0 and chars:
            del chars[rng.randrange(len(chars))]
        elif op == 1:
            chars.insert(rng.randint(0, len(chars)), rng.choice(MUTATION_CHARS))
        elif op == 2 and chars:
            chars[rng.randrange(len(chars))] = rng.choice(MUTATION_CHARS)
        elif op == 3 and len(chars) >= 2:
            i = rng.randrange(len(chars) - 1)
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
    return "".join(chars)


class WeightSumDifferential(unittest.TestCase):
    def _check_list(self, solution, nested):
        """Compare the three list solvers and the inverse variant. Return the number of comparisons."""
        want = oracle_depth_sum(nested)
        for name in LIST_SOLVERS:
            got = getattr(solution, name)(copy.deepcopy(nested))
            if got != want:
                self.fail(f"{name} seed {SEED} {nested!r} got {got!r} want {want!r}")
        want_inv = oracle_inverse(nested)
        got_inv = solution.inverse_depth_sum(copy.deepcopy(nested))
        if got_inv != want_inv:
            self.fail(f"inverse_depth_sum seed {SEED} {nested!r} got {got_inv!r} want {want_inv!r}")
        return len(LIST_SOLVERS) + 1

    def _check_text(self, solution, text):
        """Compare the string functions on one input. Return the number of comparisons."""
        want = oracle_parse(text)
        if want is None:
            try:
                got = solution.depth_sum_from_string(text)
            except ValueError:
                return 1
            self.fail(f"malformed string accepted seed {SEED} {text!r} returned {got!r}")
        try:
            got = solution.depth_sum_from_string(text)
        except ValueError as exc:
            self.fail(f"valid string rejected seed {SEED} {text!r}: {exc}")
        want_sum = oracle_depth_sum(want)
        if got != want_sum:
            self.fail(f"depth_sum_from_string seed {SEED} {text!r} got {got!r} want {want_sum!r}")
        parsed = solution.parse_nested(text)
        if parsed != want:
            self.fail(f"parse_nested seed {SEED} {text!r} got {parsed!r} want {want!r}")
        return 2

    def _check_deep_chain(self, solution, depth):
        """Check the chain [1, [1, [1, ...]]] with `depth` levels. Both weighted sums equal 1 + 2 + ... + depth."""
        nested = [1]
        for _ in range(depth - 1):
            nested = [1, nested]
        text = "[1," * (depth - 1) + "[1" + "]" * depth
        want = depth * (depth + 1) // 2
        label = f"chain of depth {depth}"
        for name in ("depth_sum_iterative", "depth_sum_bfs", "inverse_depth_sum"):
            got = getattr(solution, name)(nested)
            if got != want:
                self.fail(f"{name} seed {SEED} {label} got {got!r} want {want!r}")
        got = solution.depth_sum_from_string(text)
        if got != want:
            self.fail(f"depth_sum_from_string seed {SEED} {label} got {got!r} want {want!r}")
        node = solution.parse_nested(text)
        for level in range(depth):
            expected_len = 2 if level < depth - 1 else 1
            if not isinstance(node, list) or len(node) != expected_len or node[0] != 1:
                self.fail(f"parse_nested seed {SEED} {label} wrong at level {level + 1}")
            if level < depth - 1:
                node = node[1]
        return 5

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        list_samples = [
            [],
            [7],
            [[[7]]],
            [0],
            [-3, [0, -4]],
            [5, [5], [[5]]],
            [3, 8, [2, 14], [2, [91]]],
            [2, [91]],
            [[], [[]]],
            [1, [[[]]]],
            [[[[]]], 5],
            [[-1], [], [[-1, -1]], -1],
            [10**18, [-(10**18)], [[10**30]]],
        ]
        for nested in list_samples:
            checked += self._check_list(solution, nested)

        text_samples = [
            "[3, 8, [2, 14], [2, [91]]]", "[2, [91]]", "[]", "[[],[[]]]", "  [ 1 , [ 2 ] ]  ",
            "[-0,[-7]]", "[ -12 , [ 3 ] ]", "[007, [-007]]", f"[{10**18},[{-(10**18)}]]",
            "", " ", "5", "-5", "[+1]", "[1.5]", "[a]", "[1 2]", "[- 1]", "[--1]", "[-]", "[1-2]",
            "[1,,2]", "[1,]", "[,]", "[,1]", "[[1][2]]", "[[]1]", "[1]2", "[1],", "[1][2]",
            "1,[2]", "[1[2]]", "]", "[", "][", "[]]", "[[]", "[1,-]",
        ]
        for text in text_samples:
            checked += self._check_text(solution, text)

        deep = sys.getrecursionlimit() + 200
        for depth in (1, 2, deep):
            checked += self._check_deep_chain(solution, depth)

        # This sweep feeds every string of up to SWEEP_MAX_LEN characters over a small alphabet, well formed or not.
        for length in range(SWEEP_MAX_LEN + 1):
            for chars in product(SWEEP_ALPHABET, repeat=length):
                checked += self._check_text(solution, "".join(chars))

        random_checked = 0
        while random_checked < 2000:
            nested = random_nested(rng)
            random_checked += self._check_list(solution, nested)
            text = serialize(nested, rng)
            if oracle_parse(text) != nested:
                self.fail(f"generator seed {SEED} {nested!r} wrote {text!r}")
            random_checked += self._check_text(solution, text)
            for _ in range(2):
                random_checked += self._check_text(solution, mutate(text, rng))
        checked += random_checked
        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
