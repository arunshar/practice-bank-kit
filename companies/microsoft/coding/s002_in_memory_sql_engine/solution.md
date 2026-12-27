# s002: Solution

**Clarifying questions:**
1. Does an unquoted `100` load as a number, or is every cell text? I support both, and I start with typing at load time.
2. Are blanks around a field trimmed? I trim outside quotes and keep everything inside quotes.
3. Can a quoted field contain a line break? I assume yes, so I cannot split the text into lines first.
4. What does an empty cell mean? I load it as `None`, and it meets no condition.
5. Which error should a type mismatch raise, and does `==` count? I raise `TypeError` for every operator.
6. Do you want dicts or tuples back? I return dicts.

**Brute force:** Split the text on line breaks, split each line on commas, and strip the quotes. This is $O(L)$ for a text of $L$ characters, but it is wrong for `a,"b,c",d`. For the query, insert each matching row into a sorted result list by comparing it with its neighbors. That costs $O(n^2 k)$ for $n$ rows and $k$ sort columns. For groups, scan the table again for each distinct key, which costs $O(nG)$ for $G$ groups. The test file uses these slow queries as its reference.

**Optimal approach:** A comma or a line break has a different meaning inside quotes. The parser therefore needs to remember only one thing, which is its position relative to the quotes. A state machine does this in one pass.

| State | Comma or line break | Quote | Other character |
|---|---|---|---|
| Field start | ends the field | opens a quoted field | begins an unquoted field |
| In field | ends the field | error | added to the field |
| In quoted field | added to the field | two in a row add one quote, and a single one closes | added to the field |
| After closing quote | ends the field | error | a blank is skipped, and anything else is an error |

1. **Quoted flag:** The parser returns each cell with a flag that says whether it was quoted. Without the flag, `100` and `"100"` look the same after parsing, and so do an empty cell and `""`.
2. **Load:** Each row becomes a dict. An unquoted numeric cell becomes a number, and an unquoted empty cell becomes `None`.
3. **Select:** The method filters, sorts, projects and returns. The sort must come before the projection, because the sort column may not be in the result.
4. **Filter:** If either side is a number, both sides must be numeric. Otherwise two strings compare as text.
5. **Sort:** I decide once per column whether it sorts as numbers or as text. Then I run one stable sort per key, from the last key to the first. Each later sort keeps the earlier order among ties, so the first key ends up in charge.

The source suggests `functools.cmp_to_key`, and that works as well. One comparator walks through the keys and returns the first difference:

```python
def compare(a, b):  # keys: list of (key function, sign), sign is 1 or -1
    for key, sign in keys:
        x, y = key(a), key(b)
        if x != y:
            return sign if x > y else -sign
    return 0

rows.sort(key=functools.cmp_to_key(compare))
```

This sketch was not run as part of the tests. I prefer the repeated sort, because it is shorter and runs its comparisons in C.

**Why it is optimal:**
- **Parser:** On a valid text whose last field is one unquoted word, changing any character of that word to another letter changes the output. The word can be almost the whole text, so a correct parser must read $\Omega(L)$ characters in the worst case. The state machine reads each character once.
- **Filter without an index:** Any unread row could be the only match, so one query on an unprepared table needs $\Omega(n)$ row reads.
- **Sort:** With distinct keys, a sort that learns the order only through comparisons must tell $n!$ orders apart. It needs $\Omega(n \log n)$ comparisons. Python's sort meets this bound for one key.
- I do not claim that $k$ separate sorts are the best way to handle $k$ keys. The factor $k$ is small here.

**Complexity:** Let $L$ be the text length, $n$ the number of rows, $c$ the number of columns, $p$ the number of conditions, $m$ the number of matching rows, $k$ the number of sort columns, $a$ the number of aggregates, $g$ the number of group columns and $G$ the number of groups. The length of one cell counts as constant for queries.

| Operation | Time | Extra space |
|---|---|---|
| Load | $O(L)$ | $O(L)$ for the table |
| `select` | $O(n(p + k) + k m \log m + mc)$ | $O(mc)$ |
| `aggregate` | $O(n(p + a + g))$ expected | $O(m + G(a + g))$ |
| `insert` | $O(c)$ | $O(c)$ |
| `update`, `delete` | $O(n(p + 1) + mc)$ | $O(n)$ |

The code checks a column name by a search through the header list, which adds $O(c)$ per name in a query. A set would remove that cost for wide tables.

**Variants:**
- **Typing at load time:** `typed=True` and `typed=False` share all code except the load step and the rule that picks numeric or text order. In an untyped table, a column sorts as numbers only if every present cell looks numeric.
- **Whitespace trimming:** `trim=False` treats blanks as data. The parser then goes strictly by the quotes, and `"a" ,b` is an error.
- **Aggregation:** Each group holds one small running state per aggregate. `AVG` keeps a sum and a count, and it divides once at the end. The code never stores the rows of a group in a separate list.
- **Changes:** `update` and `delete` finish the filter before the first write. A type mismatch therefore leaves the table unchanged. Nothing is cached, so the next `ORDER BY` sorts the current rows and is right without extra work.

