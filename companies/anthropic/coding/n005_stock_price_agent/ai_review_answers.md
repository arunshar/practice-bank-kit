# n005 AI review answers

The candidate has 3 planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `run_agent` sends the model its own live message list (line 197, used by the call on line 202).

The request dict is built once and holds a reference to `messages`. The loop then appends to that same list. Every request that a client logged, queued or cached changes after it was sent, so a saved request no longer shows what the model saw.

- **Minimal input:** Use a fake model that stores each request. It asks for one tool call and then answers with `end_turn`. After the run, read `[len(r["messages"]) for r in requests]`.
- **Wrong output:** `[4, 4]`
- **Right output:** `[1, 3]`
- **Caught by:** `TestLoop.test_requests_are_not_edited_later`, `TestLoop.test_example_1_single_call` and `TestLoop.test_pause_turn_continues_and_counts`.

```diff
-        response = model(request)
+        response = model({**request, "messages": list(messages)})
```

**Why an LLM makes this mistake:** Building the request once looks tidy, and the loop gives correct answers with a client that sends the request at once. The shared state shows only when something keeps the request. `run_one_turn` in the same file does copy the list, and that difference is a useful clue.

**Bug 2:** `_format_value` rounds through a binary float (line 365).

Assumption 14 says that a half rounds away from zero and that a negative value which rounds to zero prints as `0.00`. The format code `.2f` rounds an exact half to the even digit, and it keeps the minus sign on zero. The conversion to `float` also loses digits of large values, although the plan arithmetic was exact until then.

- **Minimal input:** `execute_plan({"steps": [{"id": "x", "op": "div", "args": [1, 8]}], "answer": "{x}"}, {})`
- **Wrong output:** `0.12`
- **Right output:** `0.13`
- **Second input:** The args `[-1, 1000]` give `-0.00`, and the right output is `0.00`.
- **Third input:** The args `[10**20, 3]` give `33333333333333331968.00`, and the right output is `33333333333333333333.33`.
- **Caught by:** `TestPlan.test_number_format`. No existing test covers the third input.

```diff
-    return f"{float(value):.2f}"
+    hundredths = int(abs(value) * 100 + Fraction(1, 2))
+    sign = "-" if value < 0 and hundredths else ""
+    return f"{sign}{hundredths // 100}.{hundredths % 100:02d}"
```

**Why an LLM makes this mistake:** `.2f` is the usual way to print two decimals, and it is right for most values. The rounding rule is one line in a long list of assumptions, so it is easy to miss.

**Bug 3:** `_find_close` takes the last earlier day in dict order (line 281).

Assumption 3 says that the error for a missing day names the last earlier day with data. `earlier` keeps the insertion order of the book, so `earlier[-1]` is the latest day only when the book was built in date order. With any other order the hint sends the model to the wrong day. The single tool, the batch tool and the plan errors all use this function.

- **Minimal input:** `make_price_tool({"ACME": {"2026-10-02": 15300, "2026-10-01": 15000}}).run("ACME", "2026-10-04")`
- **Wrong output:** A `ToolError` that ends with `the last close before it was on 2026-10-01`.
- **Right output:** A `ToolError` that ends with `the last close before it was on 2026-10-02`.
- **Caught by:** silent: no existing test catches it. Every book in the tests lists its dates in ascending order.

```diff
-    raise ToolError(f"no close for {symbol} on {date}; the last close before it was on {earlier[-1]}")
+    raise ToolError(f"no close for {symbol} on {date}; the last close before it was on {max(earlier)}")
```

**Why an LLM makes this mistake:** Price data in examples is almost always sorted by date, and the example table in the question is sorted too. The model treats that habit as a guarantee, but the prompt never promises an order.

This test catches the bug. Add it to `TestPriceTools`:

```python
def test_hint_names_the_latest_earlier_day_in_an_unsorted_book(self):
    tool = make_price_tool({"ACME": {D2: 15300, D1: 15000, D5: 14900}})
    with self.assertRaises(ToolError) as caught:
        tool.run(ticker="ACME", date="2026-10-04")
    self.assertIn(D2, str(caught.exception))
```

**Scoring:** Give up to 3 points for each bug, for a total of 9. One point is for finding it, one is for a failing input with the expected output, and one is for a correct small fix.

- **8 to 9 points:** This is a strong review. You found the silent bug and proved it with an unsorted book.
- **5 to 7 points:** This is a solid review. You probably fixed what the tests showed, so practice reading for assumptions that the tests share with the code.
- **0 to 4 points:** Repeat the card after a week. Start from the failing tests and compare each one with the Assumptions section.

Take away one point for each correct piece of code that you report as a bug without a failing input. Add one point, up to the total of 9, if you name the missing tests for the unsorted book and for a large value that is not whole.
