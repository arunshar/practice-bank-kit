# g008 AI review answers

The candidate has three planted bugs. Two of them make existing tests fail, and one is silent.

**Bug 1:** `VariableStore._resolve`, lines 181, 190 and 194 of `ai_candidate.py` (off-by-one at a boundary).

The code records each name's position on the stack as `len(stack)` after the push, so the recorded value is one larger than the frame's real index. When a cycle is found, `stack[depth[val]:]` starts one frame too late, and the first name of the cycle drops out of the reported path. Detection still works, so `expand` still raises `CycleError`, but `cycle` is wrong.

- **Input:** `expand_template({"A": "x%A%"}, "%A%")`.
- **Wrong output:** `CycleError` with `cycle == ["A"]`.
- **Right output:** `CycleError` with `cycle == ["A", "A"]`.
- **Second input:** `expand_template({"S": "%A%", "A": "%B%", "B": "%C%", "C": "%A%"}, "%S%")` reports `["B", "C", "A"]`, and it should report `["A", "B", "C", "A"]`.
- **Caught by:** `TestPercentGrammar.test_self_cycle` and `TestPercentGrammar.test_cycle_path_reported`.

```diff
-                        cycle = [f[0] for f in stack[depth[val] :]]
+                        cycle = [f[0] for f in stack[depth[val] - 1 :]]
```

A cleaner fix records the index before the push (`depth[val] = len(stack)` before `stack.append`, and `{root: 0}` for the root), so the value is the frame's real index.

**Why an LLM makes it:** A model often names the map "depth" and thinks of depth as 1-based, while list slicing is 0-based. The push-then-measure order also looks natural, and the mistake only shows in the error payload, which models rarely trace by hand.

**Bug 2:** `find_cycle`, lines 236, 237 and 241 (missed edge case: a component with no source).

The code starts its depth-first search only from "roots", meaning names that no other value references. Every name on a cycle has at least one incoming edge. So a cycle that no root can reach is never visited, and the function returns `None`. The follow-up asks for a cycle anywhere in the map.

- **Input:** `find_cycle({"C": "ok", "A": "%B%", "B": "%A%"})`.
- **Wrong output:** `None`.
- **Right output:** a cycle over A and B, such as `["A", "B", "A"]`.
- **Second input:** `find_cycle({"A": "${A}"}, syntax="dollar")` returns `None`, and it should return `["A", "A"]`. Here the map has no root at all.
- **Caught by:** `TestFindCycle.test_finds_unreachable_cycle`, `TestFindCycle.test_dollar_syntax` and `TestRandomized.test_matches_brute_force`.

```diff
-    referenced = {dep for deps in adj.values() for dep in deps}
-    roots = [name for name in mapping if name not in referenced]
-
     WHITE, GRAY, BLACK = 0, 1, 2
     color: Dict[str, int] = {k: WHITE for k in mapping}
-    for start in roots:
+    for start in mapping:
```

The `color[start] != WHITE` check already skips names that an earlier search finished, so starting from every name keeps the run linear in the size of the graph.

**Why an LLM makes it:** Starting from in-degree-zero nodes is the opening move of Kahn's topological sort, and models blend that pattern into DFS cycle detection. The roots rule works on every acyclic example, and it fails exactly on the graphs where the answer matters.

**Bug 3:** `VariableStore.__init__`, lines 143 and 147 (mutable default argument and shared state).

The signature uses `variables: Dict[str, str] = {}`, and the body stores that dict directly as `self._raw`. Python creates the default dict once, so every store built without arguments shares one dict, and `set` on one store changes all of them. A store built from a caller's dict also aliases it, so `set` writes into the caller's map.

- **Input:** `a = VariableStore(); a.set("A", "1"); VariableStore().expand("${A}")`.
- **Wrong output:** `"1"`.
- **Right output:** `UndefinedVariableError`, because the second store is empty.
- **Second input:** `c = {"X": "x"}; VariableStore(c).set("Y", "y")` leaves `c == {"X": "x", "Y": "y"}`, and `c` should stay `{"X": "x"}`.
- **Caught by:** silent: no existing test catches it. Only one test builds a store with no arguments, and no test checks the caller's dict after a `set`.

```diff
-    def __init__(self, variables: Dict[str, str] = {}, syntax: str = "dollar") -> None:
+    def __init__(self, variables: Optional[Mapping[str, str]] = None, syntax: str = "dollar") -> None:
 ...
-        self._raw: Dict[str, str] = variables
+        self._raw: Dict[str, str] = dict(variables or {})
```

This test method catches it. Add it to `TestVariableStore`.

```python
    def test_stores_do_not_share_or_alias_state(self):
        first = VariableStore()
        first.set("A", "1")
        with self.assertRaises(UndefinedVariableError):
            VariableStore().expand("${A}")
        caller = {"X": "x"}
        VariableStore(caller).set("Y", "y")
        self.assertEqual(caller, {"X": "x"})
```

**Why an LLM makes it:** `= {}` looks like an ordinary default, and storing the argument without a copy saves a line. Both habits pass every single-store test, so nothing in a typical test run pushes back on them.

**Missing tests:** The suite never builds two stores in one test and never checks the caller's dict after `set`, which is why Bug 3 is silent. A test that compares the full cycle path for a self-loop and for a longer chain would catch Bug 1 even without the current path tests. A cycle-only map with no root, such as `{"A": "%B%", "B": "%A%"}`, is the smallest case for Bug 2.

**Scoring:**

- **3 of 3 bugs found, proved and fixed, plus the missing test for Bug 3:** strong hire signal for this round.
- **3 of 3 found, but Bug 3 has no failing input or no new test:** hire signal, with a note to show proof every time.
- **2 of 3 found (usually Bugs 1 and 2, which the tests expose):** borderline. Finding only what the test runner reports shows little independent review.
- **1 or 0 found, or a fix that breaks a passing test:** no hire signal for this round.
- **Extra credit:** The candidate explains that Bug 1 leaves detection correct and only corrupts the error payload. The candidate also notes that the Bug 2 fix keeps the search linear because of the color check.
