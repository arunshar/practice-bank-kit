"""r003: Extensible corporate card expense rules engine.

Layers, from the bottom up:
  1. Predicates (Condition, And, Or, Not) answer yes or no for one expense.
  2. Rules give a predicate an id and a description. Group rules add a sum and a limit.
  3. Evaluators run rules over expenses and return violation records.
  4. A parser builds the same objects from JSON-like data, so an API can add rules.
"""
from __future__ import annotations

import operator as _op
import re
from collections import deque
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from reprlib import repr as _short  # a full repr of deeply nested data overflows the stack
from typing import Any, Iterable, Mapping, Sequence

Expense = Mapping[str, str]

MAX_DEPTH = 50    # the deepest nesting that a rule may have
MAX_NODES = 1000  # the most parts that one rule may have

# ASCII digits only. The length caps keep every realistic sum exact in 28-digit Decimal math.
_NUMBER = re.compile(r"[+-]?[0-9]{1,15}(\.[0-9]{1,6})?")


def parse_amount(value: object) -> Decimal | None:
    """Return the exact value of a plain decimal number, or None when it is not one."""
    if isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        value = format(value, "f")
    elif isinstance(value, (int, float)):
        value = str(value)
    if not isinstance(value, str) or not _NUMBER.fullmatch(value):
        return None
    return Decimal(value)


# --------------------------------------------------------------------------- predicates

class Operator(Enum):
    """The comparisons that a condition may use."""
    EQ = "=="
    NE = "!="
    GT = ">"
    GE = ">="
    LT = "<"
    LE = "<="


_OPERATOR_NAMES = [op.value for op in Operator]  # a list, so an unhashable value is safe to test
_TEXT_OPS = {Operator.EQ: _op.eq, Operator.NE: _op.ne}
_NUMBER_OPS = {Operator.GT: _op.gt, Operator.GE: _op.ge, Operator.LT: _op.lt, Operator.LE: _op.le}


class Predicate:
    """A yes or no question about one expense. A new kind subclasses this and must be hashable."""

    def matches(self, expense: Expense) -> bool:
        """Return True when the expense satisfies this predicate."""
        raise NotImplementedError

    def _parts(self) -> tuple[Predicate, ...]:
        """The direct sub-predicates. A leaf has none."""
        return ()

    def _problem(self) -> str | None:
        """Describe what is wrong with this node alone, or return None."""
        return None


@dataclass(frozen=True)
class Condition(Predicate):
    """Compare one field with a fixed value."""
    field: str
    operator: Operator
    value: str | int | float | Decimal

    def matches(self, expense: Expense) -> bool:
        """Return True when the field is present and the comparison holds."""
        actual = expense.get(self.field)
        if actual is None:
            return False
        if self.operator in _TEXT_OPS:
            return _TEXT_OPS[self.operator](actual, self.value)
        left, right = parse_amount(actual), parse_amount(self.value)
        if left is None or right is None:  # an unreadable number is a non-match, not a crash
            return False
        return _NUMBER_OPS[self.operator](left, right)

    def _problem(self) -> str | None:
        if not isinstance(self.field, str) or not self.field:
            return "a condition needs a field name"
        if not isinstance(self.operator, Operator):
            return f"unknown operator {_short(self.operator)}"
        if self.operator in _TEXT_OPS and not isinstance(self.value, str):
            return f"{self.operator.value} needs a text value, not {_short(self.value)}"
        if self.operator in _NUMBER_OPS and parse_amount(self.value) is None:
            return f"{self.operator.value} needs a number, not {_short(self.value)}"
        return None


@dataclass(frozen=True)
class And(Predicate):
    """Every part must match."""
    parts: tuple[Predicate, ...]

    def matches(self, expense: Expense) -> bool:
        """Return True when every part matches."""
        return all(part.matches(expense) for part in self.parts)

    def _parts(self) -> tuple[Predicate, ...]:
        return self.parts

    def _problem(self) -> str | None:
        return _parts_problem(self.parts)


@dataclass(frozen=True)
class Or(Predicate):
    """At least one part must match."""
    parts: tuple[Predicate, ...]

    def matches(self, expense: Expense) -> bool:
        """Return True when at least one part matches."""
        return any(part.matches(expense) for part in self.parts)

    def _parts(self) -> tuple[Predicate, ...]:
        return self.parts

    def _problem(self) -> str | None:
        return _parts_problem(self.parts)


