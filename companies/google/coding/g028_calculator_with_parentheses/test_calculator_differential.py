"""A parser that tries every split of the token list against the grammar, then walks the one tree it finds."""
from __future__ import annotations

import random
import unittest
from fractions import Fraction

SEED = 20261211

DIGITS = "0123456789"
NAME_START = "abcdefghijklmnopqrstuvwxyz_"
NAMES = ("x", "y", "rate", "n_2")


class Unspecified(Exception):
    """The contract does not say what happens for this input, so the case is not compared."""


# ---------------------------------------------------------------------------
# Oracle: lexer, exhaustive span parser, tree walker and postorder writer.
# ---------------------------------------------------------------------------

def oracle_lex(s, extended=False, exact=False):
    """Split s into ('num', v), ('name', text) and ('op', char) tokens, or raise ValueError.

    The base grammar knows ASCII digits, + - * / ( ) and the space. The extended
    grammar also knows ^ and lowercase names, and exact mode also knows d.d decimals.
    """
    toks = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == " ":
            i += 1
        elif c in DIGITS:
            j = i
            while j < len(s) and s[j] in DIGITS:
                j += 1
            if extended and j < len(s) and s[j] == ".":
                if not exact:
                    raise ValueError("decimal literal outside exact mode")
                k = j + 1
                while k < len(s) and s[k] in DIGITS:
                    k += 1
                if k == j + 1:
                    raise Unspecified("a decimal with no digits after the point")
                toks.append(("num", Fraction(s[i:k])))
                i = k
            else:
                toks.append(("num", int(s[i:j])))
                i = j
        elif extended and c in NAME_START:
            j = i
            while j < len(s) and (s[j] in NAME_START or s[j] in DIGITS):
                j += 1
            toks.append(("name", s[i:j]))
            i = j
        elif c in "+-*/()" or (extended and c == "^"):
            toks.append(("op", c))
            i += 1
        else:
            raise ValueError(f"invalid character {c!r}")
    return toks


def oracle_parse(toks, extended=False):
    """Return the one parse tree of toks, or raise ValueError when no parse exists.

    Grammar: E := E (+|-) T | T,  T := T (*|/) U | U,  U := (+|-) U | P,
    P := A ^ U | A (the ^ rule only when extended),  A := num | name | ( E ).
    Every split point of every span is tried. Two parses would mean the oracle is wrong.
    """
    memo = {}

    def is_op(k, chars):
        return toks[k][0] == "op" and toks[k][1] in chars

    def one(cands):
        if len(cands) > 1:
            raise AssertionError(f"oracle grammar is ambiguous: {cands}")
        return cands[0] if cands else None

    def nt(name, lo, hi):
        key = (name, lo, hi)
        if key not in memo:
            memo[key] = RULES[name](lo, hi) if lo < hi else None
        return memo[key]

    def rule_e(lo, hi):
        cands = []
        t = nt("T", lo, hi)
        if t is not None:
            cands.append(t)
        for k in range(lo + 1, hi - 1):
            if is_op(k, "+-"):
                left = nt("E", lo, k)
                right = nt("T", k + 1, hi) if left is not None else None
                if right is not None:
                    cands.append(("bin", toks[k][1], left, right))
        return one(cands)

    def rule_t(lo, hi):
        cands = []
        u = nt("U", lo, hi)
        if u is not None:
            cands.append(u)
        for k in range(lo + 1, hi - 1):
            if is_op(k, "*/"):
                left = nt("T", lo, k)
                right = nt("U", k + 1, hi) if left is not None else None
                if right is not None:
                    cands.append(("bin", toks[k][1], left, right))
        return one(cands)

    def rule_u(lo, hi):
        cands = []
        if hi - lo >= 2 and is_op(lo, "+-"):
            inner = nt("U", lo + 1, hi)
            if inner is not None:
                cands.append(("neg" if toks[lo][1] == "-" else "pos", inner))
        p = nt("P", lo, hi)
        if p is not None:
            cands.append(p)
        return one(cands)

    def rule_p(lo, hi):
        cands = []
        a = nt("A", lo, hi)
        if a is not None:
            cands.append(a)
        if extended:
            for k in range(lo + 1, hi - 1):
                if is_op(k, "^"):
                    base = nt("A", lo, k)
                    power = nt("U", k + 1, hi) if base is not None else None
                    if power is not None:
                        cands.append(("bin", "^", base, power))
        return one(cands)

    def rule_a(lo, hi):
        if hi - lo == 1 and toks[lo][0] in ("num", "name"):
            return toks[lo]
        if hi - lo >= 3 and is_op(lo, "(") and is_op(hi - 1, ")"):
            return nt("E", lo + 1, hi - 1)
        return None

    RULES = {"E": rule_e, "T": rule_t, "U": rule_u, "P": rule_p, "A": rule_a}
    tree = nt("E", 0, len(toks))
    if tree is None:
        raise ValueError("no parse")
    return tree


