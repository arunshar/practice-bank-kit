# j004 AI review answers

The line numbers refer to the original `ai_candidate.py`. The bugs are independent, so each one can be fixed alone. The exact wording of a Python syntax error can differ between Python versions.

**Bug 1:** Default values attach to the wrong parameters. The place is `_SourceGenerator.visit_arguments`, line 152.

- **What is wrong:** In a Python syntax tree, `node.defaults` holds the defaults of the last positional parameters. The candidate puts the padding after the defaults, so they move to the first parameters. The result is right only when every positional parameter has a default or none has one.
- **Minimal input:** `signature_source("price(amount, currency='usd')")`
- **Wrong output:** `TemplateSyntaxError`, because the generated source is `def price(amount='usd', currency): pass`
- **Right output:** `"price(amount, currency='usd')"`
- **Caught by:** `test_every_parameter_kind`, `test_signatures`, `test_defs`, `test_expressions_keep_their_tree` and `test_templates_match_a_direct_interpreter`
- **Fix:**

```diff
-        defaults = node.defaults + [None] * (len(positional) - len(node.defaults))
+        defaults = [None] * (len(positional) - len(node.defaults)) + node.defaults
```

- **Why an LLM makes this mistake:** Padding a short list at its end is the common pattern. The list `kw_defaults` in the same node already has one entry per parameter, so the different rule for `defaults` is easy to miss.

**Bug 2:** The include limit is one level too low. The place is `Template._render`, line 576.

- **What is wrong:** The first template renders at depth 0, so 50 includes below it reach depth 50. The contract allows that chain and refuses the next one. The check `depth >= MAX_INCLUDE_DEPTH` already refuses depth 50.
- **Minimal input:** Files `t0` to `t49` each include the next file, and `t50` holds the text `end`. Render `t0`.
- **Wrong output:** `TemplateError: includes are nested more than 50 deep`
- **Right output:** `"end"`
- **Caught by:** `test_depth_limit_is_inclusive`. The tests for a longer chain and for a cycle stay green, because those cases must fail anyway.
- **Fix:**

```diff
-        if depth >= MAX_INCLUDE_DEPTH:
+        if depth > MAX_INCLUDE_DEPTH:
```

- **Why an LLM makes this mistake:** The form `count >= MAX` is the usual guard when a count starts at 1 or when the limit itself is not allowed. The model copies it and does not check where the depth starts. The error message even says "more than 50", which contradicts the check.

**Bug 3:** An included template sees the loop variables of its parent. The place is the inner function `include` in `Template._render`, line 584.

- **What is wrong:** The candidate passes `namespace` to the included template. That dictionary is the live global scope of the running parent, so it also holds top-level loop variables and the parent's defs. Assumption 13 says that an include sees the original context and no loop variables. A loop variable can therefore replace a context value of the same name, and a missing name can go unnoticed.
- **Minimal input:** The file `row` holds `[${x}]`. The file `page` holds the three lines below. Call `render(xs=[1, 2], x="ctx")` on `page`.

```text
% for x in xs:
<%include file="row"/>
% endfor
```

- **Wrong output:** `"[1]\n[2]\n"`
- **Right output:** `"[ctx]\n[ctx]\n"`. Without `x` in the context, the right result is a `NameError`, but the candidate still prints `"[1]\n[2]\n"`.
- **Caught by:** `test_include_does_not_see_loop_variables`. The test `test_include_sees_the_render_context` stays green, because its page has no loop and both dictionaries give the same text.
- **Fix:**

```diff
-            return self._lookup.get_template(uri)._render(namespace, depth + 1)
+            return self._lookup.get_template(uri)._render(context, depth + 1)
```

- **Why an LLM makes this mistake:** Many template engines let an include see the current scope, so the leak looks like a feature. The name `namespace` is also in reach and sounds like the right thing to pass on. The rule sits near the end of a long list of assumptions, so it is easy to miss.
- **A test to add:** The page's own defs leak in the same way, and no test checks that. Add this method to `IncludeTest` in `test_solution.py`.

```python
def test_include_does_not_see_the_defs_of_the_page(self):
    self.put(self.first, "row", "${mark()}")
    self.put(self.first, "page", '<%def name="mark()">!</%def><%include file="row"/>')
    page = TemplateLookup([self.first]).get_template("page")
    with self.assertRaises(NameError):
        page.render()
```

**Scoring:** There are 3 bugs. Count a bug only when you gave a failing input, the expected output and a fix.

- **3 of 3:** This is a strong result, because you checked the contract as well as the red tests.
- **2 of 3:** This is acceptable. If you missed bug 3, practice reading each assumption against the code, because only one test points at it.
- **0 or 1 of 3:** Repeat the card after a day. Start from the smallest failing test and follow the data to the first wrong value.
- **Extra credit:** You wrote the test for the leaking defs, or you said why `test_include_sees_the_render_context` cannot see bug 3.
- **Lost credit:** You rewrote a whole function, changed a test to match the candidate, or reported a problem without an input that shows it.