@dataclass(frozen=True)
class Not(Predicate):
    """The part must not match."""
    part: Predicate

    def matches(self, expense: Expense) -> bool:
        """Return True when the part does not match."""
        return not self.part.matches(expense)

    def _parts(self) -> tuple[Predicate, ...]:
        return (self.part,)


def _parts_problem(parts: object) -> str | None:
    # An empty And matches everything and an empty Or matches nothing. Both are config mistakes.
    if not isinstance(parts, tuple) or not parts:
        return "And and Or need a non-empty tuple of parts"
    return None


def _check_predicate(root: object) -> None:
    """Raise ValueError for a malformed, too deep or too large predicate. Uses its own stack."""
    todo, seen = [(root, 1)], 0
    while todo:
        node, depth = todo.pop()
        seen += 1
        if not isinstance(node, Predicate):
            raise ValueError(f"not a predicate: {_short(node)}")
        if depth > MAX_DEPTH or seen > MAX_NODES:
            raise ValueError("the rule is too deep or too large")
        problem = node._problem()
        if problem:
            raise ValueError(problem)
        todo.extend((part, depth + 1) for part in node._parts())


# --------------------------------------------------------------------------- rules

@dataclass(frozen=True)
class Rule:
    """Flags each expense that the predicate matches. A lower priority number is more urgent."""
    rule_id: str
    description: str
    predicate: Predicate
    priority: int = 0

    def is_violated_by(self, expense: Expense) -> bool:
        """Return True when the expense breaks this rule."""
        return self.predicate.matches(expense)


@dataclass(frozen=True)
class SQLLikeRule:
    """Variant: the filters say which rows the rule covers, and one condition says what is wrong."""
    rule_id: str
    description: str
    filter_conditions: tuple[Predicate, ...]
    violation_condition: Predicate
    priority: int = 0

    def applies_to(self, expense: Expense) -> bool:
        """Return True when every filter condition matches."""
        return all(condition.matches(expense) for condition in self.filter_conditions)

    def is_violated_by(self, expense: Expense) -> bool:
        """Return True when the rule applies and the violation condition matches."""
        return self.applies_to(expense) and self.violation_condition.matches(expense)


def _whole_predicate(rule: Rule | SQLLikeRule) -> Predicate:
    """Return one predicate with the same meaning as the whole rule."""
    if isinstance(rule, SQLLikeRule):
        return And((*rule.filter_conditions, rule.violation_condition))
    return rule.predicate


@dataclass(frozen=True)
class GroupRule:
    """Limits the sum of one field over each group of expenses that pass the optional filter."""
    rule_id: str
    description: str
    threshold: str | int | float | Decimal
    group_by: str = "trip_id"
    aggregate_field: str = "amount_usd"
    filter: Predicate | None = None


@dataclass(frozen=True)
class ForbiddenPairRule:
    """Forbids two expense types from appearing in the same group."""
    rule_id: str
    description: str
    first_type: str
    second_type: str
    group_by: str = "trip_id"


# --------------------------------------------------------------------------- results

@dataclass(frozen=True)
class Violation:
    """One expense broke one rule."""
    expense_id: str
    trip_id: str | None
    rule_id: str
    rule_description: str


@dataclass(frozen=True)
class GroupViolation:
    """One group went over the limit of one group rule."""
    group_by: str
    group_key: str
    rule_id: str
    rule_description: str
    actual_value: Decimal
    threshold: Decimal
    expense_ids: tuple[str, ...]


@dataclass(frozen=True)
class PairViolation:
    """One group holds both forbidden types."""
    group_key: str
    rule_id: str
    rule_description: str
    first_expense_ids: tuple[str, ...]
    second_expense_ids: tuple[str, ...]