def oracle_value(tree, exact=False, variables=None):
    """Walk the tree left operand first. Integer mode truncates toward zero."""
    kind = tree[0]
    if kind == "num":
        return Fraction(tree[1]) if exact else tree[1]
    if kind == "name":
        value = (variables or {})[tree[1]]  # an unknown name raises KeyError
        return Fraction(value) if exact else value
    if kind == "neg":
        return -oracle_value(tree[1], exact, variables)
    if kind == "pos":
        return oracle_value(tree[1], exact, variables)
    _, op, left, right = tree
    a = oracle_value(left, exact, variables)
    b = oracle_value(right, exact, variables)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        if exact:
            return a / b  # Fraction raises ZeroDivisionError for a zero divisor
        return int(Fraction(a, b))  # int() of a Fraction truncates toward zero
    if exact:
        if b.denominator != 1:
            raise Unspecified("a non-integer exponent")
        return a ** int(b)  # zero to a negative power raises ZeroDivisionError
    if b < 0:
        raise ValueError("a negative exponent needs exact mode")
    return a ** b


def oracle_rpn(tree, out=None):
    """Postorder of the tree. Unary minus is written ('op', 'neg') and unary plus is dropped."""
    out = [] if out is None else out
    kind = tree[0]
    if kind in ("num", "name"):
        out.append(tree)
    elif kind == "neg":
        oracle_rpn(tree[1], out)
        out.append(("op", "neg"))
    elif kind == "pos":
        oracle_rpn(tree[1], out)
    else:
        oracle_rpn(tree[2], out)
        oracle_rpn(tree[3], out)
        out.append(("op", tree[1]))
    return out


def names_in(s):
    try:
        return {t[1] for t in oracle_lex(s, extended=True, exact=True) if t[0] == "name"}
    except (ValueError, Unspecified):
        return set()


# ---------------------------------------------------------------------------
# Random inputs: valid expressions from the grammar, then token-level mutations.
# ---------------------------------------------------------------------------

def gen_expr(rng, opts, depth=0):
    toks = []
    for i in range(rng.randint(1, 3)):
        if i:
            toks.append(rng.choice("+-"))
        for j in range(rng.randint(1, 2)):
            if j:
                toks.append(rng.choice("*/") if opts["div"] else "*")
            while rng.random() < 0.2:
                toks.append(rng.choice("+-"))
            r = rng.random()
            if depth < 2 and r < 0.25:
                toks += ["("] + gen_expr(rng, opts, depth + 1) + [")"]
            elif opts["names"] and r < 0.4:
                toks.append(rng.choice(NAMES))
            elif opts["decimals"] and r < 0.5:
                toks.append(f"{rng.randint(0, 9)}.{rng.randint(0, 9)}")
            else:
                toks.append(str(rng.choice((0, 1, 2, 3, 5, 7, 12, 30, rng.randint(0, 99)))))
            if opts["pow"] and rng.random() < 0.25:
                toks.append("^")
                if rng.random() < 0.3:
                    toks.append("-" if opts["negexp"] else "+")
                toks.append(str(rng.randint(0, 3)))
                if rng.random() < 0.2:
                    toks += ["^", str(rng.randint(0, 2))]
    return toks


