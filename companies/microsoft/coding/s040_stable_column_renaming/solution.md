# s040 solution: Stable and unique column names across repeated calls

**Clarifying questions:**

- What makes two inputs the same column? I ask whether a change of case, as in `Col.B` and `col.b`, means a new column. The base solution says it is the same column.
- Can one call list the same column twice? I assume it cannot, and I raise an error when it does.
- Does a dropped column keep its name forever? I assume yes, because it can come back and must get the same name.
- If `a.b` comes before `a_b` in one call, does the literal `a_b` have priority? I assume input order decides.
- Is `_1` in an input name special? I assume it is ordinary text.
- Does the state live only in memory, and can several threads call the library? I start with one process and one thread.

**Brute force:** Keep one flat list of (table, original name, effective name) rows. For each input column, scan the list for its row. If there is no row, try the plain name, then `_1`, then `_2`, and compare each candidate with every name in the list. Let $H$ be the number of columns ever seen in the table. A new column can try up to $H + 1$ candidates, and each one costs $O(H)$ comparisons. One new column therefore costs $O(H^2)$ comparisons in the worst case.

**Optimal approach:** The key insight is that a column's identity and its effective name are two separate facts, so they need two separate structures. Each table has its own copy of these three:

1. `assigned` maps a column's identity to the effective name it owns. The identity is the case-folded original name, with its dots still in place.
2. `reserved` is a set with the case-folded form of every effective name ever given out. Names are never removed from it.
3. `next_suffix` maps a case-folded base name to the smallest number that has not been ruled out yet.

For each column in input order, look up its identity in `assigned`. A known column returns its stored name at once. A new column replaces dots with underscores to get its base name. If the base is free, the column takes it. Otherwise the search starts at `next_suffix` and moves up until the whole candidate is absent from `reserved`. The column reserves that candidate before the next column is processed.

The check against `reserved` is still needed after reading `next_suffix`. A real column named `a_b_2` may have taken the number 2 without touching the counter for `a_b`. This is the case behind the interviewer's `colB` and `colB_1` challenge.

All input checks run before any state changes, so a rejected call leaves the table as it was.

**Why it is optimal:** The names are correct for three reasons.

- **Stable:** An entry in `assigned` is written once and never changed.
- **Unique:** A name is given out only when it is absent from `reserved`, and it is added right away.
- **Smallest number:** `reserved` only grows, so a number that failed once would fail again. Skipping it cannot change the answer, and the result equals a search that restarts from `_1`.

The work is also bounded. Suppose a probe of `base_k` fails because that name is reserved. The part after the last underscore is $k$, so the reserved name fixes both the base and $k$. The counter for that base then moves past $k$ and never returns. Each reserved name therefore causes at most one failed numbered probe in the whole life of the table. If $H$ columns have been named, there are at most $H$ failed numbered probes in total, which is amortized $O(1)$ per new column. A call must also read all of its input names and write all of its output names, so no method can beat linear time in those characters.

**Complexity:** Let $n$ be the number of columns in a call and $L$ the total characters in their names.

- **Time:** The expected cost is $O(n + L)$ per call, amortized over the history of the table, with hash tables. The number endings add at most $O(\log H)$ characters per name.
- **One slow call:** The bound is amortized, so a single call can cost more. If earlier calls added the literals `a_b_1` to `a_b_m`, then the first conflict on `a_b` makes $m$ failed probes. Those probes are never repeated.
- **Space:** The state takes space linear in the characters of all distinct columns ever seen, because dropped columns stay.

**Variants:**

1. **One call only:** `make_unique_names` runs the same name search on fresh state. It has no identity map, so every position is a new column and repeated names are fine.
2. **Case matters for identity:** Only the key of `assigned` changes. It becomes the exact input string, while `reserved` still ignores case. So `["colB", "colB_1", "colb"]` returns `["colB", "colB_1", "colb_2"]`. This reading fits the interviewer's `colB` and `colB_1` hint well, so I would ask about it early.
3. **Literal names first:** The new columns are handled in two passes. In the first pass, a name without a dot takes itself if it is free. In the second pass, the rest get names in input order. A literal that loses in the first pass waits for the second pass, so it cannot take a number that another literal needs. Names from earlier calls still win, because stability comes first.

**Follow-ups:**

