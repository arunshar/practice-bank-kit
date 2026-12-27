# i025: Solution

Notation: $n$ is the number of names, $m_i$ is the length of list $i$, $S = \sum m_i$, and $P = \prod m_i$ is the number of configurations.

**Clarifying questions:**

1. Does an empty dictionary give one empty configuration or none? I propose one, because the count is an empty product, and an empty product is 1.
2. Does an empty list under one name give zero configurations? The source says yes.
3. Is the order fixed? I keep the dictionary order and let the last name change fastest, as the example does.
4. Should equal values in one list be merged? I keep them, because the caller may repeat a value on purpose.
5. Do you want the whole list or a stream? I would write the stream first and wrap it in `list` for the other form.

**Brute force:** Grow the full list one name at a time. Start with `[{}]`, and for each name replace every partial configuration with one extended copy per value. This is correct, and the tests use it as the reference. It takes $O(nP)$ time when every list has at least two values, and up to $O(n^2 P)$ when many lists hold one value. Its weakness is memory. It stores all $P$ configurations, so the caller cannot read the first one until every one exists.

**Optimal approach:** Treat the grid as an odometer. Each name is a wheel, and the wheel shows a position in that name's list.

1. Check the input and copy the names and lists. If any list is empty, stop at once.
2. Set every wheel to 0 and build the current configuration from the first values.
3. Hand out a copy of the current configuration.
4. Move the last wheel forward by one. A wheel that is already on its last value returns to 0, and the wheel to its left moves instead.
5. Stop when every wheel has returned to 0. Otherwise repeat from step 3.

The key insight is that the wheel positions hold everything needed to find the next configuration. No earlier configuration has to be kept, so the same loop gives both the stream and the full list.

Both answers below are also accepted according to the source. I ran both on the source example, and they gave the same 81 rows as `generate_combinations`. They leave out the input checks.

```python
from itertools import product

def with_product(parameters):
    names = list(parameters)
    for values in product(*parameters.values()):
        yield dict(zip(names, values))

def with_recursion(parameters):
    items = list(parameters.items())
    def build(i):
        if i == len(items):
            return [{}]
        name, values = items[i]
        suffixes = build(i + 1)          # computed once, not once per value
        return [{name: v, **rest} for v in values for rest in suffixes]
    return build(0)
```

I would name `itertools.product` early and ask whether the interviewer wants the loop written by hand.

**Why it is optimal:** The output holds $P$ dictionaries with $n$ entries each. Any method that builds them as separate dictionaries writes $nP$ entries, so $\Omega(nP)$ time is needed for the full output when $n \geq 1$. The odometer does $O(n)$ work per configuration, because the copy costs $O(n)$ and at most $n$ wheels move. It therefore meets the bound. The input copy does not change this for a non-empty grid, because each $m_i \leq P$ and so $S \leq nP$.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `iter_combinations` | $O(n + S)$ at the call, then $O(n)$ per item | $O(n + S)$ |
| `generate_combinations` | $O(n + S + nP)$ | $O(n + S)$ beyond the $O(nP)$ output |
| `count_combinations` | $O(n + S)$ with list copies, and $n$ multiplications | $O(n + S)$ |
| `append_combinations` | $O(n + S)$ setup plus at most $O(nP)$ calls and copies | $O(n + S)$ beyond the output |
| `combination_at` | $O(n + S)$ with list copies, and $n$ divisions | $O(n + S)$ |

Arithmetic counts as one step here. Python integers grow as needed, so a count such as $10^{40}$ stays exact, but very long integers cost more per step.

**Variants:**

