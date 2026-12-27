"""SQL query plan rewriter: a small plan language, an executor and plan rewrites.

A plan is a tree of immutable nodes. `execute` runs any plan on in-memory tables, and every
rewrite returns a new plan that gives the same rows.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Union

Value = Any  # int, float, str, bool or None, where None is SQL NULL
Row = dict[str, Value]
Tables = Mapping[str, Sequence[Mapping[str, Value]]]


# ---------------------------------------------------------------- expressions
@dataclass(frozen=True)
class Col:
    """The value of the named column in the current row."""

    name: str


@dataclass(frozen=True)
class Lit:
    """A constant. None is SQL NULL."""

    value: Value


@dataclass(frozen=True)
class Compare:
    """left op right, with op one of = <> < <= > >=. The result is NULL when a side is NULL."""

    op: str
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Arith:
    """left op right, with op one of + - *. The result is NULL when a side is NULL."""

    op: str
    left: Expr
    right: Expr


@dataclass(frozen=True)
class And:
    """SQL AND of all parts. An empty tuple is True."""

    parts: tuple[Expr, ...]


@dataclass(frozen=True)
class Or:
    """SQL OR of all parts. An empty tuple is False."""

    parts: tuple[Expr, ...]


@dataclass(frozen=True)
class Not:
    """SQL NOT. NOT NULL is NULL."""

    part: Expr


@dataclass(frozen=True)
class IsNull:
    """True when the part is NULL, and False otherwise. The result is never NULL."""

    part: Expr


Expr = Union[Col, Lit, Compare, Arith, And, Or, Not, IsNull]


# ---------------------------------------------------------------- plan nodes
@dataclass(frozen=True)
class Scan:
    """Read the listed columns of a table. With an alias, column c is output as "alias.c"."""

    table: str
    columns: tuple[str, ...]
    alias: str = ""


@dataclass(frozen=True)
class Filter:
    """Keep the rows for which the predicate is True. False and NULL both drop the row."""

    child: Plan
    predicate: Expr


@dataclass(frozen=True)
class Project:
    """Output one column per (output name, expression) pair."""

    child: Plan
    columns: tuple[tuple[str, Expr], ...]


@dataclass(frozen=True)
class Join:
    """Join on a condition. The kind is "inner" or "left"."""

    left: Plan
    right: Plan
    condition: Expr
    kind: str = "inner"


@dataclass(frozen=True)
class Aggregate:
    """Group rows. Output the group_by columns, then one column per aggregate.

    Each aggregate is (output name, function, input column). The function is one of count, sum,
    min and max. The input column is None only for count, which then counts rows.
    With an empty group_by the output is exactly one row, even for empty input.
    """

    child: Plan
    group_by: tuple[str, ...]
    aggregates: tuple[tuple[str, str, str | None], ...]


@dataclass(frozen=True)
class Limit:
    """Keep the first count rows."""

    child: Plan
    count: int


Plan = Union[Scan, Filter, Project, Join, Aggregate, Limit]

_COMPARE: dict[str, Callable[[Value, Value], bool]] = {
    "=": lambda a, b: a == b,
    "<>": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
}
_ARITH: dict[str, Callable[[Value, Value], Value]] = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
}
_AGGREGATES = ("count", "sum", "min", "max")
_SIZE_CAP = 1000  # a condition may not grow past this many nodes when it moves below a Project
_TRUE, _FALSE, _NULL = Lit(True), Lit(False), Lit(None)


# ---------------------------------------------------------------- tree walks without recursion
def _fold(root: Plan, state: Any, visit: Callable[[Any, Any], tuple[list, Callable]]) -> Any:
    """Walk a plan top down with a state, then build results bottom up.

    visit(node, state) returns the (child, child state) pairs and a function that turns the
    list of child results into this node's result.
    """
    results: list[Any] = []
    stack: list[tuple] = [("open", root, state)]
    while stack:
        step, first, second = stack.pop()
        if step == "open":
            children, build = visit(first, second)
            stack.append(("close", build, len(children)))
            stack.extend(("open", child, s) for child, s in reversed(children))
        else:
            start = len(results) - second
            inputs = results[start:]
            del results[start:]
            results.append(first(inputs))
    return results[0]


def _inputs(plan: Plan) -> list[Plan]:
    if isinstance(plan, Scan):
        return []
    if isinstance(plan, Join):
        return [plan.left, plan.right]
    if isinstance(plan, (Filter, Project, Aggregate, Limit)):
        return [plan.child]
    raise ValueError(f"unknown plan node: {type(plan).__name__}")


def _with_inputs(plan: Plan, inputs: list[Plan]) -> Plan:
    if isinstance(plan, Scan):
        return plan
    if isinstance(plan, Join):
        return replace(plan, left=inputs[0], right=inputs[1])
    return replace(plan, child=inputs[0])


def _operands(expr: Expr) -> tuple[Expr, ...]:
    if isinstance(expr, (Col, Lit)):
        return ()
    if isinstance(expr, (Compare, Arith)):
        return (expr.left, expr.right)
    if isinstance(expr, (And, Or)):
        return tuple(expr.parts)
    if isinstance(expr, (Not, IsNull)):
        return (expr.part,)
    raise ValueError(f"unknown expression node: {type(expr).__name__}")


def _postorder(expr: Expr) -> list[Expr]:
    """All nodes, with operands before their parent and left before right."""
    order, stack = [], [expr]
    while stack:
        node = stack.pop()
        order.append(node)
        stack.extend(_operands(node))
    order.reverse()
    return order


def _rewrite(expr: Expr, change: Callable[[Expr], Expr]) -> Expr:
    """Apply change to every node bottom up."""
    done: list[Expr] = []
    for node in _postorder(expr):
        start = len(done) - len(_operands(node))
        new = done[start:]
        del done[start:]
        if isinstance(node, (Compare, Arith)):
            node = type(node)(node.op, new[0], new[1])
        elif isinstance(node, (And, Or)):
            node = type(node)(tuple(new))
        elif isinstance(node, (Not, IsNull)):
            node = type(node)(new[0])
        done.append(change(node))
    return done[0]


def _refs(expr: Expr) -> set[str]:
    return {node.name for node in _postorder(expr) if isinstance(node, Col)}


# ---------------------------------------------------------------- evaluation
def _truth(value: Value) -> bool | None:
    if value is None or value is True or value is False:
        return value
    raise ValueError(f"a condition must be True, False or NULL, got {value!r}")


def _apply(node: Expr, args: list[Value], row: Mapping[str, Value]) -> Value:
    """The value of one node, given the values of its operands."""
    if isinstance(node, Col):
        return row[node.name]
    if isinstance(node, Lit):
        return node.value
    if isinstance(node, IsNull):
        return args[0] is None
    if isinstance(node, (Compare, Arith)):
        if args[0] is None or args[1] is None:
            return None
        table = _COMPARE if isinstance(node, Compare) else _ARITH
        return table[node.op](args[0], args[1])
    truths = [_truth(a) for a in args]
    if isinstance(node, Not):
        return None if truths[0] is None else not truths[0]
    decisive = isinstance(node, Or)  # one True settles an OR, and one False settles an AND
    if decisive in truths:
        return decisive
    return None if None in truths else not decisive


def _evaluator(expr: Expr) -> Callable[[Mapping[str, Value]], Value]:
    steps = [(node, len(_operands(node))) for node in _postorder(expr)]

    def run(row: Mapping[str, Value]) -> Value:
        values: list[Value] = []
        for node, count in steps:
            start = len(values) - count
            args = values[start:]
            del values[start:]
            values.append(_apply(node, args, row))
        return values[0]

    return run


# ---------------------------------------------------------------- validation and output columns
def _unique(names: Iterable[str]) -> tuple[str, ...]:
    names = tuple(names)
    if len(set(names)) != len(names):
        raise ValueError(f"duplicate output column in {names}")
    return names


def _check_expr(expr: Expr, known: Iterable[str]) -> None:
    known = set(known)
    for node in _postorder(expr):
        if isinstance(node, Col) and node.name not in known:
            raise ValueError(f"unknown column {node.name!r}")
        if isinstance(node, Compare) and node.op not in _COMPARE:
            raise ValueError(f"unknown comparison {node.op!r}")
        if isinstance(node, Arith) and node.op not in _ARITH:
            raise ValueError(f"unknown arithmetic operator {node.op!r}")


def _node_columns(plan: Plan, inputs: list[tuple[str, ...]]) -> tuple[str, ...]:
    """Validate one node and return its output columns."""
    if isinstance(plan, Scan):
        return _unique(f"{plan.alias}.{c}" if plan.alias else c for c in plan.columns)
    if isinstance(plan, Join):
        if plan.kind not in ("inner", "left"):
            raise ValueError(f"unknown join kind {plan.kind!r}")
        both = _unique(inputs[0] + inputs[1])
        _check_expr(plan.condition, both)
        return both
    below = inputs[0]
    if isinstance(plan, Filter):
        _check_expr(plan.predicate, below)
        return below
    if isinstance(plan, Limit):
        if type(plan.count) is not int or plan.count < 0:
            raise ValueError(f"a limit must be a non-negative integer, got {plan.count!r}")
        return below
    if isinstance(plan, Project):
        for _, expr in plan.columns:
            _check_expr(expr, below)
        return _unique(name for name, _ in plan.columns)
    for _, function, column in plan.aggregates:
        if function not in _AGGREGATES:
            raise ValueError(f"unknown aggregate function {function!r}")
        if column is None and function != "count":
            raise ValueError(f"{function} needs an input column")
    used = set(plan.group_by) | {c for _, _, c in plan.aggregates if c is not None}
    if not used <= set(below):
        raise ValueError(f"unknown column in {sorted(used - set(below))}")
    return _unique(plan.group_by + tuple(name for name, _, _ in plan.aggregates))


def _analyze(plan: Plan) -> dict[int, tuple[str, ...]]:
    """Validate the whole plan. Return the output columns of every node, keyed by id(node)."""
    columns: dict[int, tuple[str, ...]] = {}

    def visit(node: Plan, _: None):
        def build(inputs: list[tuple[str, ...]]) -> tuple[str, ...]:
            columns[id(node)] = _node_columns(node, inputs)
            return columns[id(node)]

        return [(child, None) for child in _inputs(node)], build

    _fold(plan, None, visit)
    return columns


def output_columns(plan: Plan) -> tuple[str, ...]:
    """Return the output column names of the plan, in order. Raise ValueError for a bad plan."""
    return _analyze(plan)[id(plan)]


# ---------------------------------------------------------------- execution
def _scan_rows(plan: Scan, tables: Tables) -> list[Row]:
    if plan.table not in tables:
        raise ValueError(f"unknown table {plan.table!r}")
    prefix = f"{plan.alias}." if plan.alias else ""
    try:
        return [{prefix + c: row[c] for c in plan.columns} for row in tables[plan.table]]
    except KeyError as missing:
        raise ValueError(f"table {plan.table!r} has no column {missing}") from None


def _equality_pairs(condition: Expr, left: set[str], right: set[str]) -> list[tuple[str, str]]:
    """The (left column, right column) pairs that the condition requires to be equal."""
    pairs, stack = [], [condition]
    while stack:
        part = stack.pop()
        if isinstance(part, And):
            stack.extend(part.parts)
        elif (isinstance(part, Compare) and part.op == "="
              and isinstance(part.left, Col) and isinstance(part.right, Col)):
            a, b = part.left.name, part.right.name
            if a in left and b in right:
                pairs.append((a, b))
            elif b in left and a in right:
                pairs.append((b, a))
    return pairs


def _join_rows(plan: Join, left: list[Row], right: list[Row],
               left_columns: tuple[str, ...], right_columns: tuple[str, ...]) -> list[Row]:
    matches = _evaluator(plan.condition)
    pairs = _equality_pairs(plan.condition, set(left_columns), set(right_columns))
    # A hash table on the right input narrows the candidates. With no pair, every right row is
    # stored under the empty key. The full condition is still checked for each candidate.
    buckets: dict[tuple, list[Row]] = {}
    for r in right:
        buckets.setdefault(tuple(r[b] for _, b in pairs), []).append(r)
    padding = dict.fromkeys(right_columns)
    out: list[Row] = []
    for l in left:
        candidates = buckets.get(tuple(l[a] for a, _ in pairs), [])
        found = [row for r in candidates if _truth(matches(row := {**l, **r}))]
        if not found and plan.kind == "left":
            found = [{**l, **padding}]
        out.extend(found)
    return out


def _aggregate_rows(plan: Aggregate, rows: list[Row]) -> list[Row]:
    groups: dict[tuple, list[Row]] = {}
    if not plan.group_by:
        groups[()] = []  # a global aggregate returns one row even for empty input
    for row in rows:
        groups.setdefault(tuple(row[c] for c in plan.group_by), []).append(row)
    out = []
    for key, members in groups.items():
        result: Row = dict(zip(plan.group_by, key))
        for name, function, column in plan.aggregates:
            if column is None:
                result[name] = len(members)
                continue
            values = [m[column] for m in members if m[column] is not None]
            if function == "count":
                result[name] = len(values)
            else:
                result[name] = {"sum": sum, "min": min, "max": max}[function](values) if values else None
        out.append(result)
    return out


def _run(plan: Plan, tables: Tables) -> tuple[list[Row], int]:
    """The rows of the plan and the number of rows that entered its joins."""
    columns = _analyze(plan)
    joined = 0

    def rows_of(node: Plan, inputs: list[list[Row]]) -> list[Row]:
        if isinstance(node, Scan):
            return _scan_rows(node, tables)
        if isinstance(node, Join):
            return _join_rows(node, inputs[0], inputs[1], columns[id(node.left)], columns[id(node.right)])
        rows = inputs[0]
        if isinstance(node, Filter):
            keep = _evaluator(node.predicate)
            return [row for row in rows if _truth(keep(row))]
        if isinstance(node, Project):
            compiled = [(name, _evaluator(expr)) for name, expr in node.columns]
            return [{name: value(row) for name, value in compiled} for row in rows]
        if isinstance(node, Aggregate):
            return _aggregate_rows(node, rows)
        return rows[:node.count]

    def visit(node: Plan, _: None):
        def build(inputs: list[list[Row]]) -> list[Row]:
            nonlocal joined
            if isinstance(node, Join):
                joined += len(inputs[0]) + len(inputs[1])
            return rows_of(node, inputs)

        return [(child, None) for child in _inputs(node)], build

    return _fold(plan, None, visit), joined


def execute(plan: Plan, tables: Tables) -> list[Row]:
    """Run the plan and return its rows as new dictionaries.

    Raise ValueError for a bad plan, an unknown table or a missing column.
    """
    return _run(plan, tables)[0]


def join_input_rows(plan: Plan, tables: Tables) -> int:
    """Return how many rows reach the inputs of all joins of the plan, in total, during one run."""
    return _run(plan, tables)[1]


# ---------------------------------------------------------------- simplification
def _is_lit(expr: Expr, value: bool | None) -> bool:
    return isinstance(expr, Lit) and expr.value is value  # Lit(1) == Lit(True), so use `is`


def _simplify_node(node: Expr) -> Expr:
    """Simplify one node whose operands are already simple."""
    if isinstance(node, (Col, Lit)):
        return node
    if isinstance(node, (And, Or)):
        decisive = isinstance(node, Or)
        flat: list[Expr] = []
        for part in node.parts:
            flat.extend(part.parts if type(part) is type(node) else [part])
        if any(_is_lit(part, decisive) for part in flat):
            return Lit(decisive)
        flat = [part for part in flat if not _is_lit(part, not decisive)]
        if not flat:
            return Lit(not decisive)
        if len(flat) == 1:
            return flat[0]
        return _NULL if all(_is_lit(part, None) for part in flat) else type(node)(tuple(flat))
    operands = _operands(node)
    if isinstance(node, (Compare, Arith)) and any(_is_lit(x, None) for x in operands):
        return _NULL
    if all(isinstance(x, Lit) for x in operands):
        try:
            return Lit(_apply(node, [x.value for x in operands], {}))
        except (TypeError, ValueError):
            return node  # leave a badly typed constant for the run to report
    return node


def _merge(conditions: Iterable[Expr]) -> list[Expr]:
    """A list of conditions that must all be True. One that never is True replaces the list."""
    conditions = list(conditions)
    if any(_is_lit(c, False) or _is_lit(c, None) for c in conditions):
        return [_FALSE]
    return conditions


def _split(predicate: Expr) -> list[Expr]:
    """The separate conditions of a predicate, where a row passes only if all are True."""
    simple = simplify_expression(predicate)
    if _is_lit(simple, True):
        return []
    return _merge(simple.parts if isinstance(simple, And) else [simple])


def _all_of(conditions: Sequence[Expr]) -> Expr:
    if not conditions:
        return _TRUE
    return conditions[0] if len(conditions) == 1 else And(tuple(conditions))


def _filtered(plan: Plan, conditions: Sequence[Expr]) -> Plan:
    return Filter(plan, _all_of(conditions)) if conditions else plan


# ---------------------------------------------------------------- filter pushdown
def _substitute(expr: Expr, values: Mapping[str, Expr]) -> Expr:
    return _rewrite(expr, lambda n: values.get(n.name, n) if isinstance(n, Col) else n)


def _never_true_when_null(condition: Expr, columns: Iterable[str]) -> bool:
    """True when the condition provably rejects every row whose given columns are all NULL."""
    simple = simplify_expression(_substitute(condition, dict.fromkeys(columns, _NULL)))
    return _is_lit(simple, False) or _is_lit(simple, None)


def _push_project(node: Project, pending: list[Expr]):
    """Rewrite each condition in terms of the input columns, unless it would grow too much."""
    definitions = dict(node.columns)
    sizes = {name: len(_postorder(expr)) for name, expr in node.columns}
    below: list[Expr] = []
    above: list[Expr] = []
    for condition in pending:
        nodes = _postorder(condition)
        grown = sum(sizes[n.name] if isinstance(n, Col) else 1 for n in nodes)
        if grown > max(_SIZE_CAP, len(nodes)):
            above.append(condition)
        else:
            below.extend(_split(_substitute(condition, definitions)))
    return ([(node.child, _merge(below))],
            lambda inputs: _filtered(replace(node, child=inputs[0]), above))


def _push_join(node: Join, pending: list[Expr], left: set[str], right: set[str]):
    kind = node.kind
    on = _split(node.condition)
    if kind == "left" and any(_never_true_when_null(c, right) for c in pending):
        kind = "inner"  # every NULL-padded row would be dropped above, so do not make them
    to_left: list[Expr] = []
    to_right: list[Expr] = []
    stay_on: list[Expr] = []
    above: list[Expr] = []
    if kind == "inner":
        # ON and WHERE mean the same thing here, so each condition goes as low as it can.
        for c in _merge(on + pending):
            refs = _refs(c)
            (to_left if refs <= left else to_right if refs <= right else stay_on).append(c)
    else:
        # A left row survives a failed ON, so ON conditions may only shrink the right input.
        for c in on:
            (to_right if _refs(c) <= right else stay_on).append(c)
        # WHERE must see the padded rows, so only conditions on the left input may move.
        for c in pending:
            (to_left if _refs(c) <= left else above).append(c)
    return ([(node.left, to_left), (node.right, to_right)],
            lambda inputs: _filtered(Join(inputs[0], inputs[1], _all_of(stay_on), kind), above))


def push_down_filters(plan: Plan) -> Plan:
    """Return a plan with the same rows in which each filter condition sits as low as is safe."""
    columns = _analyze(plan)

    def visit(node: Plan, pending: list[Expr]):
        """pending holds the conditions from above that this node's output must still pass."""
        if isinstance(node, Filter):
            return [(node.child, _merge(_split(node.predicate) + pending))], lambda inputs: inputs[0]
        if isinstance(node, Project):
            return _push_project(node, pending)
        if isinstance(node, Join):
            return _push_join(node, pending, set(columns[id(node.left)]), set(columns[id(node.right)]))
        below: list[Expr] = []
        above = pending
        if isinstance(node, Aggregate) and node.group_by:
            # Such a condition keeps or drops a whole group. A global aggregate has no group to
            # drop: it returns a row for empty input, so even a constant must stay above it.
            keys, above = set(node.group_by), []
            for c in pending:
                (below if _refs(c) <= keys else above).append(c)
        return ([(child, below) for child in _inputs(node)],
                lambda inputs: _filtered(_with_inputs(node, inputs), above))

    return _fold(plan, [], visit)