def join(rng, toks):
    word = DIGITS + NAME_START
    out = [rng.choice(("", "", " "))]
    prev = ""
    for t in toks:
        gap = rng.choice(("", "", "", " ", "  "))
        if prev and prev[-1] in word and t[0] in word:
            gap = gap or " "  # keep 1 and 2, or x and 7, as separate tokens
        if prev and prev[0] in NAME_START and not t.isascii():
            gap = gap or " "  # the contract does not say which letters a name may hold
        out += [gap, t]
        prev = t
    out.append(rng.choice(("", "", " ")))
    return "".join(out)


def mutate(rng, toks, pool):
    toks = list(toks)
    for _ in range(rng.randint(1, 2)):
        r = rng.random()
        if r < 0.35 and toks:
            del toks[rng.randrange(len(toks))]
        elif r < 0.7 or len(toks) < 2:
            toks.insert(rng.randint(0, len(toks)), rng.choice(pool))
        else:
            i, j = rng.sample(range(len(toks)), 2)
            toks[i], toks[j] = toks[j], toks[i]
    return toks


BASE = {"div": True, "pow": False, "names": False, "decimals": False, "negexp": False}
INT_EXT = {"div": True, "pow": True, "names": True, "decimals": False, "negexp": False}
INT_NEGEXP = {"div": False, "pow": True, "names": True, "decimals": False, "negexp": True}
EXACT = {"div": True, "pow": True, "names": True, "decimals": True, "negexp": True}
SAFE = {"div": False, "pow": False, "names": False, "decimals": False, "negexp": False}
SAFE_NAMES = {"div": False, "pow": False, "names": True, "decimals": False, "negexp": False}
# Mutations never add / or ^ to anything that gets evaluated, so no zero divisor or
# huge power can mix with a syntax error.
SAFE_POOL = ("1", "2", "7", "12", "+", "-", "*", "(", ")")
PARSE_POOL = SAFE_POOL + ("0", "/", "^", "x", "rate")
BAD_BASE = ("a", "^", ".", "\t", "#", "٣", "²", "１")
BAD_EXT = ("#", "$", ".", "٣", "²", "１")

CALC_SAMPLES = [
    "1 + 1", " 2-1 + 2 ", "(1+(4+5+2)-3)+(6+8)", "2*(5+5*2)/3+(6/2+8)",
    "(2+6*3+5-(3*14/7+2)*5)+3", "6-4/2", "-(2+3)", "2*-3", "7/-2", "0",
    "7", "(7)", "((((7))))", "-7", "+7", "--3", "-+-3", "- 3", "1 - -1", "-2*-3", "-(2)*3",
    "7/2", "-7/2", "-7/-2", "1-7/2", "14/3*2", "10-3-2", "100/10/5", "10-(3-2)", "-(7)/2",
    "(0-7)/(0-2)*-1", "0/5", "0*-1", "-0", "1/0", "5/(3-3)", "0/0", "1/(2-2)*0",
    "999999999999 * 999999999999 * 999999999999", "2147483647+1", "3+2*2", " 3+5 / 2 ",
    "(" * 25 + "1+2" + ")" * 25, "-(" * 12 + "2" + ")" * 12, "(" * 8 + "1" + "*3)" * 8,
    "", "   ", "+", "-", "(", ")", "()", "1+", "*2", "(1+2", "1+2)", "1 2", "(1)(2)", "2(3)",
    "(1)2", "1+*2", "a+1", "1)+(2", ")(", "((1)", "(1))", "1\t+1", "2^3", "1.5", "٣",
    "²", "1+１", "(-)", "-()", "1*/2", "1-", "(1+)", "1 + (2 3)",
]

