# x014 solution: Query engine over JSON configuration metadata

**Clarifying questions:**

- What exactly is the default rule? I assume one template object that fills missing fields, and nested objects merge.
- Does an explicit null count as missing? I assume that it does not, so null blocks the default.
- Does a scalar condition match an array that contains it? I assume yes.
- For an array of objects, must one item satisfy all conditions? I assume that different items may, and I offer `$elem` for the strict case.
- Which operators do you need beyond AND and equality? I start with those two and add OR and ranges after the core works.
- How many names, fields and queries are there, and how often do configs change? I assume $10^5$ names, 50 fields each, and mostly reads.

Let $N$ be the number of names, $S$ the total number of nodes in all configs, $T$ the number of nodes in the defaults, and $D$ the largest depth.

**Brute force:** For each query, merge the defaults into every config and test the query on the result. One query costs $O(S + N \cdot T)$ for each condition in the worst case. `execute_by_scan` does this. It is a good first answer, because it fixes the meaning of the query before any speed work. The reported interviewer wanted more.

**Optimal approach:** The key insight is to turn the map around. The input maps a name to its values. The index maps a path and a value to the set of names that hold it. A query then becomes set work: AND is an intersection, OR is a union, and NOT is a complement.

1. **Index key:** Flatten each config into pairs of a path and a scalar. A path is a tuple of keys, such as `("playback", "quality")`. A tuple keeps the key `"a.b"` apart from `a` and then `b`. The scalar carries a type tag, because Python treats `True` and `1` as the same dictionary key.
2. **Nested objects:** Each key adds one part to the path.
3. **Arrays:** An array adds nothing to the path, and every item is stored under the path of the array. A name can therefore appear under several values of one path.
4. **Presence:** A second table maps each path to the names that have anything there. It answers `$exists`, also for empty arrays and nested objects.
5. **Defaults:** The template is flattened once. A third table maps a path to the names that replace the default there. The names that still use the default are all names, minus those that replaced it at the path or at one of its parents. Suppose that the query asks for `quality = hd`. The names `basic` and `premium` replace `quality`, and `game_pack` replaces its parent `playback`. That leaves `standard` and `trial`.
6. **Query execution:** Walk the query as an expression tree. Each leaf looks up a set. Each AND intersects its sets from the smallest to the largest.
7. **Same item conditions:** Flat sets lose the link between fields of one array item. For `$elem`, the index therefore returns a set that contains every true match and perhaps some extra names. The engine then checks only those names against their full configs.

Step 7 needs care with `$not`. The complement of a set with extra names can miss true matches. The evaluator returns a flag that says whether its set is exact. When it is not exact, `$not` returns all names, and the final check removes the wrong ones. The same rule applies inside `$elem`, because `$not` works per item there.

**Why it is optimal:** The first query must be able to depend on any scalar in any config, so building the index has to read all $S$ nodes. The build does that once. For a single equality condition without a default, the index finds the stored set with one lookup, and the rest of the work is copying and sorting the answer. Any method must at least write the answer. I do not claim that the intersection of large sets is optimal. If two conditions each match half of the names and share none, the engine still scans one of the two sets.

**Complexity:**

- **Build:** $O(S \cdot D)$ expected time, because each node creates and hashes a path of at most $D$ keys. With shallow configs this is close to linear.
- **Space:** The sets hold at most two entries per config node, one for presence and one for the value. The replacement table adds at most one per node. The defaults add only $O(T)$ entries. Path keys take $O(D)$ each, once per distinct path.
- **Equality, `$in`, `$all`:** The lookup costs $O(D)$ plus the size of any union. An AND of two sets costs at most the size of the smaller one.
- **Ranges:** The engine tests each distinct value at the path, so a range costs $O(V)$ for $V$ distinct values, plus the union of the matching sets.
- **Defaults, `$not` and `$exists: false`:** These build a complement, so they cost $O(N)$ plus the size of the sets that are subtracted.
- **`$elem`:** The final check costs one merge and one direct test for each remaining name.
- **Output:** Sorting $R$ results costs $O(R \log R)$ string comparisons.

For $10^5$ names with 50 scalars each, that is about 5 million values. The sets then hold 10 to 15 million entries. In Python this can take more than a gigabyte, so say that a production version would use integer ids and compressed bitmaps.

**Variants:**

