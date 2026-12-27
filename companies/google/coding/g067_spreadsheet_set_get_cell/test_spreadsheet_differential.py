"""A dict of raw cells settled by repeated full passes, plus a list of every column name, checks each sheet and helper."""
from __future__ import annotations

import itertools
import random
import string
import unittest
from collections import Counter

SEED = 20261211

LETTERS = string.ascii_uppercase
DIGITS = "0123456789"
# Every column name of one to three letters, in spreadsheet order: A..Z, AA..ZZ, AAA..ZZZ.
COLUMNS = ["".join(p) for k in (1, 2, 3) for p in itertools.product(LETTERS, repeat=k)]
COLUMN_AT = {name: i for i, name in enumerate(COLUMNS)}

# The random sheets write only to GRID. EXTRA names are read and referenced but never written.
GRID = [c + str(r) for c in "ABC" for r in (1, 2, 3)]
EXTRA = ["D1", "Z9", "AA10"]
READ_NAMES = GRID + EXTRA
INT_POOL = [0, 1, -1, 2, 7, -13, 100, 10**30, -(10**30)]
LIT_POOL = ["0", "1", "2", "5", "42", "999", "1000000000000000000000000"]
BAD_TERMS = ["A0", "B00", "1.5", "(A1)", "A1A", "A", "#", "$A$1", "A1:B2", "SUM(A1)",
             "SUM(A1:B2", "SUM()", "SUM(A1B2)", "SUM(A1:B2:C3)", "SUM(A1:B0)", "MAX(A1:B2)"]
BAD_OPS = ["*", "/", "^", "%", ",", "&"]


def oracle_normalize(name):
    up = name.upper()
    cut = 0
    while cut < len(up) and up[cut] in LETTERS:
        cut += 1
    letters, row = up[:cut], up[cut:]
    if not letters or not row or row[0] == "0" or any(ch not in DIGITS for ch in row):
        raise ValueError(name)
    return letters + row


def oracle_split(name):
    full = oracle_normalize(name)
    cut = len(full.rstrip(DIGITS))
    return COLUMN_AT[full[:cut]], int(full[cut:])


def oracle_expand(start, end):
    c1, r1 = oracle_split(start)
    c2, r2 = oracle_split(end)
    return [COLUMNS[c] + str(r)
            for c in range(min(c1, c2), max(c1, c2) + 1)
            for r in range(min(r1, r2), max(r1, r2) + 1)]


def oracle_parse(signs, terms):
    """Turn a structured formula into (constant, list of (sign, cell))."""
    const, refs = 0, []
    for sign, term in zip(signs, terms):
        if term[0] == "lit":
            const += sign * int(term[1])
        elif term[0] == "cell":
            refs.append((sign, oracle_normalize(term[1])))
        else:
            refs.extend((sign, cell) for cell in oracle_expand(term[1], term[2]))
    return const, refs


def oracle_values(raw):
    """Settle every formula by repeated passes. Cells that never settle depend on a cycle."""
    known = {cell: v for cell, v in raw.items() if isinstance(v, int)}
    pending = {cell: v for cell, v in raw.items() if not isinstance(v, int)}
    progress = True
    while progress:
        progress = False
        for cell in list(pending):
            const, refs = pending[cell]
            if all(ref in known or ref not in raw for _, ref in refs):
                known[cell] = const + sum(sign * known.get(ref, 0) for sign, ref in refs)
                del pending[cell]
                progress = True
    return known, set(pending)


def outcome(fn, *args):
    try:
        return ("ok", fn(*args))
    except Exception as exc:  # any error type is compared by name
        return ("raise", type(exc).__name__)


RAISES = ("raise", "ValueError")


def mixed_case(name, rng):
    return "".join(ch.lower() if rng.random() < 0.35 else ch for ch in name)


def spaces(rng):
    """A random space, which the formula grammar ignores. rng None means no spaces."""
    return " " if rng is not None and rng.random() < 0.25 else ""