# ---------------------------------------------------------------- public simplification
def simplify_expression(expr: Expr) -> Expr:
    """Return an expression with the same value on every row and its constant parts worked out."""
    return _rewrite(expr, _simplify_node)


def simplify_plan(plan: Plan) -> Plan:
    """Return a plan with the same rows, simplified expressions and no filter that keeps all rows."""
    _analyze(plan)

    def visit(node: Plan, _: None):
        def build(inputs: list[Plan]) -> Plan:
            if isinstance(node, Filter):
                return _filtered(inputs[0], _split(node.predicate))
            new = _with_inputs(node, inputs)
            if isinstance(new, Join):
                return replace(new, condition=_all_of(_split(new.condition)))
            if isinstance(new, Project):
                return replace(new, columns=tuple((n, simplify_expression(e)) for n, e in new.columns))
            return new

        return [(child, None) for child in _inputs(node)], build

    return _fold(plan, None, visit)


# ---------------------------------------------------------------- column pruning
def prune_columns(plan: Plan) -> Plan:
    """Return a plan with the same rows that reads and computes only the columns it needs."""
    columns = _analyze(plan)

    def visit(node: Plan, needed: set[str]):
        if isinstance(node, Scan):
            pairs = zip(node.columns, columns[id(node)])
            kept = tuple(source for source, name in pairs if name in needed)
            return [], lambda _: replace(node, columns=kept)
        if isinstance(node, Join):
            wanted = needed | _refs(node.condition)
            return ([(child, wanted & set(columns[id(child)])) for child in _inputs(node)],
                    lambda inputs: _with_inputs(node, inputs))
        if isinstance(node, Filter):
            wanted = needed | _refs(node.predicate)
        elif isinstance(node, Project):
            node = replace(node, columns=tuple(c for c in node.columns if c[0] in needed))
            wanted = set().union(*(_refs(expr) for _, expr in node.columns))
        elif isinstance(node, Aggregate):
            node = replace(node, aggregates=tuple(a for a in node.aggregates if a[0] in needed))
            wanted = set(node.group_by) | {c for _, _, c in node.aggregates if c is not None}
        else:
            wanted = needed
        return [(node.child, wanted)], lambda inputs: _with_inputs(node, inputs)

    return _fold(plan, set(columns[id(plan)]), visit)