1. **Real names that look numbered:** I compare the whole candidate with every name ever reserved, so it does not matter who created the name. For `["a.b", "a_b_1", "a_b"]`, the third column finds `a_b` and `a_b_1` taken and gets `a_b_2`. In the other direction, a real `x_y_1` that arrives after a generated `x_y_1` gets `x_y_1_1`. I never strip an ending from the input, because `_1` may be part of the real name.
2. **Restarting the search:** Both versions return the same names, because reserved names are never released. The work differs. If $m$ columns share one base and arrive in turn, the restarting version makes $m(m-1)/2$ numbered probes, and the remembering version makes $m - 1$. With 16,384 such columns, that is 134,209,536 probes against 16,383. The scale test covers this case.
3. **Many threads:** I put one lock on each table, plus a short lock around creating a table's state. The lookup, the search and the reservation must happen under the same lock. Without it, two threads can both see a name as free. Tables stay independent, so calls for different tables run in parallel.
4. **Restarts and several machines:** The assignments must be stored durably, because replaying the current columns alone cannot rebuild them. I would keep a database table with the table name, the column identity, the effective name and its case-folded form. One unique constraint covers table and identity, and another covers table and folded effective name. A writer inserts in a transaction, and on a conflict it reads again and retries. The number counters are only a speedup, so they can be rebuilt or dropped.
5. **Growing history:** Forgetting a column breaks the promise if that column returns. I would release state only on an explicit signal, such as the table being deleted. If the product accepts a retention period, that rule should be part of the documented contract. A stable column ID from the storage layer would also help, because it separates a renamed column from a new one.

**Pitfalls:**

- Rebuilding the set of taken names from the current list lets a new column take the name of a dropped one.
- Using the name with underscores as the identity merges `col.B` and `col_B`, which are different columns.
- Trusting the counter without checking the set breaks when a literal column already owns that number.
- Folding case in the returned name changes the caller's spelling. Fold only the keys.
- Changing state before all checks pass leaves a table half updated after an error.
- Repeated columns in one call cannot satisfy both the stable rule and the unique rule, so choose a behavior and say it.
- Case rules differ by language. Python's `casefold` treats `ß` and `ss` as equal, while an ordinal ignore-case comparison in C# does not. The library should match the rule of the database that uses the names.

**How to say it in the interview:**

1. "I first want to settle what identifies a column. I will treat names that differ only in case as the same column, and `a.b` and `a_b` as different ones."
2. "Each table needs a map from the column to its assigned name, and a set of every name ever assigned. A dropped column keeps its entry in both."
3. "For a known column I return the stored name. For a new one I replace dots, then try the base, `_1`, `_2`, and so on against the set."
4. "Before I code, I will walk through `a.b`, `a_b_1`, `a_b`, because a real name can look like a generated one."
5. "Restarting at `_1` is quadratic when many columns share a base. I remember the next number per base, and that is safe because names are never released."
6. "I will test a drop and return, a reorder, a case-only change and two tables. Then I can discuss locking and storing the state."

**C# version:** The reported signature has a C# style, and another round of the same loop first asked for C#. This sketch covers the base problem. It was not compiled or run here.

```csharp
public sealed class ColumnRenamer
{
    private sealed class TableState
    {
        public readonly Dictionary<string, string> Assigned = new(StringComparer.OrdinalIgnoreCase);
        public readonly HashSet<string> Reserved = new(StringComparer.OrdinalIgnoreCase);
        public readonly Dictionary<string, int> NextSuffix = new(StringComparer.OrdinalIgnoreCase);
    }

    private readonly Dictionary<string, TableState> _tables = new(StringComparer.Ordinal);

    public List<string> RenameColumns(string tableName, List<string> columnNames)
    {
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var name in columnNames)
            if (!seen.Add(name)) throw new ArgumentException($"Repeated column: {name}");

        if (!_tables.TryGetValue(tableName, out var state))
            _tables[tableName] = state = new TableState();

        var result = new List<string>(columnNames.Count);
        foreach (var name in columnNames)
        {
            if (!state.Assigned.TryGetValue(name, out var effective))
            {
                effective = Allocate(state, name.Replace('.', '_'));
                state.Assigned[name] = effective;
            }
            result.Add(effective);
        }
        return result;
    }

    private static string Allocate(TableState state, string baseName)
    {
        if (state.Reserved.Add(baseName)) return baseName;
        int number = state.NextSuffix.GetValueOrDefault(baseName, 1);
        while (!state.Reserved.Add($"{baseName}_{number}")) number++;
        state.NextSuffix[baseName] = number + 1;
        return $"{baseName}_{number}";
    }
}
```
