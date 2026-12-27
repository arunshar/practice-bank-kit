# p015 AI review answers

This is the answer key. Do not read it before you finish the card. Line numbers refer to the original `ai_candidate.py`. The original candidate passes 23 of the 29 tests.

## Bugs

**Bug 1:** `_decode`, lines 66 to 68, decodes some text twice.

- **What is wrong:** The loop replaces one reference at a time over the whole string, and `&amp;` comes first. The `&` that this step creates can join the letters after it and form a new reference, which a later step then decodes. Assumption 12 says that decoding happens once.
- **Minimal input:** `parse_html("&amp;lt;")` returns `["<"]`. The right answer is `["&lt;"]`.
- **Caught by:** `ParseTest.test_character_references`, `ParseTest.test_attributes` and `FuzzTest.test_random_markup_round_trips_or_raises_value_error`.
- **Fix:** Decode in one pass over the original text. Moving `&amp;` to the end of the dictionary also works for these five references, but one pass does not depend on the order.

```diff
+ENTITY = re.compile("|".join(ENTITIES))
+
+
 def _decode(text: str) -> str:
...
-    for reference, character in ENTITIES.items():
-        text = text.replace(reference, character)
-    return text
+    return ENTITY.sub(lambda match: ENTITIES[match.group()], text)
```

- **Why an LLM makes this mistake:** Escaping must handle `&` first, and that rule appears in a great deal of code. The model copies the same order into the decoder, where chained replacement needs `&` last.

**Bug 2:** `_TreeBuilder.close`, lines 122 to 125, does not update the counts of the elements that it closes on the way.

- **What is wrong:** In repair mode, one end tag may close several elements. The code lowers the count only for the tag that was named. The count of every inner tag stays too high, so `is_open` later reports an element that is already closed. The next stray end tag with that name pops the whole stack and crashes. Strict mode is safe, because there the match is always on top of the stack.
- **Minimal input:** `parse_html_repaired("<a><b></a></b>")` raises `IndexError: list index out of range`. The right answer is `[E("a", {}, [E("b", {}, [])])]`, because the last `</b>` has no open match and must be ignored.
- **Caught by:** `RepairTest.test_question_examples`, `RepairTest.test_more_repairs` and `RandomizedTest.test_against_brute_force`.
- **Fix:** Lower the count once for each element that is popped.

```diff
-        while self.open_elements[-1].tag != tag:
-            self.open_elements.pop()
-        self.open_elements.pop()
-        self.open_counts[tag] -= 1
+        while True:
+            closed = self.open_elements.pop().tag
+            self.open_counts[closed] -= 1
+            if closed == tag:
+                return
```

- **Why an LLM makes this mistake:** The stack and the dictionary hold the same fact in two forms. The model adds the dictionary to make the lookup fast, and it updates the dictionary only for the tag that the method was asked to close.

**Bug 3:** `DOCTYPE`, line 44, lets a doctype contain `<`.

- **What is wrong:** The pattern uses `[^>]*`, so an unfinished doctype runs on into the next tag and swallows it. Assumption 13 says that no `<` may come before the closing `>`. The parser then drops real content and gives no error.
- **Minimal input:** `parse_html("<!doctype html<br>x")` returns `["x"]`, and the `br` element is lost. The right result is `ValueError`. `parse_html_repaired` has the same fault, because a badly written tag must fail there too.
- **Caught by:** silent: no existing test catches it. The tests cover a doctype with no `>` at all and one with no whitespace after the keyword, but none has a `<` inside.
- **Fix:**

```diff
-DOCTYPE = re.compile(rf"<!doctype[{WS}][^>]*>", re.IGNORECASE | re.ASCII)
+DOCTYPE = re.compile(rf"<!doctype[{WS}][^<>]*>", re.IGNORECASE | re.ASCII)
```

- **Why an LLM makes this mistake:** The pattern `<!doctype[^>]*>` is a very common idiom, and it works on every valid page. The extra condition is half a sentence in a long list of assumptions, so the model writes the idiom and misses the rule.
- **Missing test:** Add this method to `ParseTest`.

```python
    def test_doctype_may_not_contain_a_start_of_tag(self):
        self.rejects("<!doctype html<br>x", "<!doctype html <p>x</p>")
        self.check("<!doctype html><br>x", el("br"), "x")
```

## Scoring

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- Give 1 point for naming the function or pattern and the cause.
- Give 1 point for a small failing input with both the wrong and the right output.
- Give 1 point for a correct fix that breaks nothing else.

**Bands:**

- **8 or 9 points:** This is a strong result. The candidate found the silent bug and proved it.
- **5 to 7 points:** This is a passing result. The candidate fixed the bugs that the tests expose, and the review of the silent one was missing or incomplete.
- **4 points or fewer:** Practice again. Check each regular expression against the numbered assumptions, and check that two structures holding the same fact always change together.

**Deductions:** Take away 1 point for each false bug report that the candidate cannot prove with an input. Take away 1 point if the candidate rewrites a whole function when a small change is enough.