@dataclass(frozen=True)
class EvaluationResult:
    """Everything that one evaluation found."""
    expense_violations: list[Violation]
    group_violations: list[GroupViolation]
    unreadable_expense_ids: list[str]

    def to_response(self) -> dict[str, Any]:
        """Return a dictionary of plain JSON types for an API client."""
        return {
            "expense_violations": [
                {"rule_id": v.rule_id, "expense_id": v.expense_id, "trip_id": v.trip_id,
                 "message": f"Expense {v.expense_id} {v.rule_description}"}
                for v in self.expense_violations],
            "group_violations": [
                {"rule_id": g.rule_id, "group_by": g.group_by, "group_key": g.group_key,
                 "message": f"{g.group_by.removesuffix('_id').replace('_', ' ').capitalize()} {g.group_key} {g.rule_description}",
                 "actual_value": format(g.actual_value, "f"), "threshold": format(g.threshold, "f"),
                 "expense_ids": list(g.expense_ids)}
                for g in self.group_violations],
            "unreadable_expense_ids": list(self.unreadable_expense_ids),
        }


# --------------------------------------------------------------------------- input checks

def _check_ids(rules: Iterable[Any]) -> None:
    seen: set[str] = set()
    for rule in rules:
        if not isinstance(rule.rule_id, str) or not rule.rule_id:
            raise ValueError("every rule needs a rule_id")
        if rule.rule_id in seen:
            raise ValueError(f"duplicate rule_id {rule.rule_id!r}")
        seen.add(rule.rule_id)


def _check_rules(rules: Sequence[Rule | SQLLikeRule]) -> None:
    _check_ids(rules)
    for rule in rules:
        _check_predicate(_whole_predicate(rule))


def _expense_id(expense: Expense) -> str:
    expense_id = expense.get("expense_id")
    if not isinstance(expense_id, str) or not expense_id:
        raise ValueError("every expense needs an expense_id, because a violation must name it")
    return expense_id


def _check_expenses(expenses: Sequence[Expense]) -> None:
    seen: set[str] = set()
    for expense in expenses:
        expense_id = _expense_id(expense)
        if expense_id in seen:
            raise ValueError(f"duplicate expense_id {expense_id!r}")
        seen.add(expense_id)


def _violation(rule: Rule | SQLLikeRule, expense: Expense) -> Violation:
    return Violation(expense["expense_id"], expense.get("trip_id"), rule.rule_id, rule.description)


# --------------------------------------------------------------------------- base evaluators

def evaluate_rules(rules: Sequence[Rule | SQLLikeRule], expenses: Sequence[Expense]) -> list[Violation]:
    """Return one Violation per broken rule and expense, by expense position and then rule position."""
    _check_rules(rules)
    _check_expenses(expenses)
    return [_violation(rule, expense)
            for expense in expenses for rule in rules if rule.is_violated_by(expense)]


def evaluate_group_rules(group_rules: Sequence[GroupRule], expenses: Sequence[Expense]) -> list[GroupViolation]:
    """Return one GroupViolation per rule and group over the limit, by rule position and then group appearance."""
    _check_expenses(expenses)
    stream = GroupRuleStream(group_rules)
    for expense in expenses:
        stream.add(expense)
    return stream.current_violations()


class GroupRuleStream:
    """Follow-up: keep group totals up to date while expenses arrive one at a time."""

    def __init__(self, group_rules: Sequence[GroupRule]) -> None:
        _check_ids(group_rules)
        self._rules = list(group_rules)
        self._limits: list[Decimal] = []
        self._slot_of_rule: list[int] = []
        # Rules that sum the same rows share one slot, so each distinct sum is kept once.
        slots: dict[tuple[str, str, Predicate | None], int] = {}
        for rule in self._rules:
            limit = parse_amount(rule.threshold)
            if limit is None or limit < 0:
                raise ValueError(f"threshold must be a number that is at least 0: {_short(rule.threshold)}")
            if not rule.group_by or not rule.aggregate_field:
                raise ValueError("a group rule needs group_by and aggregate_field")
            if rule.filter is not None:
                _check_predicate(rule.filter)
            self._limits.append(limit)
            key = (rule.group_by, rule.aggregate_field, rule.filter)
            self._slot_of_rule.append(slots.setdefault(key, len(slots)))
        self._slots = list(slots)
        # For each slot: group key -> (total, ids of the rows inside it).
        self._groups: list[dict[str, tuple[Decimal, list[str]]]] = [{} for _ in slots]
        self._seen: set[str] = set()

    def add(self, expense: Expense) -> list[GroupViolation]:
        """Return the violations that this expense starts, by rule position."""
        expense_id = _expense_id(expense)
        if expense_id in self._seen:  # a queue may deliver the same event twice
            return []
        self._seen.add(expense_id)
        before: dict[int, tuple[str, Decimal]] = {}
        for slot, (group_by, field, row_filter) in enumerate(self._slots):
            key, amount = expense.get(group_by), parse_amount(expense.get(field))
            if not key or amount is None or (row_filter and not row_filter.matches(expense)):
                continue
            total, ids = self._groups[slot].get(key, (Decimal(0), []))
            before[slot] = (key, total)
            ids.append(expense_id)
            self._groups[slot][key] = (total + amount, ids)
        started = []
        for index, slot in enumerate(self._slot_of_rule):
            if slot in before:
                key, old = before[slot]
                if old <= self._limits[index] < self._groups[slot][key][0]:
                    started.append(self._report(index, key))
        return started

    def current_violations(self) -> list[GroupViolation]:
        """Return the groups over a limit now, by rule position and then first appearance of the group."""
        return [self._report(index, key)
                for index, slot in enumerate(self._slot_of_rule)
                for key, (total, _) in self._groups[slot].items() if total > self._limits[index]]

    def _report(self, index: int, key: str) -> GroupViolation:
        rule = self._rules[index]
        total, ids = self._groups[self._slot_of_rule[index]][key]
        return GroupViolation(rule.group_by, key, rule.rule_id, rule.description,
                              total, self._limits[index], tuple(ids))


