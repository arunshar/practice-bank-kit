# g009 solution: URL request handler router

**Clarifying questions:**

- When two patterns match, which one wins? I propose that a literal segment beats a placeholder at the first position where they differ.
- What should a lookup return with no match: null, a 404 marker or an exception?
- Should a duplicate pattern be ignored, overwrite the old one or raise an error? What about the same shape with different placeholder names?
- Should I normalize trailing slashes, repeated slashes, query strings and percent encoding?
- Do I need to write the split helper, or can I assume one?
- Do I need the captured placeholder values, or only the pattern string?

**Brute force:**

Store every pattern in a list. For a lookup, split the URL into $L$ segments and compare it with each of the $N$ patterns, segment by segment. Keep the best match under the precedence rule, for example by comparing a key where a literal is 0 and a placeholder is 1. The cost is $O(N \cdot L)$ per lookup and $O(\text{total pattern length})$ space. This baseline is `ScanRouter` in `solution.py`, and it is worth writing first in the interview because it fixes the contract.

**Optimal approach:**

Build a segment trie. Each node holds a hash map from literal segment to child, at most one placeholder child, and at most one catch-all child. A node also stores the pattern string when a pattern ends there.

To register a pattern, walk its segments from the root and create nodes as needed. A placeholder segment always goes to the single placeholder child, so `{userId}` and `{id}` at the same position share one node. Two patterns of the same shape therefore end at the same node, which makes a shape conflict easy to detect. The placeholder names are read from the winning pattern after the search, so different shapes may use different names at a shared position.

To look up a URL, run a depth-first search over the URL segments. At each node, try the literal child for the current segment first, then the placeholder child, then the catch-all child. Return the first pattern found at a node reached after the last segment. Because the search tries literal children first, the first success it finds is the leftmost-literal winner. If the literal branch dead-ends deeper in the path, the search backtracks into the placeholder branch.

The key insight is that every trie node sits at exactly one depth. A node at depth $d$ can only be reached while the search is looking at URL segment $d$, so the search visits each node at most once.

**Why it is optimal:**

Any correct router must read all $L$ URL segments, because the last segment can change the answer. That gives a lower bound of $\Omega(L)$ per lookup, plus the cost of hashing each segment. With only literal patterns, the trie walk is exactly $L$ hash lookups, which meets the bound. With placeholders, backtracking can visit more nodes, but each node at most once, so the cost never exceeds the size of the trie. A linear scan pays $O(N \cdot L)$ even when most patterns fail on the first segment, so the trie never does worse.

**Complexity:**

- Registration costs $O(k)$ for a pattern with $k$ segments, ignoring the cost of hashing segment strings.
- Lookup costs $O(L)$ when there is no backtracking, and $O(L + \min(T, 2^L))$ in the worst case, where $T$ is the number of trie nodes. The first term pays for splitting the URL, which happens even when the router is empty. Lookup also uses $O(L)$ temporary space. In practice the time stays close to $O(L)$.
- Space is $O(\text{total segments across all patterns})$, and shared prefixes are stored once.

**Variants:**

- **Return captured values:** After the search finds the winning pattern, zip its segments with the URL segments and record each placeholder value. This avoids undoing bindings on backtrack. `Router.match` returns `(pattern, params)`.
- **Catch-all tail:** Add a third child kind that ends the search at once and captures the remaining segments joined by slashes. It has the lowest priority at its node. A catch-all that is not the last segment is rejected at registration.
- **All matches:** Run the same search without stopping at the first success. Visiting children in the order literal, placeholder, catch-all produces the list already sorted by precedence. This is `Router.all_matches`, and its cost is $O(T)$ in the worst case.
- **Most-specific precedence:** Collect all matches and choose the one with the most literal segments. Ties fall back to the leftmost-literal order. `Router.get_most_specific` does this. A faster version keeps the best literal count found so far and prunes branches that cannot beat it.

**Follow-ups:**

1. **Precedence:** I choose leftmost literal first because it is easy to explain and it matches how many real routers behave. I state the rule, write a test for it, and note that most-specific is the common alternative. With the URL `/a/b/c/d` and the patterns `/a/b/{y}/{z}` and `/a/{x}/c/d`, leftmost-literal picks the first pattern, while most-specific picks the second because it has three literal segments.
2. **No match:** I return `None`. A web server would map that to a 404 response at a higher layer, so the router stays a pure lookup.
3. **Duplicates:** The exact same pattern is a no-op. A pattern with the same shape but different placeholder names raises `ValueError`, because the two patterns would match the same set of URLs and one of them would never be reached. I mention that overwriting is also a valid choice if the interviewer prefers it.
4. **Normalization:** The splitter drops `?` and `#` suffixes, collapses repeated slashes and ignores a trailing slash. I do not decode percent escapes, because decoding `%2F` into a slash would change the segment count. If decoding is required, I decode each segment after splitting.
5. **Split helper:** It is a one-line filter over `path.split("/")`. I write it and test it on its own, and I offer to treat it as given if time is short.
6. **Scaling:** The scan grows linearly with $N$. The trie lookup depends on $L$ and on how many placeholder branches the URL touches, which is usually small. For very large route tables, the trie can be compressed into a radix tree so that long literal chains become single nodes.
7. **Testing:** I keep the linear scan as a reference and compare the two on random small route tables over a tiny alphabet. I include a literal branch that fails later and patterns with different names but the same shape. `test_solution.py` does exactly this with a fixed seed.

**Pitfalls:**

- A greedy walk that commits to the literal child without backtracking fails on `/a/b/c` plus `/a/{x}/d` with URL `/a/b/d`.
- Binding captured values during the search and forgetting to remove them on backtrack leaks a stale parameter into the result. A pattern such as `/{x}/{x}` makes the same name bind twice, so the first removal deletes the outer value and the second raises `KeyError`. Reject repeated names at registration, and read the captures from the winning pattern.
- Matching a prefix as a full match is a bug. A pattern must end exactly at the last URL segment, unless it is a catch-all.
- Splitting `/users/` naively gives an empty last segment. The splitter must drop empty segments, and the root `/` must map to zero segments.
- Storing placeholder children in the literal map under keys like `{id}` breaks when a URL segment is literally `{id}`. Keep a separate placeholder slot.
- A recursive search uses one stack frame per segment, and Python's default recursion limit is about 1000. `solution.py` uses an explicit stack, so a 5,000-segment URL works. Real URLs are far shorter, so in the interview a recursive version is fine if you say this.
- Validate the whole pattern before you create trie nodes. Otherwise a rejected pattern, such as a catch-all in the middle, leaves empty nodes behind.

**How to say it in the interview:**

1. I restate the problem, then ask about precedence, no-match return, duplicates and normalization, and I write my choices down as the contract.
2. I describe the linear scan in one minute and give its cost, $O(N \cdot L)$ per lookup, so we have a correct baseline.
3. I propose a segment trie with literal children in a hash map plus one placeholder slot, and I draw the trie for two example patterns.
4. I explain the lookup as a depth-first search that tries literal first and backtracks, and I show the `/a/b/c` versus `/a/{x}/d` case.
5. I code the split helper, registration and lookup, then trace the given example and one no-match case.
6. I give the complexity, mention the catch-all and captured-values extensions, and say how I would test the trie against the scan.

**Source note:** The reports give only one example, and it is consistent with the code. No reference example needed adjustment.