**Follow-ups:**
1. **Aggregates without storing groups:** Use one dict from the group key to a list of running states, and read each row once. `COUNT` needs a counter, `SUM` needs a total, `AVG` needs both, and `MIN` and `MAX` need the best value so far. The states take $O(G(a + g))$ space. My code first builds a list of references to the matching rows, and a generator would remove that $O(m)$ part. An exact median does not fit this pattern, because it has no small running state.
2. **Repeated `ORDER BY`:** Cache the sorted row list under the key `order_by`, together with a table version number. Every change raises the version, and a query sorts again only when the versions differ. If changes and sorted reads alternate, keep a balanced tree or a B-tree on the sort columns, so that each change costs $O(\log n)$.
3. **Frequent equality filter:** Keep a hash index from each value to the set of row ids. A lookup then costs $O(1)$ expected plus the matches. Range filters need a sorted index. Each index makes every insert, update and delete slower, so I would add one only for a column that is filtered often. The index must also follow the coercion rule, so that `30` finds a quoted `"30"`. I would sort the matching row ids to restore insertion order.
4. **`OR` and nesting:** Replace the flat list with a small tree whose nodes are `AND`, `OR`, `NOT` and a single comparison. Evaluate it recursively for each row. The rule for missing cells then needs care, because SQL uses a third truth value, unknown. In my rule a missing cell simply fails, and `NOT` would wrongly turn that into a match.
5. **A file larger than memory:** The parser needs only the current field, the current row and its state, so it can read the file in chunks and yield rows. A quote pair or a `\r\n` pair may be split between two chunks, so the lookahead must wait for the next chunk. Filters and small `GROUP BY` queries then run as a stream. `ORDER BY` needs an external merge sort, which sorts pieces, writes them to disk and merges them.
6. **A real SQL string:** Split the text into tokens, and write one parse function per clause. The parser builds the same three arguments that `select` takes, so the engine does not change. Quoted SQL strings need the same care as quoted CSV fields. SQL writes equality as `=`, so the parser maps it to `==`.
7. **Threads:** A reader can see a row while `update` changes it, and two writers can lose a change. One lock around each public method is correct and simple. For many readers, use copy-on-write. A writer builds new row dicts and a new list, and then swaps one reference, so readers keep a consistent old list. Writers still need a lock among themselves.

**Pitfalls:**
- A split on line breaks before parsing breaks every quoted field that contains one.
- The parser must handle the last field when the text has no final line break. The text `a,b` followed by `1,` has an empty last field.
- After `"a"` and a blank, another quote is an error. A parser that treats every quote after a closing quote as an escape would read `"a" "b"` as one field. Checking the very next character avoids this.
- Trimming after the quotes are gone also trims the blanks inside quotes. Check the quoted flag first.
- Mixing the two comparison rules inside one sort gives a cycle. As text, `"10" < "9"`. As numbers, `"9" < 9.5` and `9.5 < "10"`. No sorted order satisfies all three, so the column must pick one rule.
- `str.isdigit` accepts digits such as `²`, and `float` accepts `nan`, `inf` and `1_000`. A NaN in a sort key breaks the order. The code uses a pattern with `[0-9]` and `fullmatch`.
- Reversing the finished list for `DESC` also reverses the ties. `sort(reverse=True)` keeps them in insertion order.
- Unquoted codes such as `007` lose their zeros when they load as numbers.
- Python refuses to convert a text of more than 4300 digits to `int` by default, and it raises `ValueError`. This code lets that error through.
- Databases differ on the place of missing values. PostgreSQL treats them as larger than all values by default, as this code does. SQLite treats them as smaller.

**Advice from the source:**
- The usual failure is that the parser uses up the round. Written from nothing, it can take 15 to 20 minutes, so practice a version of about 30 lines until it comes easily.
- Practice the whole path from parsing to a sorted result, and aim for 25 minutes.
- The problem resembles the in-memory database question known from OpenAI, with CSV input added. Recruiters for the MAI Copilot team are said to recommend that set of problems.

**How to say it in the interview:**
1. "I want to settle three rules first. They are typing at load, trimming, and what an empty cell means."
2. "The parser is the risky part, so I will write it first. It is one pass with four states, and I will test it on an embedded comma, a doubled quote and a missing final line break." Aim to finish this in 15 minutes.
3. "Each row is a dict. `select` filters, sorts, projects and returns, so Parts 2 and 3 each add one step." Plan about 10 minutes for each of the first three parts, and keep the last 15 minutes for what comes next.
4. "For comparisons I use one rule. If either side is a number, both must be numeric, and otherwise I raise. A column picks one rule for sorting, because mixed rules can form a cycle."
5. "Python's sort is stable, so I sort by the last key first. Ties then keep insertion order, also for descending keys."
6. "For `GROUP BY` I keep running states per group and finalize once. For updates I finish the filter before I write. If sorting becomes hot, I would cache the order with a version number."