1. **Return the configs too:** `execute_with_configs` looks up each matching name in the stored map and returns copies.
2. **OR conditions:** An OR is a union of the sets of its parts. It is exact only when every part is exact.
3. **No preparation:** `execute_by_scan` carries a list of all values at the current path and applies the query to that list. The index reuses this test for its final check, so the two share one definition of a match.
4. **One item must satisfy everything:** This is step 7. Another design gives each array item its own id and indexes it as a small document. That avoids the final check, but nested arrays need links from items to parents.
5. **Changing configs:** `put` and `remove` flatten only one config, and they touch only the sets of that config. Their cost is $O(s \cdot D)$ for a config with $s$ nodes. A `put` that replaces a config first removes the old one, so in that case $s$ counts the nodes of both configs. Empty sets are dropped, so old values do not pile up.
6. **In-memory SQL select:** A table row is a config with depth 1 and one value per column. A `WHERE` clause maps to this query tree. Column choice and `ORDER BY` would run on the matching configs at the end.

**Follow-ups:**

1. **List the mappings of `premium`:** Use a small table and go field by field.

   | Path | Values under which `premium` is stored | Replaces a default? |
   |---|---|---|
   | `tier` | `premium` | no default exists |
   | `price` | `23` | yes |
   | `devices` | `phone`, `tv`, `laptop` | no default exists |
   | `playback, quality` | `uhd` | yes |
   | `playback, audio` | `stereo`, `spatial` | no default exists |
   | `playback, ads` | nothing is stored | no, so the default `false` applies |
   | `regions, code` | `US`, `BR` | no default exists |
   | `regions, streams` | `4`, `2` | no default exists |

   The last two rows show the lost link. The index knows that `US` and `2` both occur, but it does not know that they belong to different items.
2. **Defaults without a copy per name:** Store the template once and record only the names that replace a default. This saves space when most names use the default. It also means that changing a scalar default to another scalar touches one template entry and no name.
3. **One rare and one common condition:** Start from the smallest set and test its names against the others. My code does this for stored sets. It still builds a full complement for a default or a `$not`. The next step is to keep such a set in the form "all names except these", so that an AND becomes a cheap subtraction.
4. **Faster ranges:** Keep the distinct values of each path in sorted order for each type. Two binary searches find the matching slice in $O(\log V)$. The union of the sets in that slice still has to be built. With very many distinct values, grouping them into buckets reduces the number of unions.
5. **Queries during changes:** The simple answer is a lock around `put`, `remove` and `execute`. With mostly reads, build a new version of the index on the side and swap one reference. A running query keeps the old version, so it never sees half of an update. Small updates can go to a small second index that is merged in later.
6. **More than one machine:** Split the names across machines and build a full index on each one. Send each query to all of them and join the sorted results. Every AND, OR and NOT stays local, because each machine holds all the fields of its own names. Splitting by path would send large sets over the network.
7. **What to write first:** Write the flatten function, the table from path and value to names, and an AND of equality conditions. Run one example. Then add defaults, then OR, and only then ranges. The reported candidate had about 30 minutes left and wrote almost no code, so a small version that runs has priority over a full grammar.

**Pitfalls:**

- `True == 1` in Python, so an index without type tags mixes booleans and numbers.
- A null or a scalar at `playback` also blocks the default of `playback, quality`. A check of only the exact path misses this.
- `$not` and `$exists: false` need the set of all names. A name that lacks the path appears in no set for that path.
- Two conditions on an array of objects can be met by different items. Raise this before the interviewer does.
- The lookup may return a stored set. An in-place intersection such as `names &= other` would damage the index.
- An array with repeated values gives the same pair twice, so a removal must not fail on the second one.
- Python limits recursion to 1000 frames by default. The code rejects anything deeper than 100 levels before it walks the data.

**How to say it in the interview:**

1. "Let me write two small configs, one query and the expected answer, so we agree on arrays, nulls and defaults."
2. "The direct solution tests the query on every config. It is correct, and I would keep it as a test, but it reads all the data for each query."
3. "Since there are many queries, I turn the map around. For each path and value, I store the set of names. AND becomes an intersection, and OR becomes a union."
4. "Let me list the entries for the hardest config in a table. Arrays share the path of the field, and nested keys extend the path."
5. "I do not store a default for every name. I store who replaced it, and the rest of the names use the default."
6. "I will code flatten, build and AND first, and run the example. Then I will add OR and ranges, and finally the case where one array item must satisfy everything."