def render_term(term, rng):
    if term[0] == "sum":
        return "SUM(" + spaces(rng) + term[1] + spaces(rng) + ":" + spaces(rng) + term[2] + spaces(rng) + ")"
    return term[1]


def render(signs, pieces, rng, joiners=None):
    """Join already rendered term strings. joiners overrides the operator before term i."""
    out = "=" + spaces(rng) + pieces[0]
    for i in range(1, len(pieces)):
        op = joiners[i] if joiners and i in joiners else ("+" if signs[i] > 0 else "-")
        out += spaces(rng) + op + spaces(rng) + pieces[i]
    return out + spaces(rng)


def random_terms(rng, cell_pool, range_pool, max_terms):
    k = rng.randint(1, max_terms)
    signs = [1] + [rng.choice((1, -1)) for _ in range(k - 1)]
    terms = []
    for _ in range(k):
        r = rng.random()
        if r < 0.3:
            terms.append(("lit", rng.choice(LIT_POOL)))
        elif r < 0.8:
            terms.append(("cell", mixed_case(rng.choice(cell_pool), rng)))
        else:
            a, b = rng.choice(range_pool)(rng)
            terms.append(("sum", mixed_case(a, rng), mixed_case(b, rng)))
    return signs, terms


def grid_range(rng):
    return rng.choice(GRID + ["D1"]), rng.choice(GRID)


def small_range(rng):
    c = rng.choice([rng.randrange(0, 30), rng.randrange(24, 30), rng.randrange(700, 704)])
    r = rng.randint(1, 30)
    c2 = min(max(c + rng.randint(-3, 3), 0), len(COLUMNS) - 1)
    r2 = max(r + rng.randint(-3, 3), 1)
    return COLUMNS[c] + str(r), COLUMNS[c2] + str(r2)


def wide_cells(rng):
    return COLUMNS[rng.choice([rng.randrange(0, 30), rng.randrange(700, 704)])] + str(rng.randint(1, 30))


def valid_formula(rng, sheet):
    if sheet:
        signs, terms = random_terms(rng, GRID + EXTRA, [grid_range], 3)
    else:
        signs, terms = random_terms(rng, [wide_cells(rng) for _ in range(6)], [small_range], 5)
    text = render(signs, [render_term(t, rng) for t in terms], rng)
    return text, signs, terms


def invalid_formula(rng, sheet):
    """Corrupt a valid formula in a way the grammar can never accept."""
    _, signs, terms = valid_formula(rng, sheet)
    pieces = [render_term(t, rng) for t in terms]
    kind = rng.choice(["empty", "trailing", "double", "badop", "badterm", "adjacent"])
    if kind == "empty":
        return "=" + spaces(rng)
    if kind == "badterm":
        pieces[rng.randrange(len(pieces))] = rng.choice(BAD_TERMS)
        return render(signs, pieces, rng)
    if len(pieces) >= 2 and kind in ("double", "badop"):
        i = rng.randrange(1, len(pieces))
        op = rng.choice("+-") + spaces(rng) + rng.choice("+-") if kind == "double" else rng.choice(BAD_OPS)
        return render(signs, pieces, rng, {i: op})
    if kind == "adjacent":
        spots = [i for i in range(1, len(terms)) if terms[i][0] != "lit"]
        if spots:
            i = rng.choice(spots)
            return render(signs, pieces, rng, {i: ""})
    return render(signs, pieces, rng) + rng.choice("+-")


def valid_name(rng):
    letters = "".join(rng.choice(LETTERS) for _ in range(rng.randint(1, 3)))
    return mixed_case(letters + str(rng.randint(1, 99999)), rng)