EXT_SAMPLES = [  # (expression, variables, exact)
    ("2^3^2", None, False), ("(2^3)^2", None, False), ("-2^2", None, False),
    ("(-2)^2", None, False), ("2*3^2", None, False), ("2^-1", None, False), ("2^-1", None, True),
    ("0^0", None, False), ("0^0", None, True), ("0^-1", None, False), ("0^-1", None, True),
    ("2^-3^2", None, True), ("2^+3", None, False), ("-2^-2", None, True),
    ("2*-3^2+-2^-1", None, True), ("2^3*-4^2", None, False), ("x*(y+1)", {"x": 3, "y": 4}, False),
    ("rate_2 - x", {"rate_2": 10, "x": 4}, False), ("x+1", None, False), ("x+1", {"y": 1}, False),
    ("7/2", None, True), ("1/3+1/6", None, True), ("1.5*4", None, True), ("0.1+0.2", None, True),
    ("1/3", None, True), ("-7/2", None, True), ("1/0", None, True), ("1.5", None, False),
    ("1.2.3", None, True), ("", None, False), ("1+", None, False), ("(1", None, False),
    ("1)", None, False), ("1 2", None, False), ("2^", None, False), ("^2", None, False),
    ("2^^3", None, False), ("x y", {"x": 1, "y": 2}, False), ("2x", {"x": 1}, False),
    ("(x)(y)", {"x": 1, "y": 2}, False), ("2(3)", None, False), ("()", None, False),
    ("x^", {"x": 1}, False), ("-x^2", {"x": 3}, False), ("x^-2^2", {"x": 3}, True),
    ("x/y", {"x": Fraction(1, 2), "y": Fraction(3)}, True), ("(1)2", None, False),
]


def type_ok(value, kind):
    if kind == "int":
        return type(value) is int
    if kind == "exact":
        return isinstance(value, (int, Fraction)) and not isinstance(value, bool)
    return True


