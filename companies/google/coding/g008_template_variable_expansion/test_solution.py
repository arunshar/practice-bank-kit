"""Tests for g008. Run: practicebank test g008 --target solution"""

import json
import random
import unittest

from solution import (
    CycleError,
    TemplateError,
    TemplateSyntaxError,
    UndefinedVariableError,
    VariableStore,
    expand_template,
    find_cycle,
    solve_json,
    tokenize_percent,
)


def brute_expand(mapping, text):
    """Reference: plain recursion with a path set and no memo (percent syntax)."""

    def expand_str(s, path):
        out = []
        for kind, val in tokenize_percent(s):
            if kind == "lit":
                out.append(val)
            else:
                if val in path:
                    raise CycleError([val])
                if val not in mapping:
                    raise UndefinedVariableError(val)
                out.append(expand_str(mapping[val], path | {val}))
        return "".join(out)

    return expand_str(text, frozenset())


def brute_has_cycle(mapping):
    """Reference: a cycle exists if some name can reach itself."""
    adj = {k: [v for kind, v in tokenize_percent(s) if kind == "ref" and v in mapping] for k, s in mapping.items()}
    for start in mapping:
        seen, todo = set(), list(adj[start])
        while todo:
            x = todo.pop()
            if x == start:
                return True
            if x not in seen:
                seen.add(x)
                todo.extend(adj[x])
    return False


class TestRecordExamples(unittest.TestCase):
    def test_percent_example(self):
        m = {"USER": "admin", "HOME": "/%USER%/home"}
        self.assertEqual(expand_template(m, "I am %USER% My home is %HOME%"), "I am admin My home is /admin/home")

    def test_json_greeting(self):
        raw = '{"variables":{"NAME":"Alice","GREETING":"Hello, ${NAME}!"},"text":"${GREETING}"}'
        self.assertEqual(json.loads(solve_json(raw)), "Hello, Alice!")

    def test_json_cycle(self):
        raw = '{"variables":{"A":"${B}","B":"${A}"},"text":"${A}"}'
        self.assertEqual(json.loads(solve_json(raw)), {"error": "invalid_reference"})


