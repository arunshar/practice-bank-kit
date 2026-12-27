"""Transaction rule engine.

Rules such as `BLOCK if (amount > 10000 OR fraud_flag) AND country != "US"` are
tokenized, parsed by recursive descent into condition nodes, and evaluated against
transactions in insertion order. The same condition language also filters text records.
"""

from __future__ import annotations

import operator
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Callable, Iterable, Mapping, NamedTuple, Optional, Union

Transaction = Mapping[str, Any]
Literal = Union[bool, Decimal, str]

ACTIONS = ("accept", "block")
KEYWORDS = {"accept", "block", "if", "and", "or", "true", "false"}
MAX_NESTING = 100

OPERATORS: dict[str, Callable[[Any, Any], bool]] = {
    "=": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}
FLIPPED = {"=": "=", "!=": "!=", ">": "<", ">=": "<=", "<": ">", "<=": ">="}

TOKEN_PATTERN = re.compile(
    r"""
      (?P<text>"[^"]*"|'[^']*')
    | (?P<number>-?[0-9]+(?:\.[0-9]+)?(?![\w.]))
    | (?P<compare>>=|<=|!=|==|=|>|<)
    | (?P<open>\()
    | (?P<close>\))
    | (?P<word>\w+)
    """,
    re.VERBOSE,
)


class Token(NamedTuple):
    kind: str
    value: str
    position: int


def tokenize(text: str) -> list[Token]:
    """Split a rule into tokens, ending with an `end` token."""
    tokens: list[Token] = []
    position = 0
    while position < len(text):
        if text[position].isspace():
            position += 1
            continue
        match = TOKEN_PATTERN.match(text, position)
        if match is None:
            raise ValueError(f"unexpected character {text[position]!r} at position {position}")
        kind, value = str(match.lastgroup), match.group()
        if kind == "text":
            value = value[1:-1]
        elif kind == "word":
            if value.lower() in KEYWORDS:
                kind = value.lower()
            elif value.isidentifier():
                kind = "field"
            else:
                raise ValueError(f"invalid field name {value!r} at position {position}")
        tokens.append(Token(kind, value, position))
        position = match.end()
    tokens.append(Token("end", "", len(text)))
    return tokens


def normalize(field: str, value: Any) -> Literal:
    """Convert a transaction value to bool, str or an exact Decimal."""
    if isinstance(value, (bool, str)):
        return value
    if isinstance(value, float):
        value = Decimal(str(value))
    if isinstance(value, (int, Decimal)):
        number = Decimal(value)
        if number.is_finite():
            return number
    raise ValueError(f"field {field!r} has unsupported value {value!r}")


@dataclass(frozen=True)
class Flag:
    """A bare boolean field."""

    field: str

    def matches(self, transaction: Transaction) -> bool:
        value = transaction.get(self.field)
        if value is None:
            return False
        if not isinstance(value, bool):
            raise ValueError(f"field {self.field!r} must be a boolean, got {value!r}")
        return value


@dataclass(frozen=True)
class Comparison:
    """A field compared with a literal. The field is always on the left."""

    field: str
    symbol: str
    literal: Literal

    def matches(self, transaction: Transaction) -> bool:
        raw = transaction.get(self.field)
        if raw is None:
            return self.symbol == "!="
        value = normalize(self.field, raw)
        if type(value) is not type(self.literal):
            raise ValueError(f"cannot compare {self.field!r} = {raw!r} with {self.literal!r}")
        return OPERATORS[self.symbol](value, self.literal)


@dataclass(frozen=True)
class Chain:
    """Terms joined by AND / OR, evaluated from left to right with short-circuiting."""

    first: "Condition"
    rest: tuple[tuple[str, "Condition"], ...]

    def matches(self, transaction: Transaction) -> bool:
        result = self.first.matches(transaction)
        for joiner, term in self.rest:
            if joiner == "and" and not result:
                return False
            if joiner == "or" and result:
                return True
            result = term.matches(transaction)
        return result


Condition = Union[Flag, Comparison, Chain]


def make_chain(first: Condition, rest: list[tuple[str, Condition]]) -> Condition:
    return Chain(first, tuple(rest)) if rest else first


def group_and_terms(first: Condition, rest: list[tuple[str, Condition]]) -> Condition:
    """Bind AND tighter than OR by collecting each run of AND terms into its own chain."""
    or_terms: list[Condition] = []
    head, run = first, []
    for joiner, term in rest:
        if joiner == "and":
            run.append((joiner, term))
        else:
            or_terms.append(make_chain(head, run))
            head, run = term, []
    or_terms.append(make_chain(head, run))
    return make_chain(or_terms[0], [("or", term) for term in or_terms[1:]])