def evaluate_all(rules: Sequence[Rule | SQLLikeRule], group_rules: Sequence[GroupRule],
                 expenses: Sequence[Expense]) -> EvaluationResult:
    """Return both kinds of violation, plus the ids of expenses whose amount_usd is not a number."""
    _check_ids([*rules, *group_rules])  # a client looks a rule up by id, so ids are unique across kinds
    expense_violations = evaluate_rules(rules, expenses)  # this call also checks the expense ids
    group_violations = evaluate_group_rules(group_rules, expenses)
    unreadable = [e["expense_id"] for e in expenses if parse_amount(e.get("amount_usd")) is None]
    return EvaluationResult(expense_violations, group_violations, unreadable)


_BASE_RULES = (
    Rule("restaurant-limit", "is a restaurant expense over $75",
         And((Condition("vendor_type", Operator.EQ, "restaurant"),
              Condition("amount_usd", Operator.GT, "75")))),
    Rule("no-airfare", "is airfare, which is not allowed",
         Condition("expense_type", Operator.EQ, "airfare")),
    Rule("no-entertainment", "is entertainment, which is not allowed",
         Condition("expense_type", Operator.EQ, "entertainment")),
    Rule("single-expense-limit", "exceeds $250", Condition("amount_usd", Operator.GT, "250")),
)
_BASE_GROUP_RULES = (
    GroupRule("trip-total-limit", "exceeds $2000 in total", "2000"),
    GroupRule("trip-meals-limit", "exceeds $200 in meals", "200",
              filter=Condition("expense_type", Operator.EQ, "meals")),
)


def evaluate_base_policy(expenses: Sequence[Expense]) -> EvaluationResult:
    """Return the result of the six base rules, in the order that the question lists them."""
    return evaluate_all(_BASE_RULES, _BASE_GROUP_RULES, expenses)


# --------------------------------------------------------------------------- follow-ups

def evaluate_first_violations(rules: Sequence[Rule | SQLLikeRule],
                              expenses: Sequence[Expense]) -> list[Violation]:
    """Return at most one Violation per expense, from the broken rule with the lowest priority number."""
    _check_rules(rules)
    _check_expenses(expenses)
    ordered = sorted(rules, key=lambda rule: rule.priority)  # stable, so ties keep the given order
    found = []
    for expense in expenses:
        rule = next((r for r in ordered if r.is_violated_by(expense)), None)
        if rule is not None:
            found.append(_violation(rule, expense))
    return found