def invalid_name(rng):
    letters = "".join(rng.choice(LETTERS) for _ in range(rng.randint(1, 3)))
    row = str(rng.randint(1, 999))
    kind = rng.randrange(7)
    if kind == 0:
        bad = letters
    elif kind == 1:
        bad = row
    elif kind == 2:
        bad = letters + "0" * rng.randint(1, 2)
    elif kind == 3:
        bad = row + letters
    elif kind == 4:
        bad = letters + row + rng.choice(LETTERS)
    elif kind == 5:
        sym = rng.choice("-_.$!#@+")
        at = rng.randint(0, len(letters + row))
        bad = (letters + row)[:at] + sym + (letters + row)[at:]
    else:
        bad = ""
    return mixed_case(bad, rng)


class SpreadsheetDifferential(unittest.TestCase):
    def _sheet_ops(self, solution, ops, label):
        """Apply one op stream to a LazySheet and an EagerSheet and check every read after each op."""
        lazy, eager = solution.LazySheet(), solution.EagerSheet()
        models = [(lazy, {}, True, "lazy"), (eager, {}, False, "eager")]
        for step, op in enumerate(ops):
            for sheet, raw, is_lazy, name in models:
                where = f"{label} {name} step {step} seed {SEED} {ops[:step + 1]!r}"
                if op[0] == "set":
                    _, written, value = op
                    cell = oracle_normalize(written)
                    stored = value if isinstance(value, int) else oracle_parse(value[1], value[2])
                    shown = value if isinstance(value, int) else value[0]
                    trial = dict(raw)
                    trial[cell] = stored
                    rejected = (not is_lazy) and bool(oracle_values(trial)[1])
                    got = outcome(sheet.set_cell, written, shown)
                    want = RAISES if rejected else ("ok", None)
                    if got != want:
                        self.fail(f"set got {got} want {want} {where}")
                    if not rejected:
                        raw.clear()
                        raw.update(trial)
                elif op[0] == "bad_formula":
                    got = outcome(sheet.set_cell, op[1], op[2])
                    if got != RAISES:
                        self.fail(f"malformed formula got {got} {where}")
                else:
                    for fn, args in ((sheet.set_cell, (op[1], 1)), (sheet.get_cell, (op[1],))):
                        got = outcome(fn, *args)
                        if got != RAISES:
                            self.fail(f"bad name got {got} {where}")
                known, cyclic = oracle_values(raw)
                for i, cell in enumerate(READ_NAMES):
                    written = cell.lower() if (i + step) % 2 else cell
                    want = RAISES if cell in cyclic else ("ok", known.get(cell, 0))
                    got = outcome(sheet.get_cell, written)
                    if got != want:
                        self.fail(f"get {written} got {got} want {want} {where}")

    def _basic_ops(self, solution, ops):
        sheet, model = solution.BasicSheet(), {}
        for step, op in enumerate(ops):
            where = f"basic step {step} seed {SEED} {ops[:step + 1]!r}"
            if op[0] == "set":
                got = outcome(sheet.set_cell, op[1], op[2])
                if got != ("ok", None):
                    self.fail(f"set got {got} {where}")
                model[oracle_normalize(op[1])] = op[2]
            else:
                for fn, args in ((sheet.set_cell, (op[1], 5)), (sheet.get_cell, (op[1],))):
                    if outcome(fn, *args) != RAISES:
                        self.fail(f"bad name accepted {where}")
            for i, cell in enumerate(READ_NAMES + ["ZZZ999"]):
                written = cell.lower() if (i + step) % 2 else cell
                got = outcome(sheet.get_cell, written)
                if got != ("ok", model.get(cell, 0)):
                    self.fail(f"get {written} got {got} want {model.get(cell, 0)} {where}")

    def _check_parse(self, solution, text, signs, terms):
        got = outcome(solution.parse_formula, text)
        if signs is None:
            if got != RAISES:
                self.fail(f"malformed formula got {got} seed {SEED} {text!r}")
            return
        const, refs = oracle_parse(signs, terms)
        if got[0] != "ok":
            self.fail(f"parse raised {got} seed {SEED} {text!r}")
        try:
            got_const, got_refs = got[1]
            same = got_const == const and Counter(map(tuple, got_refs)) == Counter(refs)
        except (TypeError, ValueError):
            same = False
        if not same:
            self.fail(f"parse got {got[1]!r} want {(const, refs)!r} seed {SEED} {text!r}")

    def _check_expand(self, solution, start, end):
        got = outcome(solution.expand_range, start, end)
        want = Counter(oracle_expand(start, end))
        if got[0] != "ok" or Counter(list(got[1])) != want:
            self.fail(f"expand_range got {got} want {sorted(want)} seed {SEED} {(start, end)!r}")

    def _check_normalize(self, solution, name):
        try:
            want = ("ok", oracle_normalize(name))
        except ValueError:
            want = RAISES
        got = outcome(solution.normalize, name)
        if got != want:
            self.fail(f"normalize got {got} want {want} seed {SEED} {name!r}")

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        for name in ["a1", "Ab12", "zz99", "AAA1", "A1048576", "XFD3", "", "A", "1", "1A",
                     "A0", "A00", "A-1", "A1A", "A1.5", "A_1", "$A1"]:
            self._check_normalize(solution, name)
            checked += 1
        for start, end in [("A1", "A1"), ("B2", "A1"), ("A1", "B2"), ("Z1", "AA1"), ("AA1", "Z1"),
                           ("ZZ1", "AAA1"), ("A3", "C1"), ("C1", "A3"), ("A1", "A5"), ("E2", "B2")]:
            self._check_expand(solution, start, end)
            checked += 1
        parse_samples = [
            ("=A1+B2-3", [1, 1, -1], [("cell", "A1"), ("cell", "B2"), ("lit", "3")]),
            ("= 4 - a1", [1, -1], [("lit", "4"), ("cell", "a1")]),
            ("=0", [1], [("lit", "0")]),
            ("=A1+A1", [1, 1], [("cell", "A1"), ("cell", "A1")]),
            ("=A1-A1", [1, -1], [("cell", "A1"), ("cell", "A1")]),
            ("=SUM(A1:B2)+1", [1, 1], [("sum", "A1", "B2"), ("lit", "1")]),
            ("=SUM(B2:A1)-SUM(c3:c3)", [1, -1], [("sum", "B2", "A1"), ("sum", "c3", "c3")]),
            ("=SUM ( Z1 : AA2 )", [1], [("sum", "Z1", "AA2")]),
            ("=1000000000000000000000000000000+zz99", [1, 1], [("lit", "1" + "0" * 30), ("cell", "zz99")]),
        ]
        for text, signs, terms in parse_samples:
            self._check_parse(solution, text, signs, terms)
            checked += 1
        for text in ["=", "= ", "=A1+", "=A1-", "=A1++B1", "=A1+-B1", "=A1*B1", "=+", "=A0", "=SUM(A1",
                     "=MAX(A1:B2)", "=3A1", "=A1B2", "=1.5", "=(A1)", "=SUM(A1:B0)"]:
            self._check_parse(solution, text, None, None)
            checked += 1

        def f(signs, terms):
            return (render(signs, [render_term(t, None) for t in terms], None), signs, terms)

        sheet_samples = [
            ("part2", [("set", "A1", 5), ("set", "B1", f([1, 1], [("cell", "A1"), ("lit", "3")])),
                       ("set", "C1", f([1, 1, -1], [("cell", "A1"), ("cell", "B1"), ("lit", "1")])),
                       ("set", "A1", 10), ("set", "A1", f([1], [("cell", "C1")]))]),
            ("part3", [("set", "A1", 1), ("set", "B1", f([1, 1], [("cell", "A1"), ("cell", "A1")])),
                       ("set", "C1", f([1, 1], [("cell", "B1"), ("cell", "A1")])), ("set", "A1", 4),
                       ("set", "A1", f([1], [("cell", "C1")])), ("set", "A1", 2)]),
            ("self", [("set", "A1", f([1], [("cell", "A1")])), ("set", "b2", f([1, 1], [("cell", "b2"), ("lit", "1")])),
                      ("set", "A1", 3), ("set", "B2", f([1], [("sum", "A1", "B2")]))]),
            ("unset_ref", [("set", "A1", f([1, 1], [("cell", "D1"), ("lit", "2")])), ("set", "C3", -7),
                           ("set", "B1", f([1], [("cell", "A1")])), ("set", "B1", 9), ("set", "A1", 100)]),
            ("diamond", [("set", "A1", 10**20), ("set", "B1", f([1], [("cell", "A1")])),
                         ("set", "C1", f([1], [("cell", "A1")])), ("set", "A2", f([1, -1], [("cell", "B1"), ("cell", "C1")])),
                         ("set", "A3", f([1, 1], [("cell", "B1"), ("cell", "C1")])), ("set", "A1", -3)]),
            ("break_cycle", [("set", "B1", f([1], [("cell", "A1")])), ("set", "A1", f([1], [("cell", "B1")])),
                             ("set", "C1", f([1], [("cell", "A1")])), ("set", "B1", 3),
                             ("set", "A1", f([1], [("cell", "B1")]))]),
            ("errors", [("set", "A1", 3), ("bad_formula", "A1", "=A1+"), ("bad_formula", "B1", "=Z0"),
                        ("bad_name", "A0"), ("bad_name", "1A"), ("bad_name", "")]),
        ]
        # A formula swap moves x off y and onto z, then z starts to read y. Changing y must
        # update z before x. Several name triples vary the order in which cells are visited.
        for x, y, z in [("A1", "B2", "C3"), ("A1", "C3", "B2"), ("B2", "A1", "C3"), ("B2", "C3", "A1"),
                        ("C3", "A1", "B2"), ("C3", "B2", "A1"), ("A2", "B3", "C1"), ("B1", "C2", "A3"),
                        ("C1", "A3", "B1"), ("A3", "C1", "B3")]:
            ops = [("set", x, f([1], [("cell", y)])), ("set", x, f([1, 1], [("cell", z), ("lit", "1")])),
                   ("set", z, f([1], [("cell", y)])), ("set", y, 5), ("set", y, -2)]
            sheet_samples.append(("swap", ops))
        for label, ops in sheet_samples:
            self._sheet_ops(solution, ops, label)
            checked += 2
        self._basic_ops(solution, [("set", "A1", 5), ("set", "a1", 7), ("set", "ab12", 10**30),
                                   ("set", "C3", -(10**30)), ("bad_name", "A0"), ("bad_name", "1A")])
        checked += 1

        rounds = 0
        while checked < 500 or rounds < 300:
            rounds += 1
            if rng.random() < 0.7:
                self._check_normalize(solution, valid_name(rng))
            else:
                self._check_normalize(solution, invalid_name(rng))
            start, end = small_range(rng)
            self._check_expand(solution, start, end)
            text, signs, terms = valid_formula(rng, sheet=False)
            self._check_parse(solution, text, signs, terms)
            self._check_parse(solution, invalid_formula(rng, sheet=rng.random() < 0.5), None, None)
            checked += 4

            basic = []
            for _ in range(6):
                if rng.random() < 0.85:
                    basic.append(("set", mixed_case(rng.choice(READ_NAMES), rng), rng.choice(INT_POOL)))
                else:
                    basic.append(("bad_name", invalid_name(rng)))
            self._basic_ops(solution, basic)
            checked += 1

            ops = []
            for _ in range(10):
                r = rng.random()
                cell = mixed_case(rng.choice(GRID), rng)
                if r < 0.3:
                    ops.append(("set", cell, rng.choice(INT_POOL)))
                elif r < 0.9:
                    ops.append(("set", cell, valid_formula(rng, sheet=True)))
                elif r < 0.96:
                    ops.append(("bad_formula", cell, invalid_formula(rng, sheet=True)))
                else:
                    ops.append(("bad_name", invalid_name(rng)))
            self._sheet_ops(solution, ops, "random")
            checked += 2


if __name__ == "__main__":
    unittest.main()