def optimize(plan: Plan) -> Plan:
    """Return a plan with the same rows after all the rewrites in this module."""
    return prune_columns(push_down_filters(simplify_plan(plan)))


# ---------------------------------------------------------------- display
def _text(expr: Expr) -> str:
    done: list[str] = []
    for node in _postorder(expr):
        start = len(done) - len(_operands(node))
        args = done[start:]
        del done[start:]
        if isinstance(node, Col):
            text = node.name
        elif isinstance(node, Lit):
            v = node.value
            text = "NULL" if v is None else str(v).upper() if isinstance(v, bool) else repr(v)
        elif isinstance(node, (Compare, Arith)):
            text = f"({args[0]} {node.op} {args[1]})"
        elif isinstance(node, (And, Or)):
            word = " AND " if isinstance(node, And) else " OR "
            text = f"({word.join(args)})" if args else str(isinstance(node, And)).upper()
        else:
            text = f"(NOT {args[0]})" if isinstance(node, Not) else f"({args[0]} IS NULL)"
        done.append(text)
    return done[0]


def explain(plan: Plan) -> str:
    """Return the plan as text: one node per line, root first, two spaces of indent per level.

    Each line starts with the class name of its node, and the left input of a join comes first.
    """
    _analyze(plan)
    lines, stack = [], [(plan, 0)]
    while stack:
        node, depth = stack.pop()
        if isinstance(node, Scan):
            detail = f"{node.table} {node.alias}".rstrip() + f" [{', '.join(node.columns)}]"
        elif isinstance(node, Filter):
            detail = _text(node.predicate)
        elif isinstance(node, Project):
            detail = ", ".join(f"{_text(expr)} AS {name}" for name, expr in node.columns)
        elif isinstance(node, Join):
            detail = f"{node.kind} ON {_text(node.condition)}"
        elif isinstance(node, Aggregate):
            made = [f"{f}({c or '*'}) AS {name}" for name, f, c in node.aggregates]
            detail = f"by [{', '.join(node.group_by)}] {', '.join(made)}".rstrip()
        else:
            detail = str(node.count)
        lines.append(f"{'  ' * depth}{type(node).__name__} {detail}".rstrip())
        stack.extend((child, depth + 1) for child in reversed(_inputs(node)))
    return "\n".join(lines)
