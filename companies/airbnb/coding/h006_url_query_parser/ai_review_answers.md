# h006 AI review answers

Do not read this file until you finish the card. The candidate fails 3 of the 37 existing tests. Line numbers refer to the original `ai_candidate.py`.

## Bug 1

**Bug 1:** `_split_query`, lines 30 and 31. The code looks for the `?` first and cuts the fragment second.

**What is wrong:** The fragment starts at the first `#` in the URL, even when a `?` comes later. The candidate finds that later `?` inside the fragment and reads the rest of the fragment as a query. The two orders give the same result when the `?` comes first, so ordinary URLs hide the mistake.

**Minimal input:** `parse_query("/p#x?a=1")`

- Wrong output: `{"a": "1"}`
- Right output: `{}`

**Caught by:** `ParseQuery.test_fragment` catches it. `RandomizedAndLarge.test_against_brute_force` catches it too.

**Fix:**

```diff
-    _, _, query = url.partition("?")
-    query, _, _ = query.partition("#")
+    before_fragment, _, _ = url.partition("#")
+    _, _, query = before_fragment.partition("?")
```

**Why an LLM makes this mistake:** The prompt describes the query first and mentions the fragment only in a follow-up. The model writes the steps in the order of the prompt, and the usual example `/p?a=1#section` works.

## Bug 2

**Bug 2:** `_store`, lines 37 and 38. The code uses the truth value of the stored value to decide whether the key is new.

**What is wrong:** An empty string, `None`, `0` and `False` are all real stored values, but `not existing` is true for each of them. The next value for that key then replaces the first one, and the first value is lost without an error. Both parsers call `_store`, so both are wrong.

**Minimal input:** `parse_query("?a=&a=1")`

- Wrong output: `{"a": "1"}`
- Right output: `{"a": ["", "1"]}`

The typed parser fails in the same way. `parse_typed_query("?a=0&a=1", convert=True)` returns `{"a": 1}`, and the right output is `{"a": [0, 1]}`.

**Caught by:** `ParseQuery.test_repeat_after_falsy_first_value` catches it. `RandomizedAndLarge.test_against_brute_force` catches it too. No existing test covers the typed example above.

**Fix:**

```diff
-    existing = params.get(key)
-    if not existing:
+    if key not in params:
         params[key] = value
-    elif isinstance(existing, list):
+        return
+    existing = params[key]
+    if isinstance(existing, list):
         existing.append(value)
```

Changing the test to `existing is None` is not enough, because `missing=None` stores `None` as a real value.

**Why an LLM makes this mistake:** The pattern `value = d.get(key)` followed by `if not value` is very common in Python code. It is safe when every stored value is truthy, and the examples in the prompt have only truthy values.

## Bug 3

**Bug 3:** `parse_typed_query`, line 91. The branch for `key=value` stores the raw key without decoding it.

**What is wrong:** Keys may hold percent escapes, and the result must hold the decoded characters. The typed parser decodes values and bare keys, but it skips the key when an `=` is present. Two spellings of one key also stay apart, so their values are not collected in a list.

**Minimal input:** `parse_typed_query("?first%20name=Ann")`

- Wrong output: `{"first%20name": "Ann"}`
- Right output: `{"first name": "Ann"}`

**Caught by:** This bug is silent: no existing test catches it. The typed tests use an encoded key only in `?%21x`, which is a bare key. The randomized test checks only `parse_query`.

**Fix:**

```diff
-            _store(params, key, _coerce(unquote(value), convert))
+            _store(params, unquote(key), _coerce(unquote(value), convert))
```

**Missing test:** Add this method to the class `TypedQuery`.

```python
    def test_typed_keys_are_decoded(self):
        self.assertEqual(
            parse_typed_query("?first%20name=Ann&a%62=1&ab=2"),
            {"first name": "Ann", "ab": ["1", "2"]},
        )
```

**Why an LLM makes this mistake:** The variant is about typed values, so the model focuses on the value. It writes the loop a second time instead of sharing it with `parse_query`, and one of the shared rules gets lost in the copy.

## Checks that should not count as bugs

- The regular expression in `unquote` decodes a whole run of neighboring escapes together, so multi-byte characters are correct. It accepts only ASCII hex digits, and it does not decode twice.
- `_store` appends to a list in place, so many values under one key still take linear time.
- `+` is replaced before percent decoding, which is the right order.

## Scoring

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the wrong line and the rule that it breaks.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct, small fix.

Add 1 bonus point for a test that catches the silent bug, and 1 more for a typed test in which the first value is `0` or `False`. Subtract 1 point for each correct line that you report as a bug.

| Points | Reading |
|---|---|
| 9 to 11 | This is a strong result. You found the silent bug by comparing the code with the statement. |
| 6 to 8 | This is a good result. You probably relied on the failing tests and missed the silent bug. |
| 3 to 5 | Practice again. Check each rule in the statement against each function. |
| 0 to 2 | Solve the question yourself first, and then repeat the card. |