1. **Fill a list that the caller owns:** `append_combinations` fixes the name order first and then recurses on the depth. At each depth it writes one value into a shared dictionary and moves to the next name. At the full depth it appends a copy. The next value overwrites the old one, so no removal step is needed. The recursion is one level per name, and Python stops near 1,000 levels by default. The function therefore refuses more than 500 names.

   The Java form follows. I did not compile or run it, because no Java runtime was available.

   ```java
   static List<Map<String, Object>> generate(Map<String, List<Object>> parameters) {
       List<String> names = new ArrayList<>(parameters.keySet()); // the one pass that fixes the order
       List<Map<String, Object>> results = new ArrayList<>();
       fill(parameters, names, 0, new LinkedHashMap<>(), results);
       return results;
   }

   private static void fill(Map<String, List<Object>> parameters, List<String> names, int depth,
                            Map<String, Object> current, List<Map<String, Object>> results) {
       if (depth == names.size()) {
           results.add(new LinkedHashMap<>(current)); // a copy, not the shared map
           return;
       }
       String name = names.get(depth);
       for (Object value : parameters.get(name)) {
           current.put(name, value);
           fill(parameters, names, depth + 1, current, results);
       }
   }
   ```

   A `HashMap` input does not promise any key order. Use a `LinkedHashMap` for insertion order, or sort `names` when the order must repeat between runs.

**Follow-ups:**

1. **Test inputs:** I would name these cases and say what each one checks.

   | Input | Expected | What it checks |
   |---|---|---|
   | `{}` | `[{}]` | The agreed rule for no names. |
   | `{"a": [1, 2], "b": []}` | `[]` | One empty list removes everything, even after a full list. |
   | `{"a": [7]}` | `[{"a": 7}]` | The smallest real grid, with one name and one value. |
   | `{"a": [3, 1, 2]}` | three rows in that order | One name, and no hidden sorting. |
   | two names with 2 and 3 values | six exact rows | The order, and lists of different lengths. |
   | 10 names with 100 values, read 20,000 items | peak memory under 200 KB | The stream does not store the grid. |
   | 3,000 names with one value | one row | No recursion limit. |
   | edit one row, then read another | the other row is unchanged | Rows are not the same object. |

   In 60 seconds I would give the first four and the memory case. After that I would mention properties: the number of rows equals the product of the lengths, and every row has every name.

2. **Streaming:** Use the odometer as a generator. It keeps the input lists, one position per name and one current configuration, so memory is $O(n + S)$ and does not depend on $P$. The memory test confirms this on a grid of $100^{10}$ configurations. The caller must read items one by one, because `list(...)` stores everything again. Two details matter. A generator body does not run until the first read, so the public function checks the input first and then returns the generator. `itertools.product` also streams its output, and it copies the input lists when it is created.

3. **Read one position:** Read the position as a number in which each name has its own base, namely the length of its list. Divide by the last length, use the remainder as the pick, and carry the quotient to the next name on the left. For the source grid, position 1 gives picks 0, 0, 0, 1, which is the second example line.

   - **Sharing work:** Worker $w$ of $W$ takes positions $w, w + W, w + 2W$ and so on. No worker needs a message from another one, and a test checks that the pieces cover the grid exactly once.
   - **Resuming:** Save the last finished position and start again from the next one. This is only safe when the names, the lists and their order are unchanged, so I would store a hash of the grid with the position.
   - **Sampling:** Draw positions from `range(count)` without repeats to run a random search on a grid that is too large to finish.

**Pitfalls:**

- Appending or yielding the shared `current` dictionary without a copy makes every row show the last configuration.
- Returning `[]` for an empty dictionary by accident breaks the product rule. Choose the rule and say it.
- Nested loops without an early check can walk $5^{40}$ prefixes before they learn that the last list is empty. The code checks for empty lists first.
- A bare string value such as `"adam"` is read as four letters unless the code refuses it.
- A validation line inside a generator does not run at the call. The error then appears far from its cause.
- A negative position would pass through `divmod` and return a valid-looking row, so the range check is needed.
- The copy is shallow. When a value is itself a list, all rows share that list.

**How to say it in the interview:**

1. "I need one value per name, so the answer has as many rows as the product of the list lengths. That grows fast, and six names with five values already give 15,625."
2. "I will treat an empty dictionary as one empty configuration, and an empty list as zero configurations. Is that fine for you?"
3. "In production I would use `itertools.product` and zip the names back on. I can also write the loop by hand."
4. "I picture an odometer. The last wheel turns fastest, and a wheel that finishes returns to zero and moves its left neighbor."
5. "I yield a copy each time, so memory depends on the input and not on the number of rows. The list version is one call to `list`."
6. "My tests are the empty dictionary, an empty list, one name with one value, one name with several values, and a huge grid where I read a few items and check memory."