def evaluate_forbidden_pairs(pair_rules: Sequence[ForbiddenPairRule],
                             expenses: Sequence[Expense]) -> list[PairViolation]:
    """Return one PairViolation per rule and group with both types, by rule position and then group appearance."""
    _check_ids(pair_rules)
    _check_expenses(expenses)
    for rule in pair_rules:
        if not rule.first_type or not rule.second_type or rule.first_type == rule.second_type:
            raise ValueError("a forbidden pair needs two different expense types")
    # group_by field -> group key -> expense type -> expense ids
    index: dict[str, dict[str, dict[str, list[str]]]] = {rule.group_by: {} for rule in pair_rules}
    for expense in expenses:
        kind = expense.get("expense_type")
        for group_by, groups in index.items():
            key = expense.get(group_by)
            if key:
                by_type = groups.setdefault(key, {})
                if kind:
                    by_type.setdefault(kind, []).append(expense["expense_id"])
    return [PairViolation(key, rule.rule_id, rule.description,
                          tuple(by_type[rule.first_type]), tuple(by_type[rule.second_type]))
            for rule in pair_rules
            for key, by_type in index[rule.group_by].items()
            if rule.first_type in by_type and rule.second_type in by_type]


def _keys(data: object, required: set[str], optional: set[str] = frozenset()) -> Mapping[str, Any]:
    if not isinstance(data, Mapping):
        raise ValueError(f"expected an object, got {_short(data)}")
    missing, extra = required - data.keys(), data.keys() - required - optional
    if missing or extra:
        raise ValueError(f"missing keys {sorted(missing)}, unknown keys {sorted(map(str, extra))}")
    return data


def _build(node: object, known: Mapping[str, Predicate], depth: int = 1) -> Predicate:
    """Build a predicate from data. The recursion stops at MAX_DEPTH, far below Python's limit."""
    if depth > MAX_DEPTH:
        raise ValueError("the rule is too deep or too large")
    if isinstance(node, Mapping) and len(node) == 1:
        (kind, body), = node.items()
        if kind in ("all", "any"):
            if not isinstance(body, (list, tuple)):
                raise ValueError(f"{kind} needs a list")
            parts = tuple(_build(part, known, depth + 1) for part in body)
            return And(parts) if kind == "all" else Or(parts)
        if kind == "not":
            return Not(_build(body, known, depth + 1))
        if kind == "ref":
            if not isinstance(body, str) or body not in known:
                raise ValueError(f"unknown reference {_short(body)}")
            return known[body]
    leaf = _keys(node, {"field", "op", "value"})
    if leaf["op"] not in _OPERATOR_NAMES:
        raise ValueError(f"unknown operator {_short(leaf['op'])}")
    return Condition(leaf["field"], Operator(leaf["op"]), leaf["value"])


def rule_from_dict(data: Mapping[str, Any]) -> Rule | GroupRule:
    """Return the Rule or GroupRule that the data describes, or raise ValueError."""
    if not isinstance(data, Mapping):
        raise ValueError("a rule must be an object")
    scope = data.get("scope")
    if scope == "expense":
        _keys(data, {"scope", "rule_id", "description", "when"}, {"priority"})
        priority = data.get("priority", 0)
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise ValueError("priority must be an integer")
        rule: Rule | GroupRule = Rule(data["rule_id"], data["description"], _build(data["when"], {}), priority)
        _check_rules([rule])
    elif scope == "group":
        _keys(data, {"scope", "rule_id", "description", "threshold"}, {"group_by", "aggregate_field", "filter"})
        rule = GroupRule(data["rule_id"], data["description"], data["threshold"],
                         data.get("group_by", "trip_id"), data.get("aggregate_field", "amount_usd"),
                         None if data.get("filter") is None else _build(data["filter"], {}))
        if not isinstance(rule.group_by, str) or not isinstance(rule.aggregate_field, str):
            raise ValueError("group_by and aggregate_field must be text")
        GroupRuleStream([rule])  # its constructor holds the group rule checks
    else:
        raise ValueError(f"unknown scope {_short(scope)}")
    if not isinstance(rule.description, str) or not rule.description:
        raise ValueError("a rule needs a description")
    return rule


def _references(node: object) -> set[str]:
    """Names used by {"ref": name} nodes inside one definition."""
    found: set[str] = set()
    todo = [node]
    while todo:
        cur = todo.pop()
        if isinstance(cur, Mapping):
            if len(cur) == 1 and isinstance(cur.get("ref"), str):
                found.add(cur["ref"])
            else:
                todo.extend(cur.values())
        elif isinstance(cur, (list, tuple)):
            todo.extend(cur)
    return found


