# x012 solution: Query nested maps by path with wildcards

**Clarifying questions:**

- What should `.*.*` return: a list of maps, one merged map, or a flat list of values? I assume a list of maps.
- If an inner wildcard finds exactly one match, do you want the value or a list with one value? I assume a list, so the caller can predict the shape from the path.
- Does a stored null count as a match? I assume that it does under a wildcard. Without a wildcard, null and missing look the same.
- What does a last `*` return on an empty map? I assume null, because there are no pairs.
- Can the data hold arrays? The statement says scalars and maps only.
- Is `a..b` a miss or an error? I assume an error.

Let $L$ be the length of the path and $N$ the number of nodes in the document.

**Brute force:** Visit every node, build its full list of keys, and compare that list with the pattern. With document depth $D$, this costs up to $O(N \cdot D)$ time to copy the key lists. It visits all $N$ nodes even for `.contacts.cell`. The tests use this version to check the real one.

**Optimal approach:** The key insight is to keep a list of all the places where the path has arrived so far. A normal path is then the special case in which the list never holds more than one item.

1. Drop one leading dot and split the path on dots. Reject empty segments.
2. Start with a list that holds only the root.
3. For each segment, build the next list. A normal key keeps the child with that key from each map in the list. A `*` keeps every child of each map. Scalars drop out, because they have no keys.
4. Treat a last `*` separately. Walk only the segments before it, and then return the non-empty maps that the walk reached, as copies.
5. Choose the shape at the end. No match gives `None`. A `*` before the last segment gives a list. Every other path gives the single match.

Steps 4 and 5 answer two different questions. "Is the last segment a star?" decides the form of each match. "Is there a star before it?" decides whether the matches come in a list. The four combinations are below.

| Star before the last segment | Last segment is a star | Example | Result |
|---|---|---|---|
| no | no | `contacts.cell` | one value |
| no | yes | `contacts.*` | one map |
| yes | no | `*.cell` | a list of values |
| yes | yes | `*.*` | a list of maps |

The reported candidate failed on `.*.*` because of an if-else bug. The report does not show the bug. A likely version is a single chain that tests "is this a star?" and returns the map at once, so the first star of `.*.*` never goes deeper. Two independent checks avoid that mistake.

**Why it is optimal:** Two arguments give a lower bound for the worst case.

- **Path:** Take a path of plain keys whose value is not null, in a document that holds only that chain of keys. If an algorithm skips one character of the path, change that character to a different letter. The new path misses, so the answer must change, but the algorithm cannot notice. It must therefore read all $L$ characters.
- **Data:** Take `.*.cell` on a root with $n$ child maps. If an algorithm never looks inside one child, we can add or remove `cell` there and change the answer. It must therefore look at all $n$ children. In a document where each child holds one entry, $n$ is about $N/2$.

So the worst case needs time proportional to $L + N$, and the solution matches that bound in expectation.

**Complexity:**

- **Time:** The split takes $O(L)$. In a tree, the nodes reached at different steps are at different depths, so no node enters the list twice. The walk takes $O(V)$ expected time, where $V \le N$ is the number of nodes that it touches. The total is $O(L + V)$ expected, with key comparison counted as constant time because the path has at most 100 characters. A path without a star touches at most one node per segment, so it does not depend on $N$.
- **Space:** The working list can hold one whole level of the document, so the space is $O(L + V)$. Only the outer maps of a last `*` are copied, and deeper values are shared.

**Variants:**

1. **Several wildcards:** The base code handles them without a special case. For `.*.*`, the first star reaches all top-level values, scalars drop out, and each non-empty map becomes one item of the result.
2. **Flat list of values:** `query_values` runs the same walk over all segments, including a last star. It is also the simplest function to offer when the interviewer wants a uniform return type. The time is $O(L + V)$ expected.
3. **Matches with their keys:** `query_pairs` carries a tuple of keys next to each node. This keeps apart two entries that share a key, such as `contacts.cell` and `backup.cell`, which one merged map would lose. A tuple is copied at each step, so with $S$ segments the time is $O(L + V \cdot S)$ expected.
4. **Parse the text first:** `parse_json` moves one position from left to right and keeps a stack of open maps. After each value it closes maps until it finds a comma. A flag records that a map was just opened, so `{}` is valid and `{"a":1,}` is an error. The time and space are linear in the text length for numbers of ordinary length. The stack is a list, so deep text does not reach Python's recursion limit.
5. **Index the words or fields:** x013 (phrase_search) and x014 (config_metadata_query) cover this part.

**Follow-ups:**