class TestPercentGrammar(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(expand_template({}, ""), "")

    def test_no_placeholders(self):
        self.assertEqual(expand_template({}, "plain text"), "plain text")

    def test_escape(self):
        self.assertEqual(expand_template({}, "100%% sure"), "100% sure")
        self.assertEqual(expand_template({"A": "x"}, "%%A%%"), "%A%")

    def test_escape_in_value_not_rescanned(self):
        # The value prints "%B%" literally, and it must not be expanded again.
        m = {"A": "%%B%%", "B": "boom"}
        self.assertEqual(expand_template(m, "%A%"), "%B%")

    def test_adjacent(self):
        self.assertEqual(expand_template({"A": "1", "B": "2"}, "%A%%B%"), "12")

    def test_unmatched_percent(self):
        with self.assertRaises(TemplateSyntaxError):
            expand_template({}, "50% off")

    def test_invalid_name(self):
        with self.assertRaises(TemplateSyntaxError):
            expand_template({}, "%a b%")
        with self.assertRaises(TemplateSyntaxError):
            expand_template({}, "%1A%")

    def test_malformed_value_only_when_reached(self):
        m = {"BAD": "50% off", "OK": "fine"}
        self.assertEqual(expand_template(m, "%OK%"), "fine")
        with self.assertRaises(TemplateSyntaxError):
            expand_template(m, "%BAD%")

    def test_undefined(self):
        with self.assertRaises(UndefinedVariableError):
            expand_template({}, "%X%")

    def test_self_cycle(self):
        with self.assertRaises(CycleError) as cm:
            expand_template({"A": "x%A%"}, "%A%")
        self.assertEqual(cm.exception.cycle, ["A", "A"])

    def test_cycle_path_reported(self):
        with self.assertRaises(CycleError) as cm:
            expand_template({"S": "%A%", "A": "%B%", "B": "%C%", "C": "%A%"}, "%S%")
        self.assertEqual(cm.exception.cycle, ["A", "B", "C", "A"])

    def test_unreachable_cycle_ignored(self):
        m = {"A": "%B%", "B": "%A%", "C": "ok"}
        self.assertEqual(expand_template(m, "%C%"), "ok")

    def test_diamond_shared_dependency(self):
        m = {"D": "d", "B": "%D%b", "C": "%D%c", "A": "%B%%C%"}
        self.assertEqual(expand_template(m, "%A%|%A%"), "dbdc|dbdc")

    def test_empty_value(self):
        self.assertEqual(expand_template({"E": ""}, "[%E%]"), "[]")

    def test_case_sensitive(self):
        with self.assertRaises(UndefinedVariableError):
            expand_template({"user": "x"}, "%USER%")

    def test_errors_share_base_class(self):
        for exc in (CycleError, UndefinedVariableError, TemplateSyntaxError):
            self.assertTrue(issubclass(exc, TemplateError))


class TestVariableStore(unittest.TestCase):
    def test_set_get_raw_expand(self):
        s = VariableStore({"NAME": "Alice"})
        s.set("GREETING", "Hi ${NAME}")
        self.assertEqual(s.get_raw("GREETING"), "Hi ${NAME}")
        self.assertEqual(s.expand("${GREETING}!"), "Hi Alice!")

    def test_get_raw_undefined(self):
        with self.assertRaises(UndefinedVariableError):
            VariableStore({}).get_raw("X")
        with self.assertRaises(KeyError):
            VariableStore({}).get_raw("X")

    def test_set_invalidates_cache(self):
        s = VariableStore({"A": "${B}", "B": "1"})
        self.assertEqual(s.expand("${A}"), "1")
        s.set("B", "2")
        self.assertEqual(s.expand("${A}"), "2")
        s.set("B", "${A}")
        with self.assertRaises(CycleError):
            s.expand("${A}")
        s.set("B", "3")
        self.assertEqual(s.expand("${A}"), "3")

    def test_lone_dollar_and_braces_literal(self):
        s = VariableStore({"X": "1"})
        self.assertEqual(s.expand("$5 {X} $X ${X}"), "$5 {X} $X 1")

    def test_aliases_and_percent_syntax(self):
        s = VariableStore(syntax="percent")
        s.define("A", "a")
        self.assertEqual(s.substitute("%A%%%"), "a%")

    def test_unknown_syntax(self):
        with self.assertRaises(ValueError):
            VariableStore({}, syntax="curly")

    def test_json_undefined(self):
        raw = '{"variables":{"A":"x"},"text":"${A}${B}"}'
        self.assertEqual(json.loads(solve_json(raw)), {"error": "invalid_reference"})

    def test_json_unrelated_cycle(self):
        raw = '{"variables":{"A":"${B}","B":"${A}","C":"c"},"text":"[${C}]"}'
        self.assertEqual(json.loads(solve_json(raw)), "[c]")


class TestLarge(unittest.TestCase):
    def test_deep_chain_no_recursion_error(self):
        n = 2000
        m = {f"V{i}": f"%V{i + 1}%" for i in range(n)}
        m[f"V{n}"] = "end"
        self.assertEqual(expand_template(m, "%V0%"), "end")

    def test_deep_chain_cycle(self):
        n = 2000
        m = {f"V{i}": f"%V{(i + 1) % n}%" for i in range(n)}
        with self.assertRaises(CycleError):
            expand_template(m, "%V0%")

    def test_doubling_needs_memo(self):
        # Without memoization this visits 2^20 nodes. With it, each name once.
        k = 20
        m = {"L0": "x"}
        for i in range(1, k + 1):
            m[f"L{i}"] = f"%L{i - 1}%%L{i - 1}%"
        self.assertEqual(len(expand_template(m, "%L20%")), 2**k)


class TestFindCycle(unittest.TestCase):
    def test_none(self):
        self.assertIsNone(find_cycle({}))
        self.assertIsNone(find_cycle({"A": "%B%", "B": "b", "C": "%A%%B%"}))

    def test_finds_unreachable_cycle(self):
        cyc = find_cycle({"C": "ok", "A": "%B%", "B": "%A%"})
        self.assertIsNotNone(cyc)
        self.assertEqual(cyc[0], cyc[-1])
        self.assertEqual(set(cyc), {"A", "B"})

    def test_undefined_is_leaf(self):
        self.assertIsNone(find_cycle({"A": "%MISSING%"}))

    def test_dollar_syntax(self):
        self.assertEqual(find_cycle({"A": "${A}"}, syntax="dollar"), ["A", "A"])


class TestRandomized(unittest.TestCase):
    def _random_map(self, rng):
        names = [chr(ord("A") + i) for i in range(rng.randint(1, 6))]
        m = {}
        for nm in names:
            parts = []
            for _ in range(rng.randint(0, 3)):
                r = rng.random()
                if r < 0.45:
                    parts.append(f"%{rng.choice(names + ['Z'])}%")
                elif r < 0.55:
                    parts.append("%%")
                else:
                    parts.append(rng.choice(["a", "b", "xy", ""]))
            m[nm] = "".join(parts)
        return m, names

    def test_matches_brute_force(self):
        rng = random.Random(8)
        for _ in range(3000):
            m, names = self._random_map(rng)
            text = "".join(f"%{rng.choice(names)}%" if rng.random() < 0.6 else "t" for _ in range(rng.randint(0, 3)))
            try:
                expected = brute_expand(m, text)
            except TemplateError:
                expected = None
            try:
                got = expand_template(m, text)
            except TemplateError:
                got = None
            self.assertEqual(got, expected, (m, text))
            self.assertEqual(find_cycle(m) is not None, brute_has_cycle(m), m)



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_many_escapes_linear(self):
        import time
        from solution import tokenize_percent
        text = "x%%" * 200_000
        t0 = time.perf_counter()
        toks = tokenize_percent(text)
        self.assertLess(time.perf_counter() - t0, 2.0)
        self.assertEqual(toks, [("lit", "x%" * 200_000)])

    def test_tokens_merge_literals_around_refs(self):
        from solution import tokenize_percent
        self.assertEqual(tokenize_percent("a%%b%X%c%%"),
                         [("lit", "a%b"), ("ref", "X"), ("lit", "c%")])

    def test_back_to_back_refs_and_escape_tie(self):
        self.assertEqual(expand_template({"A": "1", "B": "2"}, "%A%%B%"), "12")
        self.assertEqual(expand_template({"A": "1"}, "%%%A%"), "%1")
        with self.assertRaises(TemplateSyntaxError):
            expand_template({"A": "1"}, "%%A%")

    def test_cycle_error_leaves_store_usable(self):
        store = VariableStore({"A": "${B}", "B": "${A}", "C": "ok"})
        with self.assertRaises(CycleError):
            store.expand("${A}")
        self.assertEqual(store.expand("${C}"), "ok")
        store.set("B", "fixed")
        self.assertEqual(store.expand("${A}"), "fixed")

if __name__ == "__main__":
    unittest.main()