def resolve_definitions(definitions: Mapping[str, object]) -> dict[str, Predicate]:
    """Return the predicate for each name, or raise ValueError for an unknown or circular reference."""
    needs = {name: _references(node) for name, node in definitions.items()}
    users: dict[str, list[str]] = {name: [] for name in definitions}
    for name, refs in needs.items():
        for ref in refs:
            if ref not in definitions:
                raise ValueError(f"unknown reference {ref!r}")
            users[ref].append(name)
    waiting = {name: len(refs) for name, refs in needs.items()}
    ready = deque(name for name, count in waiting.items() if count == 0)
    built: dict[str, Predicate] = {}
    while ready:
        name = ready.popleft()
        built[name] = _build(definitions[name], built)
        _check_predicate(built[name])  # checked at once, so an oversized rule cannot grow further
        for user in users[name]:
            waiting[user] -= 1
            if waiting[user] == 0:
                ready.append(user)
    if len(built) < len(definitions):
        raise ValueError(f"circular reference among {sorted(set(definitions) - set(built))}")
    return {name: built[name] for name in definitions}


class RuleSet:
    """Follow-up: rules prepared once and then run on many batches."""

    def __init__(self, rules: Sequence[Rule | SQLLikeRule]) -> None:
        _check_rules(rules)
        self._rules = list(rules)
        self._ids: dict[Predicate, int] = {}
        self._nodes: list[tuple[Predicate, tuple[int, ...]]] = []
        self._roots = [self._intern(_whole_predicate(rule)) for rule in self._rules]
        # Rule positions stored under a (field, value) pair that a matching expense must have.
        self._by_pair: dict[tuple[str, str], list[int]] = {}
        self._always: list[int] = []
        for position, rule in enumerate(self._rules):
            anchors = _anchors(_whole_predicate(rule))
            if anchors is None:
                self._always.append(position)
            else:
                for pair in anchors:
                    self._by_pair.setdefault(pair, []).append(position)
        self._fields = {field for field, _ in self._by_pair}

    def evaluate(self, expenses: Sequence[Expense]) -> list[Violation]:
        """Return the same list as evaluate_rules, with each distinct predicate run at most once per expense."""
        _check_expenses(expenses)
        found = []
        for expense in expenses:
            positions = set(self._always)
            for field in self._fields:
                value = expense.get(field)
                if value is not None:
                    positions.update(self._by_pair.get((field, value), ()))
            memo: dict[int, bool] = {}
            for position in sorted(positions):
                if self._value(self._roots[position], expense, memo):
                    found.append(_violation(self._rules[position], expense))
        return found

    def _intern(self, node: Predicate) -> int:
        """Give equal predicates the same number, children first."""
        if node not in self._ids:
            composite = isinstance(node, (And, Or, Not))
            parts = tuple(self._intern(part) for part in node._parts()) if composite else ()
            self._ids[node] = len(self._nodes)
            self._nodes.append((node, parts))
        return self._ids[node]

    def _value(self, number: int, expense: Expense, memo: dict[int, bool]) -> bool:
        if number not in memo:
            node, parts = self._nodes[number]
            if isinstance(node, And):
                result = all(self._value(part, expense, memo) for part in parts)
            elif isinstance(node, Or):
                result = any(self._value(part, expense, memo) for part in parts)
            elif isinstance(node, Not):
                result = not self._value(parts[0], expense, memo)
            else:
                result = node.matches(expense)
            memo[number] = result
        return memo[number]


def _anchors(node: Predicate) -> set[tuple[str, str]] | None:
    """Pairs (field, value) such that every match has at least one of them, or None if unknown."""
    if isinstance(node, Condition) and node.operator is Operator.EQ:
        return {(node.field, node.value)}
    if isinstance(node, And):   # any one part is a necessary condition, so take the smallest set
        options = [a for a in map(_anchors, node.parts) if a is not None]
        return min(options, key=len, default=None)
    if isinstance(node, Or):    # every branch needs an anchor, or a match could slip past
        options = [_anchors(part) for part in node.parts]
        return None if None in options else set().union(*options)
    return None


if __name__ == "__main__":
    import json
    sample = [{"expense_id": "004", "trip_id": "002", "amount_usd": "1996.00", "expense_type": "airfare",
               "vendor_type": "airline", "vendor_name": "Example Air"}]
    print(json.dumps(evaluate_base_policy(sample).to_response(), indent=2))