1. **Missing path or stored null:** The return value `None` cannot separate them. I would let the caller pass a private marker object as a default and compare with `is`. `query_pairs` also separates them, because a miss gives an empty list and a stored null gives one pair.
2. **Arrays:** I would turn the path into typed steps first: a key, an index or a wildcard. An index step keeps the item at that position from each list and drops lists that are too short. A star step keeps all items of a list or all values of a map. The walk keeps its form. The Amazon question a111 (nested_value_by_path) has the full scanner for `items[0]`.
3. **Any depth:** For `**.cell`, I would replace the current list with all its descendants before the next segment. A single such step costs $O(N)$. Two of them can reach one node in several ways, so I would keep a set of visited node identities for each step.
4. **Keys with dots or stars:** Plain splitting cannot express them. I would add quoted segments such as `"x.y"` or a backslash escape, and the scanner would mark a quoted star as a normal key. The cheapest API choice is to accept a list of segments as well as a string.
5. **Many queries on one document:** I would cache the split paths. If many paths share a start, I would put them in a tree of segments and walk the document once for all of them. If the same field is asked for often, I would build an index from the key path to its nodes, and I would rebuild it when the document changes.
6. **Very large results:** I would yield matches one at a time with a depth-first generator. Its memory is one open iterator per segment, plus the document itself. If the document does not fit in memory either, I would read it as a stream of tokens and keep only the current key path.
7. **First tests:** I would write one test for each row of the shape table. Then I would add a miss for each row, a scalar in the middle of a path, an empty map before a last star, a stored null, and a path without a leading dot. The reporting candidate's own tests covered nested keys, a top-level key, missing paths, one wildcard, several wildcards, and wildcard queries that return maps.

**Pitfalls:**

- One if-else chain for all star cases breaks `.*.*`. Test it before you say that you are done.
- `if not value` treats 0, `""` and `False` as missing. Check whether the key is present.
- Calling the function again for each child and dropping `None` results loses stored nulls. It also nests lists inside lists for paths such as `*.*.cell`, unless the results are flattened.
- A merged map for `.*.*` silently overwrites entries, because both `contacts` and `backup` hold `cell`.
- `".a".split(".")` gives an empty first segment. Remove the leading dot first.
- Square brackets on a `defaultdict` insert a missing key. The membership test comes first and avoids this.
- Returning the stored map itself for a last star lets the caller change the document by accident.

**About the source:** The source showed no worked example, so there is no source result to compare with. It says that the style is like `jq`, but real `jq` writes this wildcard as `.[]`, not as `*`. The question defines its own small language, so follow its rules.

**Java version:** One reported Data Platform coding round was in Java, and this question uses Java types. Recursion is safe here, because the call depth is at most the number of segments, and a path of 100 characters has at most 50. I did not run this code, because no Java runtime was available.

```java
// Not run. Needs java.util.*.
static Object query(Map<String, Object> json, String path) {
    if (path.startsWith(".")) path = path.substring(1);
    if (path.isEmpty()) return json;
    String[] segments = path.split("\\.", -1);   // -1 keeps empty endings
    boolean innerStar = false;
    for (int i = 0; i < segments.length; i++) {
        if (segments[i].isEmpty()) throw new IllegalArgumentException(path);
        if (i < segments.length - 1 && segments[i].equals("*")) innerStar = true;
    }
    List<Object> matches = new ArrayList<>();
    collect(json, segments, 0, matches);
    if (matches.isEmpty()) return null;
    return innerStar ? matches : matches.get(0);
}

static void collect(Object node, String[] segments, int i, List<Object> out) {
    if (i == segments.length) { out.add(node); return; }
    if (!(node instanceof Map<?, ?> map)) return;   // Java 16 or later
    if (!segments[i].equals("*")) {
        if (map.containsKey(segments[i])) {
            collect(map.get(segments[i]), segments, i + 1, out);
        }
    } else if (i == segments.length - 1) {
        if (!map.isEmpty()) out.add(new LinkedHashMap<>(map));
    } else {
        for (Object child : map.values()) collect(child, segments, i + 1, out);
    }
}
```

A plain `HashMap` has no fixed order, so ask whether the order of the matches matters.

**How to say it in the interview:**

1. "Let me fix the return shapes first. A plain path gives a value, a last star gives a map, and an earlier star gives a list. For `.*.*` I propose a list of maps. Does that match what you want?"
2. "I will also confirm three edge cases. A missing key gives null, a scalar in the middle ends that branch, and an empty segment is an error."
3. "I keep a list of the places that the path has reached. A key moves each place to one child, and a star moves it to all children."
4. "I handle a last star after the walk, because it changes the form of a match. A separate check for an earlier star decides between a list and a single value."
5. "Now I will write the tests: one for each of the four shapes, then the misses, then `.*.*` with a scalar and an empty map at the top level."
6. "The time is the path length plus the nodes that I touch, which is at most the whole document. A path without a star touches one node per segment."
