"""j001: Transaction rule parser.

Public entry points:

RuleProcessor   holds rules in insertion order and decides each transaction
apply_rules     runs one list of rules over one list of transactions
parse_record    turns one text record into a dict (record variant)
filter_records  keeps the text records that satisfy every condition (record variant)

The work has three layers, and each layer has one job:

1. _tokenize turns the rule text into tokens, so quoted text is never split.
2. _Parser turns tokens into small condition objects, once per rule.
3. Each condition object answers matches(transaction).
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Callable, Iterable, Mapping, NamedTuple, Optional, Sequence, Union

Transaction = Mapping[str, Any]

ACCEPT = "accept"
BLOCK = "block"
MAX_NESTING = 100  # deepest level of parentheses that a condition may use

# ---------------------------------------------------------------------------
# Layer 1: tokens
# ---------------------------------------------------------------------------

_KEYWORDS = {"accept", "block", "if", "and", "or", "true", "false"}

# Quoted text comes first, so words such as "and" inside it are never operators.
# The number pattern spells out 0-9 because \d also accepts non-ASCII digits.
_TOKEN = re.compile(
    r"""
      (?P<text>"[^"]*"|'[^']*')
    | (?P<number>-?[0-9]+(?:\.[0-9]+)?(?![\w.]))
    | (?P<compare>>=|<=|!=|==|=|>|<)
    | (?P<paren>[()])
    | (?P<word>\w+)
    """,
    re.VERBOSE,
)


class _Token(NamedTuple):
    kind: str    # text, number, compare, paren, name, end, or a lower-case keyword
    value: str
    position: int


def _tokenize(text: str) -> list[_Token]:
    tokens: list[_Token] = []
    position = 0
    while position < len(text):
        if text[position].isspace():
            position += 1
            continue
        match = _TOKEN.match(text, position)
        if match is None:
            raise ValueError(f"unexpected character at position {position} in {text!r}")
        kind, value = str(match.lastgroup), match.group()
        if kind == "word":
            if value.lower() in _KEYWORDS:
                kind = value.lower()
            elif value.isidentifier():
                kind = "name"
            else:
                raise ValueError(f"bad field name {value!r} at position {position}")
        elif kind == "text":
            value = value[1:-1]
        tokens.append(_Token(kind, value, position))
        position = match.end()
    tokens.append(_Token("end", "", len(text)))
    return tokens


# ---------------------------------------------------------------------------
# Layer 3: condition objects (defined before the parser that builds them)
# ---------------------------------------------------------------------------

_COMPARE: dict[str, Callable[[Any, Any], bool]] = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}
# "10000 < amount" means "amount > 10000". Equality reads the same both ways.
_MIRROR = {"=": "=", "!=": "!=", ">": "<", ">=": "<=", "<": ">", "<=": ">="}


def _clean_value(field: str, value: Any) -> Union[bool, Decimal, str]:
    """Bring a field value to one of the three types that a rule can name."""
    if isinstance(value, (bool, str)):  # bool goes first because bool is a subclass of int
        return value
    if isinstance(value, (int, float, Decimal)):
        # str() first, so the float 10.1 equals the rule text 10.1 exactly.
        number = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
        if number.is_finite():
            return number
    raise ValueError(f"field {field!r} holds an unsupported value {value!r}")


@dataclass(frozen=True)
class _Flag:
    field: str

    def matches(self, transaction: Transaction) -> bool:
        value = transaction.get(self.field)
        if value is None:
            return False
        if not isinstance(value, bool):  # the string "false" is truthy in Python
            raise ValueError(f"field {self.field!r} is used as a flag but holds {value!r}")
        return value


@dataclass(frozen=True)
class _Comparison:
    field: str
    symbol: str
    literal: Union[bool, Decimal, str]

    def matches(self, transaction: Transaction) -> bool:
        raw = transaction.get(self.field)
        if raw is None:  # a missing field differs from every literal
            return self.symbol == "!="
        value = _clean_value(self.field, raw)
        if type(value) is not type(self.literal):
            raise ValueError(f"field {self.field!r} holds {raw!r}, but the rule expects "
                             f"the type of {self.literal!r}")
        return _COMPARE[self.symbol](value, self.literal)


@dataclass(frozen=True)
class _Group:
    """Terms joined by AND / OR and read from left to right."""

    first: "_Condition"
    rest: tuple[tuple[str, "_Condition"], ...]

    def matches(self, transaction: Transaction) -> bool:
        result = self.first.matches(transaction)
        for joiner, term in self.rest:
            # The next term matters only for "true AND term" and "false OR term".
            # In both cases the running result becomes the value of that term.
            if result == (joiner == "and"):
                result = term.matches(transaction)
        return result


_Condition = Union[_Flag, _Comparison, _Group]


# ---------------------------------------------------------------------------
# Layer 2: parser (recursive descent, one method per grammar line)
# ---------------------------------------------------------------------------

class _Parser:
    """rule      := (ACCEPT | BLOCK) IF condition
    condition := term ((AND | OR) term)*
    term      := "(" condition ")" | operand [compare operand]
    operand   := field | text | number | TRUE | FALSE
    """

    def __init__(self, text: str, and_first: bool) -> None:
        self._text = text
        self._tokens = _tokenize(text)
        self._next = 0
        self._and_first = and_first
        self._depth = 0

    def parse_rule(self) -> tuple[str, _Condition]:
        action = self._expect(ACCEPT, BLOCK).kind
        self._expect("if")
        return action, self.parse_condition()

    def parse_condition(self) -> _Condition:
        condition = self._condition()
        self._expect("end")
        return condition

    def _condition(self) -> _Condition:
        first = self._term()
        rest: list[tuple[str, _Condition]] = []
        while self._peek() in ("and", "or"):
            joiner = self._advance().kind
            rest.append((joiner, self._term()))
        return _join_and_first(first, rest) if self._and_first else _join(first, rest)

    def _term(self) -> _Condition:
        token = self._advance()
        if token.kind == "paren" and token.value == "(":
            self._depth += 1
            if self._depth > MAX_NESTING:
                raise ValueError(f"more than {MAX_NESTING} nested parentheses")
            inner = self._condition()
            closing = self._advance()
            if closing.value != ")" or closing.kind != "paren":
                raise self._error(closing)
            self._depth -= 1
            return inner
        if self._peek() == "compare":
            return self._comparison(token, self._advance().value, self._advance())
        if token.kind == "name":
            return _Flag(token.value)
        raise self._error(token)

    def _comparison(self, left: _Token, symbol: str, right: _Token) -> _Comparison:
        symbol = "=" if symbol == "==" else symbol
        if left.kind != "name":  # put the field on the left
            left, right, symbol = right, left, _MIRROR[symbol]
        if left.kind != "name":
            raise self._error(left)
        if right.kind == "name":
            raise ValueError(f"{left.value!r} is compared with the bare word {right.value!r} "
                             f"in {self._text!r}, and text needs quotes")
        literal = self._literal(right)
        if symbol not in ("=", "!=") and not isinstance(literal, Decimal):
            raise ValueError(f"{symbol!r} needs a number in {self._text!r}")
        return _Comparison(left.value, symbol, literal)

    def _literal(self, token: _Token) -> Union[bool, Decimal, str]:
        if token.kind == "text":
            return token.value
        if token.kind == "number":
            return Decimal(token.value)
        if token.kind in ("true", "false"):
            return token.kind == "true"
        raise self._error(token)

    def _peek(self) -> str:
        return self._tokens[self._next].kind

    def _advance(self) -> _Token:
        token = self._tokens[self._next]
        if token.kind != "end":  # the end token stays in place, so this never overruns
            self._next += 1
        return token

    def _expect(self, *kinds: str) -> _Token:
        token = self._advance()
        if token.kind not in kinds:
            raise self._error(token)
        return token

    def _error(self, token: _Token) -> ValueError:
        found = "end of rule" if token.kind == "end" else repr(token.value)
        return ValueError(f"unexpected {found} at position {token.position} in {self._text!r}")


def _join(first: _Condition, rest: Sequence[tuple[str, _Condition]]) -> _Condition:
    return _Group(first, tuple(rest)) if rest else first


def _join_and_first(first: _Condition, rest: Sequence[tuple[str, _Condition]]) -> _Condition:
    """Cut the terms at each OR, so every run of AND terms becomes one group."""
    runs: list[list[_Condition]] = [[first]]
    for joiner, term in rest:
        if joiner == "or":
            runs.append([term])
        else:
            runs[-1].append(term)
    groups = [_join(run[0], [("and", term) for term in run[1:]]) for run in runs]
    return _join(groups[0], [("or", group) for group in groups[1:]])


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

class _Rule(NamedTuple):
    text: str
    action: str
    condition: _Condition


class RuleProcessor:
    """Return an accept or block decision for each transaction."""

    def __init__(self, default: str = ACCEPT, and_first: bool = False) -> None:
        """default is the decision when no rule matches. and_first=True makes AND bind
        tighter than OR. Otherwise both have equal rank and read from left to right."""
        if default not in (ACCEPT, BLOCK):
            raise ValueError(f"default must be {ACCEPT!r} or {BLOCK!r}, not {default!r}")
        self._default = default
        self._and_first = and_first
        self._rules: list[_Rule] = []

    def add_rule(self, text: str) -> None:
        """Raise ValueError for a malformed rule, and leave the earlier rules as they were."""
        action, condition = _Parser(text, self._and_first).parse_rule()
        self._rules.append(_Rule(text, action, condition))

    def matching_rule(self, transaction: Transaction) -> Optional[str]:
        """Return the text of the rule that decides the transaction, or None."""
        rule = self._first_match(transaction)
        return None if rule is None else rule.text

    def decide(self, transaction: Transaction) -> str:
        """Return "accept" or "block" for the transaction."""
        rule = self._first_match(transaction)
        return self._default if rule is None else rule.action

    def _first_match(self, transaction: Transaction) -> Optional[_Rule]:
        for rule in self._rules:
            if rule.condition.matches(transaction):
                return rule
        return None


def apply_rules(rules: Iterable[str], transactions: Iterable[Transaction],
                default: str = ACCEPT, and_first: bool = False) -> list[str]:
    """Return one decision per transaction, in input order."""
    processor = RuleProcessor(default, and_first)
    for text in rules:
        processor.add_rule(text)
    return [processor.decide(transaction) for transaction in transactions]


# One "field=value" pair. A value may sit in double quotes, and then it may hold commas.
_PAIR = re.compile(r'([^=,"]*)=(?:\s*"([^"]*)"\s*|([^,"]*))(,|\Z)')


def parse_record(text: str) -> dict[str, str]:
    """Return the fields of one text record, with every value as text."""
    fields: dict[str, str] = {}
    position = 0
    while True:
        match = _PAIR.match(text, position)
        if match is None:
            raise ValueError(f"malformed record {text!r} at position {position}")
        raw_name, quoted, plain, separator = match.groups()
        name = raw_name.strip()
        if not name.isidentifier() or name in fields:
            raise ValueError(f"bad or repeated field name {name!r} in {text!r}")
        fields[name] = quoted if quoted is not None else plain.strip()
        if not separator:
            return fields
        position = match.end()


def filter_records(conditions: Iterable[str], records: Iterable[str]) -> list[str]:
    """Return the records that satisfy every condition, unchanged and in input order."""
    parsed = [_Parser(text, and_first=False).parse_condition() for text in conditions]
    kept: list[str] = []
    for record in records:
        fields = parse_record(record)
        if all(condition.matches(fields) for condition in parsed):
            kept.append(record)
    return kept
