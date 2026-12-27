"""g028: Calculator with parentheses.

Two public entry points:

calculate(s)
    The optimal base solution. One left-to-right pass with an explicit
    stack of frames, so it never recurses. It supports + - * /, brackets,
    unary plus and minus, and integer division that truncates toward zero.
    It also covers variant 1 (add and subtract only) and variant 2
    (no brackets), because those inputs are subsets of the base grammar.

evaluate(s, variables=None, exact=False)
    A precedence-climbing parser for the extended variants. It adds the
    right-associative power operator ^ (variant 4), named variables
    (variant 5) and exact rational arithmetic with decimal literals
    (variant 6). It recurses once per bracket level, so it suits normal
    inputs. The base calculate() is the one to use for very deep nesting.

compile_expression(s) returns a reusable callable for follow-up 6.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Callable, Dict, List, Optional, Tuple, Union

Number = Union[int, Fraction]


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

def _trunc_div(a: int, b: int) -> int:
    """Integer division that rounds toward zero, as C and Java do."""
    if b == 0:
        raise ZeroDivisionError("division by zero")
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


# ---------------------------------------------------------------------------
# Base solution: iterative single pass, O(n) time, O(n) space
# ---------------------------------------------------------------------------

def _apply(stack: List[int], op: str, value: int) -> None:
    """Fold one finished operand into the current additive stack.

    The stack holds signed terms whose sum is the value of the current
    bracket level. + and - push a new term. * and / change the last term,
    which gives them higher precedence without a second pass.
    """
    if op == "+":
        stack.append(value)
    elif op == "-":
        stack.append(-value)
    elif op == "*":
        stack[-1] *= value
    else:  # "/"
        stack[-1] = _trunc_div(stack[-1], value)


def calculate(s: str) -> int:
    """Evaluate an integer expression with + - * /, brackets and unary signs.

    Raises ValueError for malformed input and ZeroDivisionError for x/0.
    """
    # Saved state for each open bracket: (outer stack, outer op, outer sign).
    frames: List[Tuple[List[int], str, int]] = []
    stack: List[int] = []      # signed terms of the current bracket level
    op = "+"                   # operator waiting for the next operand
    num = 0                    # value of the operand being built
    sign = 1                   # unary sign waiting to apply to that operand
    expect_operand = True      # True right after start, '(' or an operator
    in_number = False          # True while reading consecutive digits

    for ch in s:
        # ASCII digits only. str.isdigit() also accepts characters such as
        # '\u00b2' or Arabic-Indic digits, which would corrupt num silently.
        if "0" <= ch <= "9":
            if not expect_operand and not in_number:
                raise ValueError("two operands in a row")
            num = num * 10 + (ord(ch) - 48)
            expect_operand = False
            in_number = True
            continue
        in_number = False
        if ch == " ":
            continue
        if ch == "(":
            if not expect_operand:
                raise ValueError("'(' cannot follow an operand")
            frames.append((stack, op, sign))
            stack, op, sign, num = [], "+", 1, 0
            expect_operand = True
        elif ch == ")":
            if expect_operand:
                raise ValueError("')' must follow an operand")
            if not frames:
                raise ValueError("unbalanced ')'")
            _apply(stack, op, sign * num)
            inner = sum(stack)
            stack, op, sign = frames.pop()
            num = inner           # the bracket now acts as one operand
            expect_operand = False
        elif ch in "+-*/":
            if expect_operand:
                if ch == "-":
                    sign = -sign  # unary minus
                elif ch == "+":
                    pass          # unary plus
                else:
                    raise ValueError(f"operator {ch!r} is missing a left operand")
                continue
            _apply(stack, op, sign * num)
            op, num, sign = ch, 0, 1
            expect_operand = True
        else:
            raise ValueError(f"invalid character {ch!r}")

    if expect_operand:
        raise ValueError("expression is empty or ends with an operator")
    if frames:
        raise ValueError("unbalanced '('")
    _apply(stack, op, sign * num)
    return sum(stack)


# ---------------------------------------------------------------------------
# Extended variants: tokenizer plus precedence climbing
# ---------------------------------------------------------------------------

Token = Tuple[str, Union[str, int, Fraction, None]]


def tokenize(s: str, exact: bool = False) -> List[Token]:
    """Split s into tokens: ('num', v), ('name', str) or ('op', char)."""
    tokens: List[Token] = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
        elif "0" <= ch <= "9" or ch == ".":
            j = i
            while j < n and ("0" <= s[j] <= "9" or s[j] == "."):
                j += 1
            text = s[i:j]
            if text.count(".") > 1 or text == ".":
                raise ValueError(f"bad number {text!r}")
            if "." in text:
                if not exact:
                    raise ValueError("decimal literals need exact=True")
                tokens.append(("num", Fraction(text)))
            else:
                tokens.append(("num", int(text)))
            i = j
        elif ch.isalpha() or ch == "_":
            j = i
            while j < n and (s[j].isalnum() or s[j] == "_"):
                j += 1
            tokens.append(("name", s[i:j]))
            i = j
        elif ch in "+-*/^()":
            tokens.append(("op", ch))
            i += 1
        else:
            raise ValueError(f"invalid character {ch!r}")
    tokens.append(("end", None))
    return tokens


class _Parser:
    """Recursive-descent parser with this grammar.

    expr  := term (('+' | '-') term)*
    term  := unary (('*' | '/') unary)*
    unary := ('+' | '-') unary | power
    power := atom ('^' unary)?          # right-associative
    atom  := number | name | '(' expr ')'

    Because unary wraps power, -2^2 equals -(2^2) = -4, as in mathematics.
    """

    def __init__(self, tokens: List[Token], variables: Dict[str, Number],
                 exact: bool) -> None:
        self.t = tokens
        self.i = 0
        self.vars = variables
        self.exact = exact

    def peek(self) -> Token:
        return self.t[self.i]

    def take(self) -> Token:
        tok = self.t[self.i]
        self.i += 1
        return tok

    def parse(self) -> Number:
        if self.peek()[0] == "end":
            raise ValueError("empty expression")
        value = self.expr()
        if self.peek()[0] != "end":
            raise ValueError(f"unexpected token {self.peek()[1]!r}")
        return value

    def expr(self) -> Number:
        value = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            rhs = self.term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def term(self) -> Number:
        value = self.unary()
        while self.peek() in (("op", "*"), ("op", "/")):
            op = self.take()[1]
            rhs = self.unary()
            value = value * rhs if op == "*" else self.divide(value, rhs)
        return value

    def unary(self) -> Number:
        if self.peek() == ("op", "-"):
            self.take()
            return -self.unary()
        if self.peek() == ("op", "+"):
            self.take()
            return self.unary()
        return self.power()

    def power(self) -> Number:
        base = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            exponent = self.unary()  # recursion gives right associativity
            return self.raise_power(base, exponent)
        return base

    def atom(self) -> Number:
        kind, val = self.take()
        if kind == "num":
            return val  # type: ignore[return-value]
        if kind == "name":
            if val not in self.vars:
                raise KeyError(f"unknown variable {val!r}")
            v = self.vars[val]  # type: ignore[index]
            return Fraction(v) if self.exact else v
        if (kind, val) == ("op", "("):
            value = self.expr()
            if self.take() != ("op", ")"):
                raise ValueError("unbalanced '('")
            return value
        raise ValueError(f"unexpected token {val!r}")

    def divide(self, a: Number, b: Number) -> Number:
        if b == 0:
            raise ZeroDivisionError("division by zero")
        if self.exact:
            return Fraction(a) / Fraction(b)
        return _trunc_div(int(a), int(b))

    def raise_power(self, base: Number, exponent: Number) -> Number:
        if Fraction(exponent).denominator != 1:
            raise ValueError("only integer exponents are supported")
        e = int(exponent)
        if self.exact:
            if base == 0 and e < 0:
                raise ZeroDivisionError("zero to a negative power")
            return Fraction(base) ** e
        if e < 0:
            raise ValueError("negative exponent needs exact=True")
        return int(base) ** e


def evaluate(s: str, variables: Optional[Dict[str, Number]] = None,
             exact: bool = False) -> Number:
    """Evaluate s with + - * / ^, brackets, unary signs and variables.

    exact=False gives integer arithmetic with truncating division.
    exact=True gives Fraction arithmetic and allows decimal literals.
    """
    return _Parser(tokenize(s, exact), dict(variables or {}), exact).parse()


# ---------------------------------------------------------------------------
# Follow-up 6: parse once, evaluate many times
# ---------------------------------------------------------------------------

_PREC = {"+": (1, "L"), "-": (1, "L"), "*": (2, "L"), "/": (2, "L"),
         "^": (4, "R"), "neg": (3, "R")}


def to_rpn(s: str) -> List[Token]:
    """Shunting-yard conversion to reverse Polish notation (iterative)."""
    out: List[Token] = []
    ops: List[str] = []
    expect_operand = True
    for kind, val in tokenize(s, exact=True)[:-1]:
        if kind in ("num", "name"):
            if not expect_operand:
                raise ValueError("two operands in a row")
            out.append((kind, val))
            expect_operand = False
        elif val == "(":
            if not expect_operand:
                raise ValueError("'(' cannot follow an operand")
            ops.append("(")
        elif val == ")":
            if expect_operand:
                raise ValueError("')' must follow an operand")
            while ops and ops[-1] != "(":
                out.append(("op", ops.pop()))
            if not ops:
                raise ValueError("unbalanced ')'")
            ops.pop()
        else:
            op = str(val)
            if expect_operand:
                if op == "+":
                    continue
                if op != "-":
                    raise ValueError(f"operator {op!r} is missing a left operand")
                op = "neg"
            else:
                expect_operand = True
            prec, assoc = _PREC[op]
            while ops and ops[-1] != "(" and op != "neg":
                top_prec = _PREC[ops[-1]][0]
                if top_prec > prec or (top_prec == prec and assoc == "L"):
                    out.append(("op", ops.pop()))
                else:
                    break
            ops.append(op)
    if expect_operand:
        raise ValueError("expression is empty or ends with an operator")
    while ops:
        top = ops.pop()
        if top == "(":
            raise ValueError("unbalanced '('")
        out.append(("op", top))
    return out


def compile_expression(s: str, exact: bool = True) -> Callable[..., Number]:
    """Return f(**variables) that evaluates the parsed expression quickly."""
    rpn = to_rpn(s)
    helper = _Parser([("end", None)], {}, exact)

    def run(**variables: Number) -> Number:
        st: List[Number] = []
        for kind, val in rpn:
            if kind == "num":
                st.append(Fraction(val) if exact else val)  # type: ignore[arg-type]
            elif kind == "name":
                if val not in variables:
                    raise KeyError(f"unknown variable {val!r}")
                v = variables[val]  # type: ignore[index]
                st.append(Fraction(v) if exact else v)
            elif val == "neg":
                st.append(-st.pop())
            else:
                b, a = st.pop(), st.pop()
                if val == "+":
                    st.append(a + b)
                elif val == "-":
                    st.append(a - b)
                elif val == "*":
                    st.append(a * b)
                elif val == "/":
                    st.append(helper.divide(a, b))
                else:
                    st.append(helper.raise_power(a, b))
        return st[0]

    return run