class Parser:
    """Recursive descent parser for rules and bare conditions.

    rule      := (ACCEPT | BLOCK) IF condition
    condition := term ((AND | OR) term)*
    term      := "(" condition ")" | field | operand compare operand
    """

    def __init__(self, text: str, and_first: bool = False) -> None:
        self.text = text
        self.and_first = and_first
        self.tokens = tokenize(text)
        self.index = 0
        self.depth = 0

    def parse_rule(self) -> tuple[str, Condition]:
        action = self.expect(*ACTIONS).kind
        self.expect("if")
        return action, self.parse_condition()

    def parse_condition(self) -> Condition:
        condition = self.condition()
        self.expect("end")
        return condition

    def condition(self) -> Condition:
        first = self.term()
        rest: list[tuple[str, Condition]] = []
        while self.peek().kind in ("and", "or"):
            joiner = self.advance().kind
            rest.append((joiner, self.term()))
        return group_and_terms(first, rest) if self.and_first else make_chain(first, rest)

    def term(self) -> Condition:
        token = self.advance()
        if token.kind == "open":
            self.depth += 1
            if self.depth > MAX_NESTING:
                raise ValueError(f"parentheses nest deeper than {MAX_NESTING} levels")
            inner = self.condition()
            self.expect("close")
            return inner
        if self.peek().kind == "compare":
            symbol = self.advance().value
            return self.comparison(token, symbol, self.advance())
        if token.kind == "field":
            return Flag(token.value)
        raise self.unexpected(token)

    def comparison(self, left: Token, symbol: str, right: Token) -> Comparison:
        if symbol == "==":
            symbol = "="
        if left.kind != "field":
            left, right, symbol = right, left, FLIPPED[symbol]
        if left.kind != "field":
            raise self.unexpected(left)
        literal = self.literal(right)
        if symbol not in ("=", "!=") and not isinstance(literal, Decimal):
            raise ValueError(f"operator {symbol!r} needs a number in {self.text!r}")
        return Comparison(left.value, symbol, literal)

    def literal(self, token: Token) -> Literal:
        if token.kind == "text":
            return token.value
        if token.kind == "number":
            return Decimal(token.value)
        if token.kind in ("true", "false"):
            return token.kind == "true"
        raise self.unexpected(token)

    def peek(self) -> Token:
        return self.tokens[self.index]

    def advance(self) -> Token:
        token = self.tokens[self.index]
        if token.kind != "end":
            self.index += 1
        return token

    def expect(self, *kinds: str) -> Token:
        token = self.advance()
        if token.kind not in kinds:
            raise self.unexpected(token)
        return token

    def unexpected(self, token: Token) -> ValueError:
        found = "end of input" if token.kind == "end" else repr(token.value)
        return ValueError(f"unexpected {found} at position {token.position} in {self.text!r}")


class Rule(NamedTuple):
    text: str
    action: str
    condition: Condition


class RuleProcessor:
    """Decide transactions with an ordered list of rules. The first match wins."""

    def __init__(self, default: str = "accept", and_first: bool = False) -> None:
        if default not in ACTIONS:
            raise ValueError(f"default must be 'accept' or 'block', got {default!r}")
        self.default = default
        self.and_first = and_first
        self.rules: list[Rule] = []

    def add_rule(self, text: str) -> None:
        """Parse and append a rule. Raises ValueError if the rule is malformed."""
        action, condition = Parser(text, self.and_first).parse_rule()
        self.rules.append(Rule(text, action, condition))

    def decide(self, transaction: Transaction) -> str:
        """Return "accept" or "block" for one transaction."""
        rule = self._find(transaction)
        return rule.action if rule else self.default

    def matching_rule(self, transaction: Transaction) -> Optional[str]:
        """Return the text of the deciding rule, or None if the default applied."""
        rule = self._find(transaction)
        return rule.text if rule else None

    def _find(self, transaction: Transaction) -> Optional[Rule]:
        return next((rule for rule in self.rules if rule.condition.matches(transaction)), None)


def apply_rules(rules: Iterable[str], transactions: Iterable[Transaction],
                default: str = "accept", and_first: bool = False) -> list[str]:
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


def satisfies(condition: str, fields: Mapping[str, str]) -> bool:
    """Return True when the parsed record meets one text condition."""
    return Parser(condition).parse_condition().matches(fields)


def filter_records(conditions: Iterable[str], records: Iterable[str]) -> list[str]:
    """Return the records that satisfy every condition, in input order."""
    kept: list[str] = []
    for record in records:
        fields = parse_record(record)
        if all(satisfies(condition, fields) for condition in conditions):
            kept.append(record)
    return kept