class CalculatorDifferential(unittest.TestCase):
    def same(self, label, s, got_thunk, want_thunk, kind):
        """Compare one call with the oracle. Return 1 when compared and 0 when skipped."""
        try:
            want = ("ok", want_thunk())
        except Unspecified:
            return 0
        except (ValueError, ZeroDivisionError, KeyError) as exc:
            want = ("raise", type(exc))
        try:
            got = ("ok", got_thunk())
        except (ValueError, ZeroDivisionError, KeyError) as exc:
            got = ("raise", type(exc))
        if want[0] == "raise":
            if got[0] != "raise" or not issubclass(got[1], want[1]):
                self.fail(f"{label} seed {SEED} {s!r}: want {want[1].__name__}, got {got!r}")
        elif got[0] != "ok" or got[1] != want[1] or not type_ok(got[1], kind):
            self.fail(f"{label} seed {SEED} {s!r}: want {want[1]!r}, got {got!r}")
        return 1

    def test_five_hundred_cases(self):
        import solution

        def lex_of(s, exact):
            toks = solution.tokenize(s, exact=exact)
            if toks and toks[-1][0] == "end":  # the solution ends its list with an end marker
                toks = toks[:-1]
            for kind, value in toks:
                if kind == "num" and not type_ok(value, "exact"):
                    raise AssertionError(f"tokenize gave a {type(value).__name__} number for {s!r}")
            return toks

        def check_calc(s):
            return self.same("calculate", s, lambda: solution.calculate(s),
                             lambda: oracle_value(oracle_parse(oracle_lex(s))), "int")

        def check_tokens(s, exact):
            return self.same(f"tokenize exact={exact}", s, lambda: lex_of(s, exact),
                             lambda: oracle_lex(s, extended=True, exact=exact), "list")

        def check_ext(s, variables, exact):
            variables = dict(variables or {})
            kind = "exact" if exact else "int"
            n = self.same(f"evaluate exact={exact}", s,
                          lambda: solution.evaluate(s, dict(variables), exact=exact),
                          lambda: oracle_value(oracle_parse(oracle_lex(s, True, exact), True),
                                               exact, variables), kind)
            n += check_tokens(s, exact)
            if "." in s or "\t" in s:
                return n  # to_rpn and compile_expression take no decimal literals
            n += self.same("to_rpn", s, lambda: solution.to_rpn(s),
                           lambda: oracle_rpn(oracle_parse(oracle_lex(s, True), True)), "list")
            used = names_in(s)
            if used <= set(variables):
                args = {name: variables[name] for name in used}
                n += self.same(f"compile_expression exact={exact}", s,
                               lambda: solution.compile_expression(s, exact=exact)(**args),
                               lambda: oracle_value(oracle_parse(oracle_lex(s, True), True),
                                                    exact, args), kind)
            return n

        def int_vars(rng):
            return {name: rng.randint(-6, 6) for name in NAMES}

        def exact_vars(rng):
            return {name: Fraction(rng.randint(-6, 6), rng.randint(1, 3)) for name in NAMES}

        def fresh(rng, opts):
            while True:
                toks = gen_expr(rng, opts)
                if len(toks) <= 40:
                    return toks

        rng = random.Random(SEED)
        checked = 0
        for s in CALC_SAMPLES:
            checked += check_calc(s)
            if "\t" not in s:
                checked += check_ext(s, None, False)
        for s, variables, exact in EXT_SAMPLES:
            checked += check_ext(s, variables, exact)

        # compile once, run twice: each run must use its own variable values
        for _ in range(20):
            s = join(rng, fresh(rng, INT_EXT))
            try:
                oracle_parse(oracle_lex(s, True), True)
            except ValueError:
                continue
            used = names_in(s)
            try:
                f = solution.compile_expression(s, exact=False)
            except (ValueError, ZeroDivisionError, KeyError) as exc:
                self.fail(f"compile reuse seed {SEED} {s!r}: valid input raised {exc!r}")
            for _ in range(2):
                values = int_vars(rng)
                args = {name: values[name] for name in used}
                checked += self.same("compile reuse", (s, args), lambda: f(**args),
                                     lambda: oracle_value(oracle_parse(oracle_lex(s, True), True),
                                                          False, args), "int")

        step = 0
        while checked < 1500:
            step += 1
            mode = step % 6
            if mode == 0:  # valid base expressions with all four operators
                s = join(rng, fresh(rng, BASE))
                checked += check_calc(s)
                checked += check_ext(s, int_vars(rng), False)
            elif mode == 1:  # powers and names in integer mode
                s = join(rng, fresh(rng, INT_EXT))
                variables = int_vars(rng)
                checked += check_ext(s, variables, False)
                try:
                    fine = isinstance(oracle_value(oracle_parse(oracle_lex(s, True), True),
                                                   False, variables), int)
                except (ValueError, ZeroDivisionError, KeyError, Unspecified):
                    fine = False
                used = sorted(names_in(s))
                if fine and used:  # one missing name can only give KeyError
                    del variables[rng.choice(used)]
                    checked += self.same("evaluate missing name", s,
                                         lambda: solution.evaluate(s, dict(variables)),
                                         lambda: oracle_value(
                                             oracle_parse(oracle_lex(s, True), True),
                                             False, variables), "int")
            elif mode == 2:  # negative exponents in integer mode, with no division
                s = join(rng, fresh(rng, INT_NEGEXP))
                checked += check_ext(s, int_vars(rng), False)
            elif mode == 3:  # exact mode with decimals, fractions and negative exponents
                s = join(rng, fresh(rng, EXACT))
                checked += check_ext(s, exact_vars(rng), True)
            elif mode == 4:  # mutated expressions with no / or ^, mostly malformed
                toks = mutate(rng, fresh(rng, SAFE), SAFE_POOL)
                if rng.random() < 0.15:
                    toks.insert(rng.randint(0, len(toks)), rng.choice(BAD_BASE))
                s = join(rng, toks)
                checked += check_calc(s)
                toks = mutate(rng, fresh(rng, SAFE_NAMES), SAFE_POOL + ("x", "y"))
                if rng.random() < 0.15:
                    toks.insert(rng.randint(0, len(toks)), rng.choice(BAD_EXT))
                checked += check_ext(join(rng, toks), int_vars(rng), False)
            else:  # random token soup for the two functions that do not evaluate
                toks = [rng.choice(PARSE_POOL) for _ in range(rng.randint(0, 9))]
                s = join(rng, toks)
                checked += self.same("to_rpn soup", s, lambda: solution.to_rpn(s),
                                     lambda: oracle_rpn(oracle_parse(oracle_lex(s, True), True)),
                                     "list")
                checked += check_tokens(s, rng.random() < 0.5)
                s = join(rng, mutate(rng, fresh(rng, INT_EXT), PARSE_POOL))
                checked += self.same("to_rpn mutated", s, lambda: solution.to_rpn(s),
                                     lambda: oracle_rpn(oracle_parse(oracle_lex(s, True), True)),
                                     "list")
        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
